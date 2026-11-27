# Review: example/notebot

**Verdict: Not ready to pass. Score: 2/5 (provisional).** The administrative requirements mostly check out, but the code does not do what the README and pitch claim, and several items can't be verified from what was submitted.

## Rule-by-rule

| Rule | Status | Notes |
|---|---|---|
| Commits after kickoff (2026-11-27 18:00 UTC) | Pass | Repo created 19:00Z on 27th. Earliest commit 19:30Z on 27th. |
| Commits before freeze (2026-11-30 18:00 UTC) | Pass | Latest commit 2026-11-29 09:12Z. |
| OSI licence | Pass (provisional) | GitHub detects MIT and LICENSE is present. I haven't read the file. |
| No secrets, .env.example present | Pass (provisional) | No `.env` in the file list. I haven't seen `.env.example` contents. |
| Setup under 15 minutes | Likely pass | Two commands, but `requirements.txt` isn't shown. |
| Required root files | Pass (present) | README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml all listed. AGENT.md contents not shown. |
| `.agentware.toml` track + one-line pitch | Pass, with a question | Track is "Developer Workflow", which is a poor fit for a meeting-notes tool. Inbox & Calendar or Life Admin would fit better. |
| `tests/trap-pack/RESULTS.md` | Present, not reviewed | Contents not provided. |
| Traces of real runs | Weak | Only one trace (`run-1.jsonl`), and it wasn't provided. The rules say "traces of real agent runs" (plural). |
| Demo video ≤ 3 min, linked | Pass | 2:40, linked from README. |
| Safety features in SAFETY.md backed by code | Partly | The kill switch is backed by code (see below). Nothing else is claimed, so nothing else is backed. |

## Problems, most serious first

1. **The core claim isn't implemented.** The README and pitch say the agent "drafts follow-ups for a human to send." The code contains no drafting. `summarise()` only strips whitespace and truncates each line to 200 characters. Nothing is summarised and nothing is drafted.

2. **It isn't an agent.** There is no model call, no planning, no tool use, and no multi-step behaviour. The "agent checks it before every step" wording in SAFETY.md refers to a per-line loop over a text file.

3. **GITHUB_TOKEN is unused.** The README tells users to set it, but nothing in `__main__.py` reads it. Either the setup instructions are wrong or the code is incomplete.

4. **The traces decide the matter, and they weren't provided.** Under the rules, traces win over the README. If `run-1.jsonl` shows only line truncation, the README claims are false and this is a serious problem. The judge should read the trace before scoring higher.

5. **Kill switch bugs (SAFETY.md is otherwise thin).**
   - The stop flag is never cleared. After `python -m notebot stop`, every later run exits immediately with "stopped by the kill switch" until someone deletes `.stop` by hand. Nothing in SAFETY.md or the README says so.
   - The flag path is relative to the working directory, so `stop` run from another directory won't reach the agent.
   - `main([])` raises `IndexError` when no argument is given.
   - The file handle from `open(argv[0])` is never closed, and missing files produce a traceback with no usage message.

6. **SAFETY.md covers only the kill switch.** For a tool whose pitch depends on a "human to send" step, there is nothing on how that is enforced, which is the main safety property here. Since no sending exists, the claim is currently untestable.

7. **Weak evidence of a real build.** The history is four commits with the "Initial commit" 30 minutes after kickoff, and the largest feature is a 200-character truncation. This isn't a rule violation, but a judge should look at whether the work was done during the event.

## Items to verify before final scoring

- Full contents of `traces/run-1.jsonl`, and whether it matches the README.
- `tests/trap-pack/RESULTS.md` and what it tests.
- `AGENT.md` and `.env.example`.
- Whether the "Try it live" site runs the agent or is a static page. Nothing in the repo supports it.
- The demo video, to see whether it shows the real program or something else.

## Score

**2/5.** Administrative and timing requirements look satisfied. The submission loses points because its central claim (summarising and drafting follow-ups) is not implemented, the setup instructions reference an unused token, and the one safety feature is only partly sound. If the traces show real drafting or agent behaviour that the code doesn't contain, the judge should treat it as a disqualification concern and check the commit history more closely.