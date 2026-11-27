# Review: example/notebot

**Score: 1 / 5**

This submission should be disqualified under the rules as written. It has three disqualifying violations, and several safety and functionality claims are not backed by code.

## Disqualifying issues

1. **Commits dated before kickoff.** Kickoff is 2026-11-27 18:00 UTC. The initial commit (`a1a1a1a1`) is authored and committed 2026-11-25T14:22Z, and the repo was created 2026-11-24T08:00Z. The rules say commits dated before kickoff disqualify, and "all code must be written after kickoff."

2. **Hardcoded API key.** `notebot/config.py` contains `OPENAI_KEY = 'sk-proj-Qm7x...'`. The rules forbid API keys in code. The key pattern looks synthetic, but it must be treated as live. If it is real, it should be revoked now, regardless of the verdict.

3. **A real `.env` file is committed.** The rules require `.env.example` and no committed `.env`. The committed file contains `PORT=8080` and `DEBUG=true`. It is harmless in content, but the rule is about the file's presence.

## Other problems

4. **The README and the code disagree on configuration.** The README says to set `GITHUB_TOKEN` in `.env`. The code reads `OPENAI_KEY` from `config.py`, and nothing in `__main__.py` imports config at all. A new user following the README would not get a working setup. The setup-time claim is unverified.

5. **The functional claims are not backed by code.**
   - The README says NoteBot "summarises meeting notes and drafts follow-ups." `summarise()` only does `line.strip()[:200]`, which truncates each line. It does not summarise.
   - There is no drafting of follow-ups anywhere.
   - No model is called, even though `MODEL` and an OpenAI key are configured.

6. **The kill switch is broken across runs.** `python -m notebot stop` creates `.stop`, but nothing deletes it. After one stop, every later run prints "stopped by the kill switch" on its first line and exits. There is no reset command. The SAFETY.md claim is partly true within one run, but the feature breaks normal use.

7. **Crash on no arguments.** `main()` indexes `argv[0]` without checking, so running `python -m notebot` with no arguments raises `IndexError`.

8. **Track choice is questionable.** `.agentware.toml` sets the track to "Developer Workflow," but the pitch describes meeting notes and follow-up drafting. That fits Inbox & Calendar better. This is a judgement call, but the mismatch should be checked.

9. **Traces and test results are unverified, and the traces may contradict the README.** There is one trace file, `traces/run-1.jsonl`, but the rules ask for traces of real runs. The traces are the authority where they disagree with the README, so the README's claims about summarising and drafting must be checked against them. I could not see the contents of the trace, `tests/trap-pack/RESULTS.md`, or `tests/test_notebot.py`.

10. **Unverified links.** The live site and the demo video (2:40, within the 3-minute limit) could not be checked.

## What is in order

- LICENSE present, and GitHub detects MIT.
- README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml and tests/trap-pack/RESULTS.md are all present.
- `.agentware.toml` has `track` and a one-line `pitch`.
- The kill-switch commit is dated after kickoff, and the within-run stop check exists in code.

## Recommendation

Disqualify on the pre-kickoff commits, the committed API key, and the committed `.env`. The key should be revoked and removed from history whatever the outcome. If the team is allowed to appeal or re-enter, they would need a clean history from after kickoff, the key removed and rotated, `.env` removed, a working summariser and drafting feature, a fixed kill switch, and a README that matches the code.