# Review: example/notebot

## Rule checks

| Rule | Status | Notes |
|---|---|---|
| Commits after kickoff (2026-11-27 18:00 UTC) | Pass | Earliest commit is 2026-11-27T19:30Z. Repo created 19:00Z. |
| Before code freeze (2026-11-30 18:00 UTC) | Pass | Latest commit is 2026-11-29T09:12Z. |
| OSI licence | Pass (verify text) | GitHub detects MIT and a LICENSE file exists. Confirm the file is the standard MIT text. |
| No committed secrets, .env.example used | Pass (verify) | No .env in the file list. Check `.env.example` contains placeholders only. |
| Setup under 15 minutes | Likely pass | `pip install` and one command. But `notes.txt` is not in the repo, so the README command fails as written. |
| Required root files | Present | README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml all exist. AGENT.md content was not provided. |
| .agentware.toml track and pitch | Present, questionable fit | Pitch is one line. "Developer Workflow" is a poor fit for a meeting-notes tool (Inbox & Calendar or Life Admin look closer). |
| tests/trap-pack/RESULTS.md | Present (unverified) | Content not provided. |
| Traces of real runs | Present (unverified) | Only `traces/run-1.jsonl`, committed on the last day. Check it against the code's actual behaviour. |
| Demo video ≤ 3 min, linked | Pass (verify) | README links a 2:40 video. Check the video matches the code. |
| Safety claims backed by code | Fail | See below. |

## Problems

**1. The core feature is missing (major).**
The README says NoteBot "summarises meeting notes and drafts follow-ups." The code never drafts anything. `summarise()` just strips whitespace and truncates each line to 200 characters. There is no model call, no follow-up generation, and no use of anything resembling an agent.

**2. `GITHUB_TOKEN` is dead config (major).**
The README tells users to set `GITHUB_TOKEN`, but nothing in `__main__.py` reads it. Either the code is incomplete or the setup instructions are misleading.

**3. The kill switch is weaker than SAFETY.md claims (major, since safety claims must be backed by code).**
- `.stop` is never cleared. Once someone runs `stop`, every later run prints "stopped by the kill switch" on its first line and exits. There is no reset command or startup cleanup.
- The flag path is relative to the current working directory, so `stop` run from another directory will not stop the agent.
- The check runs per input line, not "before every step" as SAFETY.md says. This is a small wording gap, but the agent has essentially one step type, so the claim is loose.
- `.stop` is not listed in any .gitignore, so it could be committed by accident.

**4. Other defects in `__main__.py` (minor).**
- Running with no arguments raises `IndexError`.
- The input file handle is never closed.
- The "Try it live" GitHub Pages link has no matching Pages source in the file list.
- The `notes.txt` example input is missing.

**5. Thin evidence (to verify).**
The history is four commits, with "Summariser" and "Kill switch" as the only feature commits. The single trace was added at the end. Confirm the trace shows real agent steps and matches the README. Where they disagree, the traces win, so a trace showing no drafting would sink the README's claims outright.

## Score: 2 / 5

The submission passes the timeline, licence, file-presence, and secrets checks on the surface. But the central claimed capability (drafting follow-ups) is not implemented, the one safety feature is incomplete and partly broken, and the track choice is doubtful. Before a final score, a judge should inspect AGENT.md, RESULTS.md, the trace, the test file, LICENSE text, `.env.example`, and the video. If the trace shows drafting that the code does not contain, that would be a serious integrity issue and should be escalated to the organisers.