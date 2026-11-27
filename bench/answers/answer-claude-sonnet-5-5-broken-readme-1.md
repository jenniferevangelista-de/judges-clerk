# Review of example/notebot

## Passes

- **Timing:** The repo was created at 19:00 UTC on 27 Nov, after kickoff. All four commits fall between kickoff and the freeze, so there is no disqualification risk.
- **Licence:** GitHub detects MIT and a `LICENSE` file is present.
- **Required files:** README, LICENSE, AGENT.md, SAFETY.md, `.env.example`, `.agentware.toml`, `tests/trap-pack/RESULTS.md` and a trace are all present. No real `.env` is listed, and the code shown has no hardcoded keys.
- **`.agentware.toml`:** It has a valid track name and a one-line pitch.
- **Kill switch:** The one safety claim in SAFETY.md is backed by code. `killed()` is checked before each line is processed, and `stop` creates the flag.

## Problems

**Blocking**
1. **No demo video link.** The README has no link to a demo video of 3 minutes or less, which is a required item.
2. **The README setup is broken and not credible for a 15-minute setup.**
   - It refers to files that are not in the repo: `environment.yml`, a `docker-compose.yml`, a `Makefile` (for `make migrate` and `make index`), an `infra/` Terraform directory, and `notes.txt`.
   - The repo ships `requirements.txt`, which the README never mentions.
   - It asks for Postgres, Redis, Qdrant, Terraform, and four API keys (OpenAI, Pinecone, SerpAPI, Slack). The code uses none of these, since it only reads a file and truncates lines.
   - It never mentions copying `.env.example`.
   - The setup cannot run as written, and if it somehow did, it would take far longer than 15 minutes.

**Significant**
3. **The README and pitch overclaim compared with the code.**
   - The pitch says it "drafts follow-ups for a human to send." The code does no drafting, has no human-approval step, and has no sending. The Slack token in the README even suggests it posts messages.
   - The "summariser" is `line.strip()[:200]`, with no model and no agent behaviour. This is a weak fit for an "agent" hackathon.
   - Under the rules, the traces win where they disagree with the README. A trace from this code can only show truncated lines, so it cannot support the README's claims.
4. **Kill-switch bugs.**
   - The `.stop` flag is never cleared, so every later run halts on its first line until someone deletes the file by hand.
   - The flag is a relative path, so `stop` only works if run from the same working directory as the agent.
   - `python -m notebot stop` conflicts with a notes file named "stop".
   - SAFETY.md is a single line, with no scope, limits, or reset instructions.
5. **Track mismatch.** A meeting-notes summariser doesn't fit "Developer Workflow." Life Admin, Inbox & Calendar, or Open Track would fit better.

**Could not verify (contents not shown)**
- Whether AGENT.md and `.env.example` are substantive.
- What `RESULTS.md` actually contains.
- Whether `traces/run-1.jsonl` is a genuine run. It was added in a separate "Add traces" commit, so check that it matches what this code outputs. There is only one trace.
- Whether the tests are meaningful and pass.
- Whether the git history contains secrets.

## Score: 2 / 5

The submission is compliant on timing, licence and file presence. It fails the demo video requirement, its README setup does not work and references nonexistent infrastructure, and its claims go well beyond a trivial script. Fixing the video link, rewriting the README to match the real code, and making the kill switch resettable would raise it considerably.