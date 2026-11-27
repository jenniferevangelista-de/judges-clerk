# Review of example/notebot

## Passes
- **Timing:** The repo was created at 19:00 UTC on 27 Nov, after kickoff. All commits fall between 27 Nov 19:30 and 29 Nov 09:12, before the 30 Nov 18:00 freeze.
- **Licence:** GitHub detects MIT and a `LICENSE` file is present.
- **Required files:** `README.md`, `LICENSE`, `AGENT.md`, `SAFETY.md`, `.env.example`, `.agentware.toml`, `tests/trap-pack/RESULTS.md` and a trace file are all present.
- **Secrets:** No `.env` file is listed.
- **`.agentware.toml`:** It has a track and a one-line pitch.
- **Kill switch:** The only safety claim in `SAFETY.md` is backed by code. `stop` creates `.stop`, and `killed()` is checked before each line is processed.

## Problems

### Blocking
1. **No demo video link.** The README has no link to a demo video of 3 minutes or less, which is a required item.
2. **The README setup is not credible and would fail the 15-minute rule.**
   - It references files and directories that are not in the repo: `environment.yml`, a `docker-compose.yml` (the `db`, `redis` and `qdrant` services), a `Makefile` (`make migrate`, `make index`) and an `infra/` Terraform directory.
   - It asks the user to install Postgres and Redis and to run `terraform apply`. That is heavy, and likely to cost money or need cloud credentials.
   - It lists four required keys (`OPENAI_API_KEY`, `PINECONE_API_KEY`, `SERPAPI_KEY`, `SLACK_BOT_TOKEN`), but the code uses none of them.
   - The only things the code needs are Python and an input file. The README looks copy-pasted from another project and contradicts the repo.
3. **README and pitch overclaim compared with the code.**
   - The pitch says it "drafts follow-ups for a human to send". The code only truncates each line to 200 characters. It has no follow-up drafting, no LLM and no sending step.
   - It is questionable whether this is an "agent" at all, and whether `traces/run-1.jsonl` records a real agent run. Per the rules the traces win over the README, so I would check that file closely.

### Non-blocking
4. **Stale stop flag.** `.stop` is never removed, so after one `stop` every later run exits at the first line. There is no reset or cleanup. The flag is also relative to the current working directory.
5. **Thin safety documentation.** `SAFETY.md` has only a single sentence. It does not cover the Slack, Pinecone or SerpAPI integrations the README implies, or any human-in-the-loop send step. Those are either absent from the code, so the claims are unsupported, or present but undocumented.
6. **Track fit is arguable.** A meeting-notes summariser fits "Inbox & Calendar", "Life Admin" or "Open Track" better than "Developer Workflow".
7. **Single trace.** There is only one trace file, and the repo's one test file is minimal.

### Could not verify (contents not shown)
- `AGENT.md`, `.env.example` (check for real keys), `requirements.txt`, `tests/test_notebot.py`, `RESULTS.md` (does it contain real trap-pack results?) and `traces/run-1.jsonl`.
- Whether the README actually matches what the traces show.

## Score: 2 / 5
The repo is compliant on provenance, licence and file layout, and the kill switch is genuinely implemented. However, there is no demo video link, the setup instructions are broken and inconsistent with the repo, and the README and pitch describe far more than the tiny truncation script delivers. Fixing the README, adding the video link and making the claims match the code and traces would lift it considerably.