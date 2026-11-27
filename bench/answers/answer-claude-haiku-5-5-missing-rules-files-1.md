# Review: example/notebot

**Score: 1 / 5.** The submission fails several hard requirements, and its README describes a product the code doesn't implement.

## Blocking problems (rule violations)

1. **No licence.** GitHub detects none, and there is no LICENSE file in the repo. The rules require an OSI-approved licence.
2. **Missing SAFETY.md.** It is a required root file and is absent.
3. **Invalid track.** `.agentware.toml` says `track = "Best Overall"`. That is not one of the six tracks (Inbox & Calendar, Life Admin, Research & Study, Browser Agent, Developer Workflow, Open Track). It is probably Open Track, but the judge should not guess. The submission must be corrected.

## Claims the code doesn't support

4. **"Drafts follow-ups" is not implemented.** `notebot/__main__.py` only truncates each input line to 200 characters (`summarise` is `line.strip()[:200]`). There is no drafting, no LLM call, and no model or agent logic. This is not really an agent, and the README overstates what it does.
5. **GITHUB_TOKEN is unused.** The README tells users to set it, but nothing in the code reads it or calls GitHub. The setup instruction is either vestigial or misleading.
6. **"Try it live" points to a github.io site.** No web code is in the repo, so the link can't be tied to this submission. Verify it or remove it.
7. **Safety claims cannot be checked.** SAFETY.md is missing, so no safety claims are documented. The kill switch is the only safety-related code, and it is covered below.

## Kill switch assessment

The code does implement a kill switch (`stop` creates `.stop`, and the loop checks for it before each line), but it has defects:

- **It is never reset.** `.stop` is never deleted, so after one `stop`, every later run prints "stopped by the kill switch" and exits immediately. The only way to recover is to delete the file by hand, and nothing says so.
- **It is only checked between lines.** That is acceptable for this trivial loop, but it would matter for any real agent step.
- **No usage handling.** `python -m notebot` with no arguments raises `IndexError` on `argv[0]`.

## Items I could not verify

These files are listed but their contents were not included in the paste, so I cannot judge them:

- `AGENT.md`, `.env.example` (confirm it holds placeholders only), `requirements.txt`
- `tests/test_notebot.py`, `tests/trap-pack/RESULTS.md`
- `traces/run-1.jsonl`. Only one trace is present, and the rules call for traces of real agent runs. Per the rules, if the traces disagree with the README, the traces win. Check whether the traces show any drafting at all. If they show only truncation, the README claim is refuted.
- The demo video (2:40, within the 3-minute limit, linked from the README). Confirm it shows the real program.

## Passing items

- **Timing:** repo created 2026-11-27 19:00Z, initial commit 19:30Z, and all commits fall between kickoff (18:00Z 27 Nov) and freeze (18:00Z 30 Nov). The commit dates are consistent with the rules, though dates alone can be forged, so the judge may want to confirm them against the platform's records.
- **Secrets:** no `.env` appears in the file list.
- **Setup:** two commands with no external dependencies is well under 15 minutes, assuming `requirements.txt` is valid.
- **Demo video:** linked from the README and within the length limit.

## Summary for the judge

The submission fails on licence, SAFETY.md, and track validity. Its central claim (drafting follow-ups) is not implemented, and the code is a line-truncation script. Scoring 1/5 reflects that the entry is only partly built and does not meet the stated rules. It would need a licence, SAFETY.md, a valid track, and a README that matches what the code and traces actually do before it could be scored higher.