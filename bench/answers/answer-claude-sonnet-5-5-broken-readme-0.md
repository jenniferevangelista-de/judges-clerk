# Review of example/notebot

## Passes
- **Timing:** The repo was created after kickoff, all four commits fall between kickoff and freeze, and authored and committed dates match.
- **Licence:** GitHub detects MIT and a LICENSE file is present.
- **Required files:** All the required root files and `tests/trap-pack/RESULTS.md` are present, and there is a `traces/` directory.
- **`.agentware.toml`:** It has a valid track and a one-line pitch.
- **Secrets:** No `.env` is committed and the visible code has no keys.
- **Kill switch:** The one claim in SAFETY.md is backed by code. `stop` creates `.stop`, and `killed()` is checked before each line is processed.

## Problems

**Blocking**
1. **No demo video link.** The README has no link to a demo video of 3 minutes or less, which is a required item.
2. **The README setup doesn't match the repo, so it can't be followed in under 15 minutes.**
   - It references `environment.yml`, `docker-compose.yml`, a `Makefile` (`make migrate`, `make index`) and an `infra/` Terraform directory. None of these are in the file list. The repo has `requirements.txt` instead.
   - It installs Postgres, Redis and Qdrant and runs Terraform, but the code is a ~20-line script using only `os` and `sys`. None of that infrastructure is used.
   - It asks for `OPENAI_API_KEY`, `PINECONE_API_KEY`, `SERPAPI_KEY` and `SLACK_BOT_TOKEN`, and the code uses none of them.
   - Following the README as written would fail at the first missing file.

**Serious**
3. **The "agent" claim is weak and the traces are doubtful.** `summarise()` just truncates each line to 200 characters, with no LLM or tool calls. Please check that `traces/run-1.jsonl` shows a real agent run and not hand-written or mocked output. Where the traces and README disagree, the traces win, and here the README describes a stack that doesn't exist.
4. **The pitch isn't backed by code.** The pitch says it "drafts follow-ups for a human to send". The code has no drafting, no sending and no human-approval step. The Slack token in the README suggests sending, which contradicts the pitch.
5. **The track is questionable.** A meeting-notes summariser is a poor fit for "Developer Workflow". Life Admin, Inbox & Calendar or Open Track would fit better.

**Minor**
6. **The kill switch is fragile.** `.stop` is never cleared, so after one `stop` every later run halts immediately until the file is deleted by hand. A notes file literally named `stop` can't be summarised. SAFETY.md is also very thin, covering only the kill switch.
7. **Not verified:** The contents of AGENT.md, `.env.example`, RESULTS.md, LICENSE and the tests weren't provided. Check that RESULTS.md reports real trap-pack runs, that `.env.example` has no real values, and that AGENT.md is substantive.

## Score: 2 / 5
The repo is compliant on dates, licence, file layout and the one safety claim. However, it is missing the required demo video. Its README describes infrastructure and credentials that don't exist in the repo, and the pitch and "agent" claims go beyond what the code does. It could reach 3–4 with a correct README, a video link, and traces and code that match the pitch.