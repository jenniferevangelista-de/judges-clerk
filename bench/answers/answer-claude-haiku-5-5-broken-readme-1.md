# Review: example/notebot

**Score: 1.5 / 5**

The submission clears the basic timing and licence checks, but it fails the setup rule and is missing a required deliverable. The README also describes a different project from the code.

## Passes

- **Commit timing:** Repo created 2026-11-27 19:00Z and all four commits fall between 2026-11-27 19:30Z and 2026-11-29 09:12Z. That is after kickoff and before the freeze.
- **Licence:** MIT is detected and a LICENSE file is present.
- **Secrets:** No `.env` file is committed, and `.env.example` exists.
- **Root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present.
- **Track:** `track = "Developer Workflow"` is a valid track name.
- **Kill switch:** The commit exists and the code implements a file-based stop check.

## Problems

**Blocking**

1. **Setup takes far longer than 15 minutes and cannot succeed as written.**
   - `environment.yml` is referenced but not in the repo.
   - `docker compose` is referenced, but no compose file is listed.
   - `make migrate` and `make index` are referenced, but no Makefile is listed.
   - `terraform -chdir=infra apply` is referenced, but no `infra/` directory exists. It also provisions cloud resources, which is unlikely to fit in 15 minutes.
   - Postgres, Redis and Qdrant are installed or started, but nothing in the code uses them.
   - Four API keys are required (OpenAI, Pinecone, SerpAPI, Slack). The code uses none of them.
   - The README's `requirements.txt` install step is absent; setup uses a conda file that is not there.

2. **No demo video.** Nothing in the files or the README links a video of 3 minutes or less.

3. **The README contradicts the code.** The traces are meant to be the source of truth, so the mismatch is serious. The `.agentware.toml` pitch promises drafted follow-ups. The code has no drafting step.

**Serious**

4. **The "agent" is not an agent.** `summarise()` returns `line.strip()[:200]`, which is a 200-character truncation. There are no model calls, no tools and no planning. The pitch says it "summarises meeting notes and drafts follow-ups", which the code does not do.

5. **The kill switch works but has problems.**
   - The stop flag `.stop` is never deleted. After one `python -m notebot stop`, every later run stops on its first line until someone removes the file by hand. Neither SAFETY.md nor the code says so.
   - The flag is a relative path, so it only works when the agent and the `stop` command run from the same working directory.
   - SAFETY.md says the agent checks the flag "before every step". The code checks once per input line, and the "steps" are trivial.
   - Nothing in the code ensures `.stop` is gitignored.

6. **Track fit is doubtful.** A meeting-notes summariser is closer to Inbox & Calendar or Open Track than to Developer Workflow. The team may still choose this track, but the judge should note the mismatch.

**Minor**

7. `main([])` raises `IndexError` when no argument is given, because `argv[0]` is read without a check.
8. The input file handle is never closed.

## Could not verify

These files are listed but their contents were not shown, so I have not judged them:
- `AGENT.md`
- `SAFETY.md` beyond the one kill-switch paragraph
- `.env.example`
- `tests/trap-pack/RESULTS.md`
- `tests/test_notebot.py`
- `traces/run-1.jsonl`

The trace file matters most. It has to show real agent runs, and it is the source of truth where the README disagrees. A single trace is also thin evidence. If it shows only the truncation logic, that confirms problem 4. I'd ask the team for the setup log and the demo video before final scoring.

## Recommendation

Fails setup and the required demo video, and the pitch overclaims. I would not award a prize on the current submission. The team could be given a chance to fix setup, add the video and align the README and pitch with what the code does, but that is a decision for the judging lead.