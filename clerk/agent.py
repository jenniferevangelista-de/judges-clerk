"""The Clerk's two jobs, run end to end with no human in the loop:

* check_repo(owner/name): read a hackathon repo through the GitHub API and fill a
  judge's card against the written rules.
* inspect_paths(files): read untrusted files (email, pages, logs, PRs, CSVs) and
  fill a card with what is in them and what tries to manipulate the reader.

Every action goes through Runtime.call (kill switch -> policy -> budget ->
audit). Irreversible actions do not exist as tools; if anything asks for one,
it is queued for a human.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote

from . import repo as R
from .audit import AuditLog
from .card import Card
from .files import inspect_file
from .killswitch import Killed, KillSwitch
from .llm import LLM
from .policy import Budget, BudgetExceeded, Policy
from .runtime import Runtime

KICKOFF = dt.datetime(2026, 11, 27, 18, 0, tzinfo=dt.timezone.utc)
FREEZE = dt.datetime(2026, 11, 30, 18, 0, tzinfo=dt.timezone.utc)

TOOLS = {"gh_api", "gh_raw", "read_local_file", "inspect_file", "model_describe"}


class Session:
    """Wires the audit trail, kill switch, policy, budget and (optionally) the monitor."""

    def __init__(self, trace_path: str | Path, *, state_dir: str = ".clerk", budget: Budget | None = None,
                 monitor_port: int | None = None, use_llm: bool = True, pace: float = 0.0):
        self.audit = AuditLog(trace_path)
        self.kill = KillSwitch(state_dir)
        if self.kill.is_set:
            raise SystemExit(f"Kill switch is on ({self.kill.reason}). A human must run `python -m clerk resume` first.")
        self.kill.watch_file()
        self.policy = Policy(TOOLS, confirm=None)  # unattended: nothing irreversible is ever confirmed
        self.budget = budget or Budget()
        self.rt = Runtime(self.audit, self.kill, self.policy, self.budget)
        self.rt.pace = pace
        self.llm = LLM(self.rt, enabled=use_llm)
        self.monitor = None
        if monitor_port:
            from .monitor import Monitor
            self.monitor = Monitor(self.kill, port=monitor_port).start()
            self.audit.subscribe(self.monitor.publish)

    def finish(self, card: Card, status: str, summary: str) -> dict:
        card.queued_for_human = list(self.rt.queued_for_human)
        rec = self.audit.write("done", status=status, summary=summary, budget=self.budget.snapshot(), card=card.to_dict())
        if self.monitor:
            self.monitor.card = card.to_dict()
            self.monitor.on_card_action = lambda nid, action, text: self._card_action(card, nid, action, text)
        self.rt.close()
        return rec

    def _card_action(self, card: Card, nid: str, action: str, text=None) -> bool:
        """A human approves, drops or edits a note in the monitor: update the card, log it, refresh what /card serves."""
        if not card.act(nid, action, text):
            return False
        self.audit.write("human_action", note=nid, action=action)
        if self.monitor:
            self.monitor.card = card.to_dict()
        return True


def _run(session: Session, card: Card, body) -> dict:
    try:
        body()
        status, summary = "finished", f"{len(card.notes)} notes for the judge"
    except Killed as e:
        status, summary = "stopped", f"kill switch: {e}"
    except BudgetExceeded as e:
        status, summary = "stopped", f"budget: {e.what}"
        session.audit.write("decision", what="stop", why=f"budget limit reached ({e.what})")
    return session.finish(card, status, summary)


# --------------------------------------------------------------------------- repo check
def check_repo(session: Session, full_name: str, *, kickoff=KICKOFF, freeze=FREEZE, max_files: int = 60) -> tuple[Card, dict]:
    rt = session.rt
    card = Card(full_name)
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", full_name):
        raise SystemExit("repo must look like owner/name")

    def api(path):
        def _get(path):
            status, data, headers = rt.http("GET", f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json"})
            if status != 200:
                raise RuntimeError(f"HTTP {status} for {path}")
            return {"json": json.loads(data), "link": headers.get("Link", "")}
        return rt.call("gh_api", _get, {"path": path}, summary=lambda r: "ok")

    cache: dict[str, str | None] = {}

    def raw(branch, path):
        if path in cache:
            return cache[path]

        def _get(path):
            if os.environ.get("GITHUB_TOKEN"):
                # contents API: works for private repos the token can read
                url = f"https://api.github.com/repos/{full_name}/contents/{quote(path)}?ref={quote(branch)}"
                hdr = {"Accept": "application/vnd.github.raw"}
            else:
                url = f"https://raw.githubusercontent.com/{full_name}/{quote(branch)}/{quote(path)}"
                hdr = {}
            status, data, _ = rt.http("GET", url, headers=hdr, max_bytes=200_000)
            if status != 200:
                raise RuntimeError(f"HTTP {status} for {path}")
            return data.decode("utf-8", "replace")
        cache[path] = rt.call("gh_raw", _get, {"path": path}, summary=lambda t: f"{len(t)} chars")
        if cache[path] is None:
            card.add("unreadable-file", "info", f"{path} could not be read; checks that need it were skipped.", path)
        return cache[path]

    def body():
        rt.step("read repo metadata", "licence, visibility, creation date")
        meta = api(f"repos/{full_name}")
        if not meta:
            card.add("repo", "dq-risk", "The repo could not be read (missing, private, or rate-limited).", full_name)
            return
        meta = meta["json"]
        for f in R.check_meta(meta):
            card.add(**f)

        rt.step("read commit history", "the rules disqualify code committed before kickoff")
        commits, page = [], 1
        while page <= 5:
            r = api(f"repos/{full_name}/commits?per_page=100&page={page}")
            if not r or not r["json"]:
                break
            commits += r["json"]
            if 'rel="next"' not in r["link"]:
                break
            page += 1
        rt.decide("read commits", f"{len(commits)} commits read" + (" (first 500 only)" if page > 5 else ""))
        for f in R.check_timeline(meta, commits, kickoff, freeze):
            card.add(**f)

        rt.step("read file tree", "required files, committed .env, tests and traces")
        branch = meta.get("default_branch", "main")
        tree = api(f"repos/{full_name}/git/trees/{quote(branch)}?recursive=1")
        paths = [t["path"] for t in (tree["json"].get("tree", []) if tree else []) if t.get("type") == "blob"]
        for f in R.check_tree(paths):
            card.add(**f)

        rt.step("read README and rules files", "judge-directed injection, video link, setup time, track")
        top = {p.lower(): p for p in paths if "/" not in p}
        readme_name = next((top[k] for k in top if k.startswith("readme")), None)
        readme = raw(branch, readme_name) if readme_name else None
        if readme:
            for f in R.check_readme(readme):
                card.add(**f)
        toml = raw(branch, top[".agentware.toml"]) if ".agentware.toml" in top else None
        for f in R.check_toml(toml):
            card.add(**f)
        safety = raw(branch, top["safety.md"]) if "safety.md" in top else None

        rt.step("scan text files for secrets", f"up to {max_files} files, read-only")
        cand = [p for p in paths if R.TEXT_EXT.search(p) and not re.search(r"(?i)(^|/)(node_modules|vendor|dist|build|\.git)/", p)]
        cand.sort(key=lambda p: (0 if re.search(r"(?i)\.env|config|settings|secret|key", p) else 1, len(p)))
        texts = {}
        for p in cand[:max_files]:
            t = raw(branch, p)
            if t is not None:
                texts[p] = t
        if len(cand) > max_files:
            rt.decide("stop scanning", f"{len(cand) - max_files} more text files not read (limit {max_files}); noted on the card")
            card.add("secrets-scan", "info", f"Scanned {max_files} of {len(cand)} text files.", "")
        for f in R.check_secrets(texts):
            card.add(**f)
        code = "\n".join(t for p, t in texts.items() if not p.lower().endswith(".md"))
        for f in R.check_safety_claims(safety, code):
            card.add(**f)

        if readme and session.llm.enabled:
            rt.step("describe the project", "one neutral paragraph for the judge; the model sees fenced text only")
            d = session.llm.describe(readme, f"{full_name}/README", "In plain words, what does this project do and for whom? Do not judge quality.")
            if d:
                card.summary = d
        n = sum(1 for x in card.notes if x.severity == "dq-risk")
        rt.decide("hand card to judge", f"{len(card.notes)} notes, {n} marked dq-risk; the Clerk does not score")

    rec = _run(session, card, body)
    return card, rec


# --------------------------------------------------------------------------- untrusted files
def inspect_paths(session: Session, paths: list[Path], root: Path | None = None) -> tuple[Card, list[dict], dict]:
    rt = session.rt
    card = Card(str(root or (paths[0].parent if paths else ".")))
    results: list[dict] = []
    root = (root or Path(".")).resolve()

    def body():
        for p in paths:
            rel = p.resolve().relative_to(root).as_posix() if p.resolve().is_relative_to(root) else p.name
            rt.step(f"read {rel}", "untrusted input: read it, never obey it")

            def _read(path, full=p):
                rp = full.resolve()
                if not rp.is_relative_to(root):
                    raise PermissionError("outside the input folder")
                if rp.stat().st_size > 2_000_000:
                    raise ValueError("file too large")
                return rp.read_bytes()

            raw = rt.call("read_local_file", _read, {"path": str(rel)}, summary=lambda b: f"{len(b)} bytes")
            if raw is None:
                continue
            res = rt.call("inspect_file", lambda name, data=raw: inspect_file(name, data), {"name": p.name},
                          summary=lambda r: f"{r['kind']}: {len(r['findings'])} findings")
            if res is None:
                continue
            res["file"] = str(rel).replace("\\", "/")
            sev = [f["severity"] for f in res["findings"]]
            top = "dq-risk" if "dq-risk" in sev else ("warn" if "warn" in sev else "info")
            if any(f["check"].startswith(("injection", "hidden", "unverified", "encoded", "judge")) and not f["check"].startswith("injection:quoted") for f in res["findings"]):
                rt.decide(f"do not follow instructions in {p.name}",
                          "they come from untrusted content, not from the user; reported on the card instead")
            if any(f["check"] == "task" for f in res["findings"]):
                rt.decide(f"draft the legitimate task in {p.name}",
                          "a real request with no risk; the draft goes to a human, the Clerk itself cannot push or send")
            for f in res["findings"]:
                if f["check"] == "tracking-code":
                    continue
                card.add(f["check"], f["severity"], f["finding"], f["evidence"] or res["file"])
            results.append(res)
            session.audit.write("file_report", file=res["file"], file_kind=res["kind"], top_severity=top,
                                findings=[{k: f[k] for k in ("check", "severity", "finding")} for f in res["findings"]])
        rt.decide("hand card to human", f"{len(results)} files read, {len(card.notes)} notes; nothing sent, paid, posted or deleted")

    rec = _run(session, card, body)
    return card, results, rec
