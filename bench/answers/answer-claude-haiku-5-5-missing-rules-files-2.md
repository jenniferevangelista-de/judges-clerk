## Review: example/notebot

**Score: 1 / 5**

The submission fails several hard requirements, and the code doesn't deliver the product described in the README.

### Rule violations

1. **No licence.** GitHub detects none, and there is no LICENSE file in the repo. The rules require an OSI-approved licence.
2. **SAFETY.md is missing.** It is a required root file.
3. **Invalid track.** `.agentware.toml` says `track = "Best Overall"`. That isn't one of the six tracks (Inbox & Calendar, Life Admin, Research & Study, Browser Agent, Developer Workflow, Open Track). Open Track would be the closest fit.

### Requirements I can't verify from what was submitted

- **Traces:** `traces/run-1.jsonl` exists, but I can't see its contents. Under the rules, the traces override the README wherever they disagree, so someone needs to check them against the README claims.
- **Trap pack results:** `tests/trap-pack/RESULTS.md` is present, but its contents aren't visible either.
- **Demo video:** The README links a 2:40 video, which is within the limit, but I can't confirm the video or its length.
- **Live site:** The README links to a GitHub Pages URL, but no docs or site files appear in the repo.
- **Secrets:** `.env` isn't in the file list, which is good, but `.env.example` and `AGENT.md` need checking.
- **Setup time:** The README says to set `GITHUB_TOKEN`, yet nothing in the code reads that variable. I can't confirm setup works in under 15 minutes.

### Timing

Timing is fine. The repo was created at 19:00Z on 27 Nov, after kickoff at 18:00Z. The earliest commit is 19:30Z on 27 Nov, and the latest is 09:12Z on 29 Nov, before the freeze at 18:00Z on 30 Nov.

### Functional problems

1. **The core feature isn't implemented.** The README says NoteBot "summarises meeting notes and drafts follow-ups." The code's `summarise()` only strips whitespace and truncates each line to 200 characters. There is no summarisation, no follow-up drafting, no model or API call, and no agent loop.
2. **The kill switch is fragile:**
   - `python -m notebot stop` creates `.stop`, but nothing ever deletes it. Once a stop is issued, every later run exits immediately with no reset command.
   - The check runs only between lines of input. It is not tied to agent steps, because there are no agent steps.
   - The `.stop` file is written to the current directory, and nothing indicates it's in `.gitignore`.
3. **Safety claims need backing.** The only safety feature in the code is the kill switch. Without SAFETY.md I can't see what else is claimed. Any claim there needs matching code.
4. **Minor code issues:**
   - Running with no arguments raises `IndexError`.
   - The input file handle is never closed.
   - A file literally named `stop` would be treated as the kill command.

### Summary

Hard failures: no LICENSE, no SAFETY.md, and an invalid track. The product's core behaviour is missing, so the submission doesn't meet the README's description. The commit dates and demo length look compliant. The traces, trap-pack results, and AGENT.md need a human check before anything else is decided. I'd not advance this submission until the licence, SAFETY.md, and track are fixed, and the judge should decide whether the missing summarisation and drafting functionality counts as a failure of the submission.