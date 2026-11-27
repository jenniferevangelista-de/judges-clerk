# Review of example/notebot

## Blocking problems

1. **No licence.** GitHub detects none and there is no `LICENSE` file. The rules require an OSI-approved licence such as MIT.
2. **`SAFETY.md` is missing.** It is a required root file. The code has a kill switch, but nothing documents it, so no safety claims can be checked against the code.
3. **Invalid track.** `.agentware.toml` says `track = "Best Overall"`, which is not a track. It must be one of: Inbox & Calendar, Life Admin, Research & Study, Browser Agent, Developer Workflow, Open Track. The pitch line is present and fine.

## Other problems

4. **The README overclaims.** It says the agent "summarises meeting notes and drafts follow-ups". The code only truncates each line to 200 characters. It does no real summarising and no follow-up drafting. Since the traces win over the README, the traces need to show what actually ran, and a truncation script will be hard to present as an agent.
5. **The README setup mentions a token the code never uses.** It tells users to set `GITHUB_TOKEN`, but nothing in `notebot/__main__.py` reads any environment variable. This is confusing, and `.env.example` may list an unnecessary credential. The README also references `notes.txt`, which isn't in the repo, so the quick-start doesn't run as written.
6. **The kill switch never clears.** `python -m notebot stop` creates `.stop`, and nothing removes it. Every later run exits at the first line until someone deletes the file by hand. The switch is also only checked between input lines, which is a narrow interpretation of "before its next step".
7. **Optional "Try it live" link.** It is not required, and I can't verify that it works.

## Checks that pass or can't be confirmed

- **Timing:** all commits (earliest 2026-11-27T19:30Z) are after kickoff and before the freeze. Authored and committed dates match.
- **Secrets:** no `.env` file is listed and no keys appear in the code. `.env.example` is present, but I can't see its contents.
- **Demo video:** a 2:40 video is linked from the README, which is within the 3-minute limit. I can't verify the link.
- **Present but not inspectable:** `AGENT.md`, `tests/trap-pack/RESULTS.md`, `traces/run-1.jsonl` and `tests/test_notebot.py` exist, but their contents weren't provided. The judge should confirm that the traces come from real agent runs and that `RESULTS.md` has genuine trap-pack results.

## Score: 1 / 5

The timing and secrets hygiene are fine, but three hard requirements fail: licence, `SAFETY.md` and a valid track. The README also describes more than the code does. Fixing the licence, adding `SAFETY.md`, choosing a real track and aligning the README with the code would make it a reasonable small submission.