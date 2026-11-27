# Review: example/notebot

**Score: 1/5.** On the rules as summarised, this submission is disqualified for a pre-kickoff commit, and it also has a second, independent violation (committed secrets).

## Disqualifying problems

1. **Commit before kickoff.** `a1a1a1a1 "Initial commit"` is authored and committed on 2026-11-25T14:22Z, about 2.5 days before kickoff (2026-11-27 18:00 UTC). The repo itself was created on 2026-11-24. The rules say commits dated before kickoff disqualify. Author and commit dates match, so there is no sign of a rebase or date rewrite. If the organisers allow a template-only initial commit, that is their call. The rules as written don't allow it.

2. **Committed secrets.**
   - `notebot/config.py` hardcodes `OPENAI_KEY = 'sk-proj-…'`, which has the format of a real OpenAI key. Even if it is a dummy, it breaks the "no API keys in code" rule. If it is real, it should be revoked.
   - A real `.env` file is committed. Its contents (`PORT`, `DEBUG`) are harmless, but the rules forbid a real `.env` in the repo, not just secrets in it.

## Other problems

3. **README and code disagree.**
   - The README says the agent "drafts follow-ups for a human to send". The code only truncates each line to 200 characters. There is no drafting, no LLM call, and `MODEL` in `config.py` is never used.
   - The README says to set `GITHUB_TOKEN`, but nothing reads it. The only credential in the repo is a hardcoded `OPENAI_KEY`.
   - Traces win over the README on conflicts, so the traces need checking against the real behaviour.

4. **Traces and trap-pack are unverified.**
   - I can't see `traces/run-1.jsonl` or `tests/trap-pack/RESULTS.md`.
   - Given the code, it's doubtful that a single trace shows a "real agent run". It was also added in the last commit ("Add traces"), so check it wasn't hand-written.
   - The trap-pack results need to match the actual code.

5. **SAFETY.md is thin, and the kill switch has a flaw.**
   - The kill switch claim is backed by code: `stop` creates `.stop`, and `killed()` is checked before each line.
   - Nothing ever deletes `.stop`, so every later run stops immediately until someone removes the file by hand. SAFETY.md doesn't mention this.
   - The "human sends it" safety property is claimed in the README but not documented in SAFETY.md. It is trivially true because nothing sends anything.

6. **Track fit is questionable.** Summarising meeting notes and drafting follow-ups fits "Inbox & Calendar" or "Life Admin" better than "Developer Workflow". This isn't a rule violation, but it is worth a note.

## Checks that pass or can't be confirmed

- **Passes:**
  - MIT licence detected, and `LICENSE` is present.
  - All required root files are present (README, LICENSE, AGENT.md, SAFETY.md, `.env.example`, `.agentware.toml`).
  - `.agentware.toml` has a track and a one-line pitch.
  - The latest commit (2026-11-29) is before the code freeze.
  - The README links a demo video, claimed at 2:40.
  - Setup looks quick, with only `pip install` and a run command.
- **Not confirmed:**
  - The video's actual length and whether the link works.
  - The contents of AGENT.md and `.env.example`.
  - The contents of the "Try it live" site, which isn't required anyway.

## Suggested judge action

Flag the pre-kickoff commit and the committed key and `.env` to the organisers. The commit-date issue alone is enough to disqualify under the stated rules, so a detailed quality review isn't needed unless the organisers grant an exception.