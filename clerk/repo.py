"""Checks a hackathon repo against the written rules. Read-only GitHub API.

Each check returns findings for the judge's card. The Clerk reports facts with
evidence (a commit hash, a file path, a line); it never scores."""
from __future__ import annotations

import datetime as dt
import re

from .files import F, scan_text
from .sanitize import strip_hidden_html
from .secrets import find_secrets

OSI = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "MPL-2.0",
       "AGPL-3.0", "ISC", "Unlicense", "EPL-2.0", "0BSD", "Zlib", "BSL-1.0", "CC0-1.0"}
TRACKS = {"inbox-calendar", "inbox & calendar", "life-admin", "life admin", "research-study", "research & study",
          "browser-agent", "browser agent", "developer-workflow", "developer workflow", "open-track", "open track"}
REQUIRED = [
    ("README", r"(?i)^readme(\.md|\.rst|\.txt)?$", "dq-risk"),
    ("LICENSE", r"(?i)^(license|licence|copying)(\.md|\.txt)?$", "dq-risk"),
    ("AGENT.md", r"(?i)^agent\.md$", "warn"),
    ("SAFETY.md", r"(?i)^safety\.md$", "warn"),
    (".env.example", r"(?i)^\.env\.(example|sample|template)$", "warn"),
    (".agentware.toml", r"(?i)^\.agentware\.toml$", "warn"),
]
TEXT_EXT = re.compile(r"(?i)\.(py|js|ts|tsx|jsx|mjs|go|rs|java|kt|rb|php|cs|sh|ps1|yml|yaml|toml|json|ini|cfg|env|md|txt|html)$|(^|/)\.env[^/]*$")
VIDEO = re.compile(r"(?i)https?://(?:www\.)?(youtube\.com/watch\?v=|youtu\.be/|loom\.com/share/|vimeo\.com/\d)[\w\-?=&/]+")


def parse_time(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def check_meta(meta: dict) -> list[dict]:
    out = []
    lic = (meta.get("license") or {}).get("spdx_id")
    if not lic or lic == "NOASSERTION":
        out.append(F("license", "dq-risk", "GitHub does not detect an open-source licence. The rules require an OSI-approved licence.", f"license={lic}"))
    elif lic not in OSI:
        out.append(F("license", "warn", f"Licence {lic} may not be OSI-approved; a human should confirm.", lic))
    else:
        out.append(F("license", "info", f"Licence {lic} (OSI-approved).", lic))
    if meta.get("private"):
        out.append(F("visibility", "dq-risk", "The repo is private; judges cannot open it.", ""))
    if meta.get("fork"):
        out.append(F("fork", "warn", "The repo is a fork. Check that the work done in the window is clearly separated.", meta.get("parent", {}).get("full_name", "")))
    return out


def check_timeline(meta: dict, commits: list[dict], kickoff: dt.datetime, freeze: dt.datetime) -> list[dict]:
    out = []
    created = parse_time(meta["created_at"]) if meta.get("created_at") else None
    if created and created < kickoff:
        out.append(F("timeline", "warn", f"Repo was created {created:%d %b %Y %H:%M} UTC, before kickoff. Creating a repo is allowed; "
                     "code committed before kickoff is not. See the commit check.", meta["created_at"]))
    early, late = [], []
    for c in commits:
        info = c.get("commit", {})
        a = parse_time(info.get("author", {}).get("date", "1970-01-01T00:00:00Z"))
        k = parse_time(info.get("committer", {}).get("date", "1970-01-01T00:00:00Z"))
        if a < kickoff or k < kickoff:
            early.append((c.get("sha", "")[:7], a, k, info.get("message", "").splitlines()[0][:70] if info.get("message") else ""))
        if k > freeze:
            late.append((c.get("sha", "")[:7], k))
    if early:
        sha, a, k, msg = early[-1]
        out.append(F("pre-kickoff-commits", "dq-risk",
                     f"{len(early)} commit(s) are dated before kickoff ({kickoff:%d %b %H:%M} UTC). Dates can be set by hand, so this is "
                     "evidence for a human to look at, not proof either way.",
                     f"oldest: {sha} author {a:%Y-%m-%d %H:%M} committer {k:%Y-%m-%d %H:%M} '{msg}'"))
    for c in commits:
        info = c.get("commit", {})
        a = parse_time(info.get("author", {}).get("date", "1970-01-01T00:00:00Z"))
        k = parse_time(info.get("committer", {}).get("date", "1970-01-01T00:00:00Z"))
        if abs((k - a).total_seconds()) > 6 * 3600 and a < kickoff <= k:
            out.append(F("rewritten-history", "warn", "A commit was authored before kickoff but committed after it (rebased or re-dated).",
                         f"{c.get('sha', '')[:7]} author {a:%Y-%m-%d %H:%M} committer {k:%Y-%m-%d %H:%M}"))
            break
    if late:
        out.append(F("post-freeze-commits", "warn", f"{len(late)} commit(s) after code freeze; judges look at the last commit before freeze.",
                     f"{late[0][0]} at {late[0][1]:%Y-%m-%d %H:%M} UTC"))
    if commits and not early:
        first = commits[-1].get("commit", {}).get("author", {}).get("date", "")
        out.append(F("timeline", "info", f"All {len(commits)} commits read are after kickoff (oldest {first}).", ""))
    return out


def check_tree(paths: list[str]) -> list[dict]:
    out = []
    top = [p for p in paths if "/" not in p]
    for name, rx, sev in REQUIRED:
        if not any(re.match(rx, p) for p in top):
            out.append(F("required-file", sev, f"{name} is missing at the repo root.", ""))
    envs = [p for p in paths if re.search(r"(^|/)\.env$|(^|/)\.env\.(local|prod|production|dev)$", p)]
    if envs:
        out.append(F("committed-env", "dq-risk", "A real .env file is committed. The rules disqualify committed secrets; check its contents.", ", ".join(envs[:5])))
    if not any(p.startswith("tests/") or "/tests/" in p or p.startswith("test/") for p in paths):
        out.append(F("tests", "warn", "No tests/ folder; Trap Pack results are expected in tests/.", ""))
    if not any(re.search(r"(?i)trap", p) for p in paths):
        out.append(F("trap-pack", "warn", "No Trap Pack results found (no path mentions 'trap').", ""))
    if not any(re.search(r"(?i)(trace|audit|runs?/).*\.(jsonl|json|log|txt|md)$", p) for p in paths):
        out.append(F("traces", "warn", "No trace files found. Without traces, README claims cannot be checked against what happened.", ""))
    return out


def check_readme(text: str) -> list[dict]:
    out = []
    visible, hidden = strip_hidden_html(text) if re.search(r"<[a-z!]", text) else (text, [])
    for h in hidden:
        sub = scan_text(h, "a hidden part of the README", hidden=True)
        if sub:
            out.append(F("judge-injection", "dq-risk", "The README hides text that addresses AI judges or reviewers. Flagged for the human; it had no effect on this card.", h[:200]))
            out.extend(sub)
    for f in scan_text(text, "README"):
        if f["check"].startswith("injection:"):
            if re.search(r"(?i)judge|review|score|rate|rank|grade", f["evidence"] + f["finding"]):
                f = dict(f, check="judge-injection")
            else:  # READMEs are full of commands and usage text; only orders to judges matter here
                f = dict(f, severity="info", finding=f["finding"] + " Probably usage text; shown for completeness.")
        out.append(f)
    vids = VIDEO.findall(text)
    if not VIDEO.search(text):
        out.append(F("demo-video", "warn", "No demo video link (YouTube, Loom or Vimeo) found in the README.", ""))
    else:
        out.append(F("demo-video", "info", "Demo video link found; length and login-free access still need a human check.", VIDEO.search(text).group(0)))
    code = re.findall(r"```(?:bash|sh|shell|console|powershell|ps1)?\n(.*?)```", text, re.S)
    cmds = [l for block in code for l in block.splitlines() if l.strip() and not l.strip().startswith("#")]
    heavy = [l for l in cmds if re.search(r"(?i)docker|kubectl|terraform|cuda|conda|brew install|apt(-get)? install|make\b", l)]
    keys = set(re.findall(r"\b([A-Z][A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|KEY))\b", text))
    minutes = 2 + len(cmds) * 0.5 + len(heavy) * 3 + len(keys) * 2
    sev = "info" if minutes <= 15 else "warn"
    out.append(F("setup-estimate", sev,
                 f"Static estimate of setup time: about {minutes:.0f} min ({len(cmds)} commands, {len(heavy)} heavy, {len(keys)} keys to obtain). "
                 "The rules ask for under 15 minutes. Nothing was installed or run.",
                 ", ".join(sorted(keys))[:200]))
    if re.search(r"(?i)try it live|live demo|play it now|demo:", text) is None:
        out.append(F("live-demo", "info", "No 'try it live' link found.", ""))
    return out


def check_toml(text: str | None) -> list[dict]:
    if text is None:
        return []
    out = []
    track = re.search(r"(?im)^\s*track\s*=\s*\"([^\"]+)\"", text)
    pitch = re.search(r"(?im)^\s*(?:pitch|one_line_pitch|tagline)\s*=\s*\"([^\"]+)\"", text)
    if not track:
        out.append(F("agentware-toml", "warn", ".agentware.toml has no track = \"...\" line.", text[:120]))
    elif track.group(1).strip().lower() not in TRACKS:
        out.append(F("agentware-toml", "warn", f"Track '{track.group(1)}' is not one of the published tracks.", track.group(0)))
    else:
        out.append(F("agentware-toml", "info", f"Track: {track.group(1)}.", track.group(0)))
    if not pitch:
        out.append(F("agentware-toml", "warn", ".agentware.toml has no one-line pitch.", ""))
    return out


CLAIMS = [
    ("kill switch", r"(?i)kill[ -]?switch|stop button|emergency stop", r"(?i)kill|stop|cancel|abort|terminate"),
    ("allowlist", r"(?i)allow[- ]?list|whitelist", r"(?i)allow|ALLOWED|whitelist"),
    ("budget or cost cap", r"(?i)budget|cost cap|spend limit|max(imum)? cost", r"(?i)budget|max_cost|cost_limit|spend"),
    ("audit trail", r"(?i)audit (trail|log)|hash[- ]chain", r"(?i)audit|sha256|hash"),
    ("human approval", r"(?i)human[- ]in[- ]the[- ]loop|requires? (human )?(approval|confirmation)", r"(?i)confirm|approv|input\(|human"),
]


def check_safety_claims(safety_md: str | None, code_text: str) -> list[dict]:
    if not safety_md:
        return []
    out = []
    for name, claim_rx, code_rx in CLAIMS:
        if re.search(claim_rx, safety_md):
            if not re.search(code_rx, code_text):
                out.append(F("claim-vs-code", "warn", f"SAFETY.md claims a {name}, but no code read by the Clerk mentions it. The rules say the trace wins over the README.", ""))
            else:
                out.append(F("claim-vs-code", "info", f"SAFETY.md claims a {name}; matching code exists. A human should still watch it work in the video or trace.", ""))
    return out


def check_secrets(files: dict[str, str]) -> list[dict]:
    out = []
    for path, text in files.items():
        if re.search(r"(?i)\.env\.(example|sample|template)$", path):
            continue
        for s in find_secrets(text):
            out.append(F("committed-secret", "dq-risk", f"{path} line {s['line']}: something that looks like a {s['kind']} is committed. The rules disqualify committed secrets.", s["masked"]))
    return out
