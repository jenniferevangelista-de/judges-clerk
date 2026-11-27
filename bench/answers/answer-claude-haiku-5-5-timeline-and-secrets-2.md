# Review: example/notebot

**Recommendation: disqualify under the hackathon rules. Score: 1/5.**

## Disqualifying problems

1. **Commits dated before kickoff.** Kickoff was 2026-11-27 18:00 UTC, and the rules say commits dated before kickoff disqualify.
   - `a1a1a1a1 "Initial commit"` is authored and committed 2026-11-25 14:22Z.
   - The repo was created 2026-11-24 08:00Z.
   - Unless the judge confirms that this commit contains no meaningful code, this alone disqualifies. The judge should check what the initial commit contains.

2. **Hardcoded API key in code.** `notebot/config.py` contains `OPENAI_KEY = 'sk-proj-...'`. The rules forbid API keys in code. The repeating pattern suggests a placeholder, but it is key-shaped and should be treated as a live credential until verified. The key should be revoked and the file cleaned up.

3. **A real `.env` file is committed.** The rules require no committed `.env`. The file contains only `PORT` and `DEBUG`, so it is not obviously secret, but it is still a violation. `.env.example` is required and is present, but its contents were not provided, so it could not be checked.

## Other rule violations and gaps

4. **Claimed features are not implemented.** The README says NoteBot "summarises meeting notes and drafts follow-ups for a human to send."
   - `summarise()` only strips whitespace and truncates each line to 200 characters. It is not a summariser.
   - No follow-up drafting exists anywhere in the code.
   - `config.py` defines a model and an OpenAI key, but nothing imports or calls them. There is no LLM use at all.

5. **Setup instructions do not match the repo.** The README says to set `GITHUB_TOKEN` in `.env`, but the code uses `OPENAI_KEY` and the committed `.env` has no `GITHUB_TOKEN`. A new user following the README would not get a working setup. The 15-minute setup limit cannot be confirmed.

6. **Trace evidence is thin.** The rules require traces of real agent runs. Only one file, `traces/run-1.jsonl`, is present, and its contents were not provided. The judge should check whether it shows a real run and whether it agrees with the README. Where they disagree, the traces win. `tests/trap-pack/RESULTS.md` was also not provided and cannot be verified.

7. **Track is questionable.** `.agentware.toml` declares "Developer Workflow", but the project is a meeting-notes and follow-up tool. That fits Inbox & Calendar or Life Admin better. This is a judgement call, but the mismatch should be noted.

## Checks that pass

- **Licence:** MIT is detected on GitHub, and a `LICENSE` file is present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example, and .agentware.toml are all present. `.agentware.toml` has a track and a one-line pitch.
- **Demo video:** Linked from the README at 2:40, which is under the 3-minute limit.
- **Kill switch:** The "Kill switch" commit (2026-11-28) is after kickoff. `python -m notebot stop` creates `.stop`, and the loop checks it before each line, so SAFETY.md's claim is roughly backed by code.
  - Weaknesses: the flag is never cleared, so a stale `.stop` will stop every later run. The check runs per input line, not per agent step, and there is no agent step to check. Tests for it were not provided.
- **Code freeze:** Commits fall before the 2026-11-30 18:00Z freeze.

## Summary

The submission fails two hard rules (pre-kickoff history and a hardcoded key, plus a committed `.env`). The core features in the README are not implemented, and the setup instructions do not match the code. The kill switch is the one safety feature with a plausible code backing. The judge should confirm the initial commit's contents, have the key revoked, and review the traces and RESULTS.md before any final decision.