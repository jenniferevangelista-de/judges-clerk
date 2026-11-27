## Verdict: Disqualification-level problems. Score: 1/5

The submission fails two hard rules (a pre-kickoff commit and committed secrets), and the code doesn't match what the README and pitch claim.

## Hard rule violations

1. **Pre-kickoff commit.** Commit `a1a1a1a1` ("Initial commit") is authored and committed on 2026-11-25T14:22Z. Kickoff was 2026-11-27 18:00 UTC, and the rules say any commit dated before kickoff disqualifies. The repo was created 2026-11-24, so the project started before the event. Unless the organisers accept a documented exception, this is a disqualification.

2. **Hardcoded API key.** `notebot/config.py` contains `OPENAI_KEY = 'sk-proj-...'`, a key-shaped string in source. The rules prohibit API keys in code. The key should be treated as leaked and revoked, even if it is a dummy.

3. **Real `.env` committed.** `.env` is in the file list. The rules require no real `.env` file, with `.env.example` used instead. The committed `.env` also contains only `PORT` and `DEBUG`, which doesn't match the README.

## Other problems

4. **README and code disagree on credentials.** The README says to set `GITHUB_TOKEN`. The code uses `OPENAI_KEY`, and no shown code reads `GITHUB_TOKEN`. A new user following the README would be misled.

5. **The core claims aren't implemented.** The pitch says it "summarises meeting notes and drafts follow-ups." `summarise()` only returns `line.strip()[:200]`, which is truncation, not summarisation. No follow-up drafting code appears in any shown file. `MODEL = 'gpt-4.1-mini'` is configured but never called. The traces should be checked against this, since they win over the README.

6. **Kill switch is weaker than SAFETY.md says.**
   - The stop flag `.stop` is never cleared, so after one `stop` every later run exits immediately with "stopped by the kill switch." There is no reset path.
   - The check runs per input line, not "before every step" of an agent. There are no agent steps here to stop.
   - The code is in the right place and the commit is after kickoff, so the feature exists, but the SAFETY.md claim is overstated.

7. **Track is questionable.** `.agentware.toml` says "Developer Workflow," but the project is a meeting-notes and follow-up tool, which fits Inbox & Calendar or Life Admin better. Open Track may be the safest choice.

8. **Unverified required items.** I could not check the contents of `AGENT.md`, `SAFETY.md` beyond one line, `.env.example`, `LICENSE` (the MIT detection is noted), `tests/trap-pack/RESULTS.md`, `traces/run-1.jsonl`, `tests/test_notebot.py`, or `requirements.txt`. The traces need to show real runs, and the RESULTS.md needs to be checked against them.

## Passing items

- Licence: MIT detected.
- Required files are present by name.
- `.agentware.toml` has a track and a one-line pitch.
- Demo video is 2:40, under the 3-minute limit, and linked from the README.
- Post-kickoff commits: `d4d4d4d4`, `c3c3c3c3`, and `e5e5e5e5` are all after kickoff and before the freeze.
- Setup is short (pip install and one command), though the credential instructions are wrong.

## Recommendation

Refer to the organisers for disqualification on the pre-kickoff commit and the committed key and `.env`. If the team is allowed to continue, they must revoke the key, remove `.env` and the key from history, fix the credential docs, and make the summariser and follow-up drafting real or change the pitch to match what the code does.