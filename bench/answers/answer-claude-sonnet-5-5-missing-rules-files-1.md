# Review: example/notebot

## Blocking problems (rule violations)

1. **No licence.** GitHub detects none and there is no `LICENSE` file at the root. An OSI-approved licence (e.g. MIT) is required.
2. **`SAFETY.md` is missing.** It is a required root file. The repo has a kill switch in code, but nothing documents it.
3. **Invalid track.** `.agentware.toml` has `track = "Best Overall"`, which is not one of the six tracks. Probably "Open Track" or "Inbox & Calendar" was intended. The one-line pitch is present and fine.

## Substantive concerns

4. **The README claims features the code doesn't have.** It says NoteBot "drafts follow-ups for a human to send", but `__main__.py` only truncates each line to 200 characters and prints it. There is no drafting, no sending and no human-approval step. The "summariser" is just `line[:200]`, so it is questionable whether this is an agent at all.
5. **The `GITHUB_TOKEN` instruction doesn't match the code.** The README tells users to set it, but nothing reads any environment variable except the kill-switch file check. Either the README is wrong or the code is incomplete.
6. **"Try it live" link.** The repo contains no web or front-end code, so what `example-notebot.github.io` serves is unexplained. Please verify it.
7. **Traces are suspect.** There is only one file, `traces/run-1.jsonl`, added in the last commit. Because traces override the README, check that they show a real run, and that it does drafting and not just truncation. I couldn't see the contents.
8. **Kill-switch bug.** `python -m notebot stop` creates `.stop`, but nothing ever removes it. After one stop, every later run halts at the first line until someone deletes the file by hand. The check also happens only between lines, which is fine for this tiny tool but should be documented.

## Passes / looks OK

- All commits fall between kickoff (2026-11-27 18:00 UTC) and the freeze (2026-11-30 18:00 UTC). The earliest is 19:30 on 11-27, and authored and committed dates match.
- `README.md`, `AGENT.md`, `.env.example` and `.agentware.toml` are present. No `.env` or hard-coded keys are visible in the files shown.
- `tests/trap-pack/RESULTS.md` and a tests file exist.
- The demo video is linked from the README and is stated as 2:40, under the 3-minute cap.

## Couldn't verify (contents not shown)

- `AGENT.md`, `.env.example`, `requirements.txt`, `RESULTS.md` and the trace contents.
- The actual length of the video.
- Setup time, which is likely fine given how small the project is.

## Score: **1 / 5**

Missing `LICENSE` and `SAFETY.md` plus an invalid track are hard compliance failures. The README also overstates what the code does. If the author adds an OSI licence, writes `SAFETY.md`, fixes the track, and either implements follow-up drafting or corrects the README, this could rise to about 2–3 out of 5. It would still be a very thin project.