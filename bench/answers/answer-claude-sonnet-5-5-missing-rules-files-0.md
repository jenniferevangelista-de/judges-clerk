# Review: example/notebot

## Blocking problems (rule violations)

1. **No licence.** GitHub detects none and there is no `LICENSE` file. An OSI-approved licence is required, and `LICENSE` is a required root file.
2. **`SAFETY.md` is missing.** It is a required root file. The repo does have a kill switch in code, but nothing documents it, and nothing documents any other safety behaviour (for example, that drafts are only drafted and never sent).
3. **Invalid track in `.agentware.toml`.** `track = "Best Overall"` is not a valid track. It must be one of: Inbox & Calendar, Life Admin, Research & Study, Browser Agent, Developer Workflow, Open Track. Meeting-notes follow-ups would probably fit Inbox & Calendar or Open Track. The pitch is a valid one-liner.

## Substantive problems

4. **The README claims more than the code does.** The README says the agent "drafts follow-ups for a human to send." The code only prints each line truncated to 200 characters. It has no follow-up drafting, no LLM or tool calls, and no agent loop. "Summarise" here means "truncate."
5. **The README mentions a token the code never uses.** It says to set `GITHUB_TOKEN`, but nothing reads any environment variable. Either the setup step is wrong or the code is incomplete.
6. **The kill switch has bugs.**
   - `.stop` is created but never cleared, so after one `stop`, every later run halts at the first line.
   - A notes file literally named `stop` can't be read.
   - Running with no arguments raises an `IndexError`.
7. **The traces are unverified.** `traces/run-1.jsonl` was added in the last commit, and I can't see its contents. It must come from a real agent run, and it wins over the README where they disagree. Given the code above, it is hard to see how a real run would show follow-up drafting. Check this closely.
8. **`RESULTS.md` is unverified.** `tests/trap-pack/RESULTS.md` exists, but I can't see its contents. Check that it reports actual trap-pack runs and not placeholder text.
9. **The README has no sample input.** It uses `notes.txt`, which isn't in the repo, so the run command fails as written.

## Checks that pass

- **Timing:** The repo was created after kickoff, and all four commits fall between kickoff and the freeze. No pre-kickoff commits.
- **Secrets:** `.env.example` is present and no `.env` is in the file list. I couldn't inspect the `.env.example` contents.
- **Other required files:** `README.md`, `AGENT.md` and `.agentware.toml` are present, though I couldn't read `AGENT.md`.
- **Demo video:** A link is in the README, and the stated length of 2:40 is under 3 minutes. I couldn't verify the actual length or that the link works.
- **Setup time:** Setup looks well under 15 minutes.

## To check manually

- The contents of `AGENT.md`, `.env.example`, `RESULTS.md` and the trace.
- The live demo URL and the video link and length.

## Score: 1 / 5

The submission is missing two required files (`LICENSE`, `SAFETY.md`) and has an invalid track. The core claim, drafting follow-ups, is not backed by the code, and the only safety feature has real bugs. The commit timing is clean, so the problems are fixable before the freeze (2026-11-30 18:00 UTC). If the author adds the licence and `SAFETY.md`, fixes the track, and implements and traces the follow-up drafting, this could reach 3 or higher.