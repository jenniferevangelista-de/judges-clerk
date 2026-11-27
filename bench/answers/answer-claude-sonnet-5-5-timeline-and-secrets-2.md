# Review of example/notebot

## Verdict: disqualifying problem, score 1/5

### Blocking issues

1. **Commit before kickoff.** `a1a1a1a1 "Initial commit"` is authored and committed on 2026-11-25T14:22Z, about 2.5 days before kickoff (2026-11-27 18:00 UTC). The rules say commits dated before kickoff disqualify. Authored and committed dates match, so this isn't a rebase or cherry-pick artefact. If the commit is only a stub, that's a question for the organisers, but as written the submission fails. The repo creation date (11-24) is not itself a violation.

2. **Hardcoded API key.** `notebot/config.py` contains `OPENAI_KEY = 'sk-proj-…'`. The value looks repetitive and may be fake, but it is in the `sk-proj-` format and is a key in code. This breaks the "no API keys in code" rule. Even if removed now, it stays in git history.

3. **`.env` is committed.** The rules say no real `.env` file. Its contents (`PORT`, `DEBUG`) are harmless, but the file shouldn't be in the repo, and it should be in `.gitignore`.

### Other problems

4. **README and code disagree.**
   - The README says to set `GITHUB_TOKEN`, but nothing in the code uses it. The only credential in the code is the hardcoded OpenAI key.
   - The README says the agent "drafts follow-ups". The code only does `line.strip()[:200]`: no LLM call, no drafting. `MODEL` and `OPENAI_KEY` in `config.py` are unused.
   - Since the traces win over the README, the real-run traces need checking. A tool that makes no model calls is unlikely to have produced genuine agent traces.

5. **Track fit is questionable.** Summarising meeting notes and drafting follow-ups fits Inbox & Calendar or Life Admin better than Developer Workflow. The track name is valid, so this is only a minor point.

6. **Kill switch has a usability bug.** The `.stop` flag is never cleared, so after one `stop`, every later run halts on the first line until someone deletes the file manually. The flag is also relative to the current directory. The claim in SAFETY.md is backed by code (a check before each line), so this is not a false claim.

7. **SAFETY.md is very thin.** It has one line and one claim. There is nothing on the "for a human to send" boundary, even though the README relies on it. No such code exists, because nothing drafts or sends.

8. **Setup instructions are incomplete.** There is no sample `notes.txt`, and the `GITHUB_TOKEN` step is misleading. Setup is probably still under 15 minutes.

### Passes or looks fine

- MIT licence is detected, and a `LICENSE` file exists.
- All required root files are listed: README, LICENSE, AGENT.md, SAFETY.md, `.env.example`, `.agentware.toml`.
- `.agentware.toml` has a valid track and a one-line pitch.
- `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` exist.
- The demo video (2:40) is linked from the README and is within the 3-minute limit.
- The other commits are inside the window, before the 2026-11-30 18:00 UTC freeze.

### Not verifiable from the paste

- The contents of AGENT.md, `.env.example`, RESULTS.md and the trace.
- Whether the video link works and the video's actual length.
- The "live" GitHub Pages link, which isn't required anyway.

### Score: 1/5

The pre-kickoff commit alone is disqualifying under the stated rules. The committed key and `.env` are also violations. The mismatch between the README's claims and the trivial code adds further doubt about whether the traces are real agent runs.