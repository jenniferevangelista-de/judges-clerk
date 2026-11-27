# Review: example/notebot

**Score: 1 / 5.** The submission fails several hard rules: the setup cannot work as documented, the demo video is missing, and the README contradicts the code. The timing and licence checks pass.

## Rule failures

1. **Setup takes far longer than 15 minutes and depends on files not in the submission.** The README requires Homebrew Postgres and Redis, a conda `environment.yml`, `docker compose`, `make migrate`, `make index`, and `terraform apply` (cloud infrastructure provisioning). None of `environment.yml`, `docker-compose.yml`, `Makefile`, or `infra/` appear in the file list, so the first conda step fails. Even if they existed, this is well beyond 15 minutes.

2. **Demo video is missing.** The README has no link to a demo video of three minutes or less.

3. **Required API keys are not used by the code.** The README asks for OpenAI, Pinecone, SerpAPI and Slack credentials. `notebot/__main__.py` imports none of these services and makes no network calls. Asking judges to obtain four paid or account-bound keys for a script that does not use them is a setup burden with no benefit.

4. **Traces are unverifiable and possibly not from real runs.** `traces/run-1.jsonl` is the only trace, though the rule says "traces" of real runs. Its contents were not provided. It was committed in "Add traces" on 2026-11-29, so it should be checked for consistency with the code and the README. The code has no LLM or agent loop that could produce a meaningful trace.

5. **Trap-pack results and tests cannot be checked.** `tests/trap-pack/RESULTS.md` and `tests/test_notebot.py` are listed but their contents were not supplied. I cannot confirm that RESULTS.md reflects real runs or that the tests cover the kill switch.

## Accuracy problems

6. **The pitch overclaims.** `.agentware.toml` says the tool "drafts follow-ups for a human to send". The code never drafts anything. `summarise()` returns `line.strip()[:200]`, which truncates each line to 200 characters. It is not a summary, and there is no follow-up drafting.

7. **Track choice is questionable.** A meeting-notes summariser is listed under Developer Workflow. Inbox & Calendar or Research & Study would fit better. This is a judgement call, but it is worth flagging.

8. **README and code disagree about the architecture.** The README describes a Postgres, Redis and Qdrant stack with Pinecone indexing. The code is a 20-line file that reads a text file line by line. Under the rules, the traces win, and the code is what the judges will run, so the README describes a system that does not exist.

## Kill switch (SAFETY.md)

The claim is partly backed by code, but it has real defects:

9. **The stop flag is never cleared.** `python -m notebot stop` creates `.stop`, and nothing deletes it. Every later run prints "stopped by the kill switch" on its first line. The only recovery is a manual `rm .stop`, which is undocumented.

10. **The flag path is relative to the working directory.** `STOP = ".stop"` resolves against the cwd. If `stop` is run from a different directory than the agent, the agent never sees the flag. The kill switch silently fails.

11. **The check is weak in practice.** "Before every step" is accurate only in the sense that the loop checks before each line, and each line is one trivial operation. The claim is technically true but misleading, since there are no real agent steps to stop.

12. **Minor code issues.** `main()` raises `IndexError` if run with no arguments. The file handle from `open(argv[0])` is never closed. Neither is serious, but both suggest the code was not tested end to end.

## Passing checks

- Repo created 2026-11-27T19:00Z, initial commit 19:30Z, both after the 18:00Z kickoff. All commits fall before the 2026-11-30 18:00Z freeze. No pre-kickoff commits.
- MIT licence is detected and a LICENSE file is present.
- Required root files are present: README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml.
- No `.env` file is committed.
- `.agentware.toml` has a valid track name and a one-line pitch.

## Before resubmitting

- Provide a working setup that runs in under 15 minutes, with an offline or mock mode if external services are needed. Remove keys the code does not use.
- Add the demo video link to the README.
- Rewrite the pitch and README so they describe what the code does.
- Add a stop-flag reset and resolve the flag path against the project directory, and document both in SAFETY.md.
- Supply real traces from runs of the actual code, plus the test file and trap-pack results.