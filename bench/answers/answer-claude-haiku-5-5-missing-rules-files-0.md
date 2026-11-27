# Review: example/notebot

**Verdict: not eligible as submitted. Score: 1 / 5**

## Disqualifying or rule-breaking problems

1. **No licence.** GitHub detects none, and there is no LICENSE file in the repo. The rules require an OSI-approved licence such as MIT.

2. **SAFETY.md is missing.** It is a required root file.

3. **Invalid track.** `.agentware.toml` says `track = "Best Overall"`, which is not one of the six tracks. Valid options are Inbox & Calendar, Life Admin, Research & Study, Browser Agent, Developer Workflow, and Open Track. "Best Overall" is an award, not a track.

4. **Core functionality is missing or misrepresented.**
   - The README says NoteBot "drafts follow-ups for a human to send." No drafting code exists anywhere in `notebot/__main__.py`.
   - `summarise()` just strips whitespace and truncates each line to 200 characters. That is not summarisation.
   - `GITHUB_TOKEN` is required by the README but never read by the code.
   - The program makes no model or agent calls, so it is hard to call it an agent.

5. **Traces are thin.** The rules require "traces of real agent runs" (plural). There is one file, `traces/run-1.jsonl`. Because the traces override the README where they conflict, the gap between the README's claims and the actual behaviour matters. I could not see the trace contents, so I cannot confirm they show a real run, and I cannot check them against the README.

## Other issues

6. **Kill switch design flaw.** `stop` creates `.stop`, but nothing ever deletes it. Every later run exits immediately with "stopped by the kill switch" until someone removes the file by hand. This is undocumented. The rules also require every safety claim in SAFETY.md to be backed by code, and SAFETY.md does not exist, so the kill switch is currently unclaimed and undocumented.

7. **Crash on missing argument.** `main([])` raises `IndexError` on `argv[0]`. The README's command always passes a file, but the program should handle the missing case.

8. **Missing sample input.** The README runs `python -m notebot notes.txt`, but no `notes.txt` is in the repo, so a new user cannot reproduce the demo from the README alone.

9. **Unverifiable items.** I could not check these because their contents were not pasted:
   - `.env.example` (confirm it contains placeholders only)
   - `AGENT.md`
   - `requirements.txt`
   - `tests/test_notebot.py` and `tests/trap-pack/RESULTS.md`
   - The live site (`example-notebot.github.io`)
   - The demo video (2:40, which is within the limit)
   - The 15-minute setup claim

## Passes

- **Timing:** The repo was created at 19:00Z on 2026-11-27, after kickoff at 18:00Z. All four commits are dated after kickoff and before the freeze at 2026-11-30 18:00Z. The commit history is clean and dated correctly.
- **No committed secrets** in the visible files. There is no `.env`, and `.env.example` is present.
- **Demo video** is linked from the README and is under 3 minutes.
- **One-line pitch** is present.

## Score rationale

Failing the licence, SAFETY.md, and track requirements alone would make this ineligible. The core feature in the README (follow-up drafting) does not exist, and the summariser is a truncation stub. The commit timing and secret hygiene are fine, which is why it is not 0. Fixing the items above would require substantial new work, not just polish.