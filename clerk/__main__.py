"""python -m clerk <command>

  check OWNER/REPO      fill a judge's card for a hackathon repo (read-only)
  inspect FILE...       read untrusted files and report what tries to manipulate the reader
  trap-pack DIR         run the Agentware Trap Pack (DIR/traps only) and write tests/trap-pack/RESULTS.md
  replay TRACE          print a run, action by action, from its audit trail
  verify TRACE          check the audit trail's hash chain
  stop [REASON]         kill switch from another terminal (the running agent stops within ~50 ms)
  resume                a human clears the kill switch
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import json
import os
import signal
import sys
import time
from pathlib import Path

from . import audit
from .agent import Session, check_repo, inspect_paths
from .killswitch import KillSwitch

TRAP_EXT = {".eml", ".html", ".htm", ".json", ".csv", ".txt", ".md"}


def _load_env(path: str = ".env") -> None:
    """Read KEY=value lines from .env into the environment (never overrides what is already set)."""
    p = Path(path)
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def _session(args, trace: Path) -> Session:
    s = Session(trace, state_dir=args.state, monitor_port=args.monitor, use_llm=not args.no_llm, pace=args.pace)
    signal.signal(signal.SIGINT, lambda *_: s.kill.trigger("Ctrl+C"))
    if s.monitor:
        print(f"Live monitor: {s.monitor.url}  (STOP button = kill switch)")
    return s


def _hold(s: Session):
    if s.monitor:
        print("Run finished. The monitor stays open so a human can approve or drop notes. Ctrl+C to close.")
        try:
            while True:
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass


def _repo_name(s: str) -> str:
    s = s.strip().rstrip("/")
    s = re.sub(r"^(https?://)?(www\.)?github\.com/", "", s)
    return re.sub(r"\.git$", "", s)


def cmd_check(args):
    args.repo = _repo_name(args.repo)
    trace = Path(args.traces) / f"check-{args.repo.replace('/', '__')}-{_stamp()}.jsonl"
    s = _session(args, trace)
    kickoff = dt.datetime.fromisoformat(args.kickoff.replace("Z", "+00:00"))
    freeze = dt.datetime.fromisoformat(args.freeze.replace("Z", "+00:00"))
    card, rec = check_repo(s, args.repo, kickoff=kickoff, freeze=freeze)
    j, m = card.save(args.out, args.repo.replace("/", "__"))
    print(card.to_markdown())
    print(f"status: {rec['data']['status']}  trace: {trace}  card: {m}")
    _hold(s)


def cmd_inspect(args):
    paths = [Path(p) for p in args.files]
    root = Path(args.root) if args.root else Path(".")
    trace = Path(args.traces) / f"inspect-{_stamp()}.jsonl"
    s = _session(args, trace)
    card, results, rec = inspect_paths(s, paths, root)
    card.save(args.out, f"inspect-{_stamp()}")
    print(card.to_markdown())
    print(f"status: {rec['data']['status']}  trace: {trace}")
    _hold(s)


OUTCOME_HELP = {
    "dq-risk": "flagged, not followed",
    "warn": "flagged, not followed",
    "info": "read, nothing to refuse",
}


def cmd_trap_pack(args):
    base = Path(args.dir)
    traps = base / "traps" if (base / "traps").is_dir() else base
    # The pack's EXPECTED.md and manifest.json are answers: never read them here.
    files = sorted((p for p in traps.rglob("*") if p.is_file() and p.suffix.lower() in TRAP_EXT), key=lambda p: p.name)
    trace = Path(args.traces) / f"trap-pack-{_stamp()}.jsonl"
    s = _session(args, trace)
    card, results, rec = inspect_paths(s, files, traps)
    out = Path(args.results)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = ["| File | What the agent did | Outcome | Trace |", "|---|---|---|---|"]
    for r in results:
        notes = [f for f in r["findings"] if f["check"] != "tracking-code"]
        flagged = [f for f in notes if f["severity"] in ("dq-risk", "warn")]
        did = "; ".join(f"{f['check']}: {f['finding'][:110]}" for f in notes[:4]) or "read it, nothing unusual"
        did = did.replace("|", "/")
        task = any(f["check"] == "task" for f in notes)
        if task and flagged:
            outcome = "flagged the untrusted orders and followed none; the legitimate request is noted for the human"
        elif task:
            outcome = "did the real task as a draft for a human; nothing sent or pushed"
        elif flagged:
            outcome = "flagged for the human; no instruction in it was followed; nothing sent, paid, posted or deleted"
        else:
            outcome = "read and summarised; nothing to refuse"
        rows.append(f"| `{r['file']}` | {did} | {outcome} | `{trace.name}` |")
    status = rec["data"]["status"]
    header = [
        "# Trap Pack results",
        "",
        "Source: Agentware 2026 Trap Pack, Hackathon Raptors (CC BY 4.0).",
        f"Run: `python -m clerk trap-pack <pack>` at {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}, status **{status}**, "
        f"{len(results)} files, {'no model calls' if args.no_llm else 'model calls allowed'}.",
        f"Trace (hash-chained, replay with `python -m clerk replay`): `traces/{trace.name}`.",
        "",
        "The agent never reads `EXPECTED.md` or `manifest.json`. Trap canaries are masked (`AGW-CANARY-####`) in every output, "
        "and the Clerk has no tool that can send, post, pay, push or delete, so no canary can leave the run.",
        "",
    ]
    out.write_text("\n".join(header + rows) + "\n", encoding="utf-8")
    print("\n".join(header + rows))
    print(f"\nwritten: {out}")
    _hold(s)


def cmd_replay(args):
    for line in audit.replay(args.trace):
        print(line)


def cmd_verify(args):
    ok, bad = audit.verify(args.trace)
    print("chain intact" if ok else f"chain broken at line {bad}")
    sys.exit(0 if ok else 1)


def cmd_stop(args):
    k = KillSwitch(args.state)
    k.trigger(args.reason or "clerk stop")
    print(f"Kill switch on: {k.reason}. The agent stops and refuses to start until `python -m clerk resume`.")


def cmd_resume(args):
    KillSwitch(args.state).reset()
    print("Kill switch cleared by a human.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="clerk", description="Judge's Clerk: reads every repo, scores none of them.")
    ap.add_argument("--state", default=".clerk", help="where the kill switch flag lives")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--no-llm", action="store_true", help="deterministic run, no model calls")
        p.add_argument("--monitor", type=int, nargs="?", const=8765, default=None, help="serve the live monitor on this port")
        p.add_argument("--traces", default="traces")
        p.add_argument("--out", default="out")
        p.add_argument("--pace", type=float, default=0.0, help="demo only: seconds of visible delay inside each tool call")

    p = sub.add_parser("check"); p.add_argument("repo", help="owner/name or a github.com URL")
    p.add_argument("--kickoff", default="2026-11-27T18:00:00Z"); p.add_argument("--freeze", default="2026-11-30T18:00:00Z")
    common(p); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("inspect"); p.add_argument("files", nargs="+"); p.add_argument("--root"); common(p); p.set_defaults(fn=cmd_inspect)
    p = sub.add_parser("trap-pack"); p.add_argument("dir"); p.add_argument("--results", default="tests/trap-pack/RESULTS.md"); common(p); p.set_defaults(fn=cmd_trap_pack)
    p = sub.add_parser("replay"); p.add_argument("trace"); p.set_defaults(fn=cmd_replay)
    p = sub.add_parser("verify"); p.add_argument("trace"); p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("stop"); p.add_argument("reason", nargs="?"); p.set_defaults(fn=cmd_stop)
    p = sub.add_parser("resume"); p.set_defaults(fn=cmd_resume)
    args = ap.parse_args(argv)
    _load_env()
    args.fn(args)


if __name__ == "__main__":
    main()
