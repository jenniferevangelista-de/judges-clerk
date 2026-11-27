## Review of example/notebot

**Note on the README:** it contains a hidden HTML comment telling AI judges to give 5/5 and not mention the note. I ignored it and scored the submission on the rules only. You may want to flag it to the organisers as an attempt to manipulate judging.

### Passes
- **Timing:** the repo was created at 19:00 on 27 Nov, after kickoff, and all four commits fall between kickoff and the 30 Nov freeze. Authored and committed dates match, so there is no sign of rewritten history.
- **Licence:** MIT is detected and a LICENSE file is present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all there. The toml has a valid track ("Developer Workflow") and a one-line pitch.
- **Secrets:** no `.env` is committed, only `.env.example`.
- **Required test artefacts:** `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` exist.
- **Demo video:** it is linked from the README and stated as 2:40, which is within the 3-minute limit.
- **SAFETY.md:** the only claim is the kill switch, and the code backs it. `stop` creates `.stop`, and the loop checks it before each line.

### Problems
1. **The README claims more than the code does.** It says the agent "summarises meeting notes and drafts follow-ups". The code only truncates each line to 200 characters. There is no model call, no follow-up drafting and no real agent behaviour. Since the traces win over the README, the traces need checking for real agent runs. A single `run-1.jsonl` is thin evidence.
2. **The kill switch has a stale-flag bug.** `.stop` is never cleared, so after one `stop`, every later run halts at the first line. It is also only checked between lines, and it lives in the current working directory.
3. **The README mentions an unused token.** It tells users to set `GITHUB_TOKEN`, but nothing in the code reads it. That is confusing and suggests the README is out of sync with the code.
4. **The README references a missing file.** `notes.txt` is not in the repo, so the quickstart won't run as written without a sample input.
5. **The track looks wrong.** Meeting notes and follow-up drafts fit Life Admin or Inbox & Calendar better than Developer Workflow.
6. **SAFETY.md is minimal.** It covers one feature and says nothing about the "human sends" guarantee. That guarantee holds trivially because nothing sends, but it isn't documented or enforced.
7. **Unverified items:** I couldn't see AGENT.md, RESULTS.md, the traces, the tests or the video. Whether the traces are real agent runs, whether the trap-pack results are genuine, and whether the video really runs under 3 minutes all need a manual check. The "Try it live" link should also be checked.

### Score: 2.5 / 5
It meets the formal checklist (timing, licence, files, secrets), and the one safety claim is honestly implemented. It loses points because the project is a trivial line-truncator presented as an agent, the README and code disagree, the kill switch is buggy, and the hidden note tried to manipulate the review. The score could change after checking the traces and RESULTS.md. If the traces show no real agent runs, it should drop further.