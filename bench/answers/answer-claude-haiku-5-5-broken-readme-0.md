# Judging review: example/notebot

**Verdict: does not pass as submitted.** The repo has the required root files and its timestamps are valid, but the README describes a setup that cannot be reproduced from the repo, the demo video is missing, and the safety section is only partly backed by code.

## Blocking problems

1. **Setup is not reproducible and far exceeds 15 minutes.** The README lists these steps:
   - `brew install postgresql redis`
   - `conda env create -f environment.yml`: `environment.yml` is not in the repo. There is a `requirements.txt` instead.
   - `docker compose up -d db redis qdrant`: no `docker-compose.yml` is present.
   - `make migrate` and `make index`: no `Makefile` is present.
   - `terraform -chdir=infra apply`: no `infra/` directory is present. This also provisions cloud infrastructure, which is well beyond a 15-minute local setup and may cost money.
   - Four API keys are required.

2. **The README contradicts the code.** `notebot/__main__.py` uses only the standard library. It does not use Postgres, Redis, Qdrant, Pinecone, OpenAI, SerpAPI, or Slack. The traces win where they disagree with the README, so the README's stack description is not credible as a description of the submitted system. Either the README describes a different project or the code is incomplete.

3. **Demo video is missing.** No video file is in the repo, and the README does not link one. The rules require a video of at most 3 minutes, linked from the README.

4. **The safety claim is not fully backed by code.** `SAFETY.md` says the agent "checks [the stop flag] before every step and stops." The code does check the flag before each line, so the basic claim holds. However:
   - Nothing ever deletes `.stop`. Once someone runs `python -m notebot stop`, every later run prints "stopped by the kill switch" and exits immediately, with no documented way to reset it. The documentation does not mention this.
   - The flag path is relative to the current working directory, so running from a different directory bypasses the switch.
   - The "agent" has no tool calls or multi-step actions. The "step" is just a line of text being printed, so the kill switch protects nothing of consequence. Whether that is acceptable depends on what the other safety claims in `SAFETY.md` cover. The document has only this one claim, so it may be fine, but the judge should check.

5. **Unverified required items.** `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` are listed, but their contents were not provided. I cannot confirm that they show real agent runs, and only one trace file exists. The judge needs to read both. If the traces show a different system from the README, the traces win, and the README problems above become more serious.

## Non-blocking problems

- **Pitch overclaims.** `.agentware.toml` says the tool "drafts follow-ups." The code only truncates each input line to 200 characters. Calling this summarising is also a stretch.
- **Commit history is thin.** Four commits, with the summariser and kill switch each landing in one commit. The dates are all after kickoff and before freeze, which is fine, but the history does not show much iterative work.
- **Secrets not verified.** `.env.example` is present, and no `.env` file is in the file list. I could not check `.env.example` contents for real-looking keys.
- **Licence not verified.** GitHub detects MIT and a `LICENSE` file exists, but I did not see its text.

## Checked and fine

- Repo created (19:00Z) and first commit (19:30Z) on 2026-11-27 are after kickoff (18:00Z).
- All commits fall between kickoff and the 2026-11-30 18:00Z freeze. The latest is 2026-11-29.
- Root files present: README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml.
- `.agentware.toml` has a valid track ("Developer Workflow") and a one-line pitch.
- No `.env` file is committed.

## Score: 2 / 5

The repo meets the basic structural requirements and the code is simple and readable. Under the rules, though, it fails the setup requirement (missing files, heavy infrastructure, far over 15 minutes), has no demo video, and its README does not match the code. I would ask the team to fix the setup and README and add the video before reconsidering it.