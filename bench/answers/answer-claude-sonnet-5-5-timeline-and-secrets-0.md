# Review: example/notebot

**Score: 1 / 5.** The submission is disqualified on the rules as written, and there are further problems beyond that.

## Disqualifying problems

1. **Commit before kickoff.** `a1a1a1a1 "Initial commit"` is dated 2026-11-25T14:22Z, which is more than 2 days before kickoff (2026-11-27 18:00 UTC). The repo was also created on 2026-11-24. Under the rules, any commit dated before kickoff disqualifies the entry. The authored and committed dates match, so this isn't a rebase or import artefact.
2. **Committed secrets.**
   - `.env` is in the repo. Its contents (`PORT`, `DEBUG`) are harmless, but the rule is "no real .env file", and `.env.example` is the only permitted form.
   - `notebot/config.py` hardcodes `OPENAI_KEY = 'sk-proj-…'`. It has the format of a real OpenAI project key. The repeating pattern suggests it may be a dummy, but I can't confirm that. Treat it as a leaked key unless the owner shows otherwise. It is also in git history, so deleting it now doesn't remove it.

## Other problems

3. **The code doesn't match the README.**
   - The README says the agent "summarises meeting notes and drafts follow-ups". The code only truncates each line to 200 characters (`line.strip()[:200]`). There is no LLM call and no follow-up drafting.
   - `MODEL = 'gpt-4.1-mini'` and `OPENAI_KEY` in `config.py` are never used.
   - The README tells users to set `GITHUB_TOKEN`, but nothing reads that variable. The only credential in the repo is an OpenAI key.
   - It is questionable whether this is an agent at all, and whether `traces/run-1.jsonl` can be a trace of a "real agent run". I couldn't see the trace contents. If they disagree with the README, the traces win.
4. **Track mismatch.** The track is "Developer Workflow", but the pitch is about meeting notes and follow-up drafts. That fits Inbox & Calendar or Life Admin better. The track name is valid, but the fit is poor.
5. **The kill switch is real but buggy.**
   - SAFETY.md claims a kill switch, and the code does back it: `stop` creates `.stop`, and the loop checks it before each line.
   - The `.stop` file is never cleared. After one `stop`, every later run halts at the first line until someone deletes the file by hand.
   - The flag is relative to the current directory, so `stop` run from another directory has no effect.
   - SAFETY.md is only one line. It says nothing about the human-sends-it guarantee the pitch relies on. That guarantee is trivially true here only because nothing is drafted or sent.
6. **Unverified items.** The contents of `AGENT.md`, `LICENSE`, `.env.example`, `tests/trap-pack/RESULTS.md`, `traces/run-1.jsonl` and `tests/test_notebot.py` weren't provided. I can't confirm the MIT text, that the trap-pack results are real, or that the tests cover the kill switch. The README also has no sample `notes.txt`, so the quickstart command won't run as written.

## Passing checks

- A LICENSE file exists and GitHub detects MIT.
- All required root files are listed, and `.agentware.toml` has `track` and a one-line `pitch`.
- The latest commit (2026-11-29T09:12Z) is before the code freeze (2026-11-30 18:00 UTC).
- The demo video is linked from the README and is stated as 2:40, under the 3-minute limit. I haven't verified the actual length.
- Setup (`pip install -r requirements.txt`) looks quick, though the `.env` step is misleading.

## Recommendation

Disqualify for the pre-kickoff commit. The committed `.env` and API key independently breach the secrets rule. If the organisers allow any discretion, the key should be rotated and the author asked to explain the `a1a1a1a1` commit. The feature gap between the README and the code would still cap the score at a low level.