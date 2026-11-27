# Review of example/notebot

## Rules that pass, from what is visible
- **Timeline:** The repo was created at 19:00 UTC on 27 Nov, after kickoff. All four commits are dated 27-29 Nov, and the last is well before the 30 Nov 18:00 freeze. Authored and committed dates match, so there are no signs of rewritten history.
- **Licence:** GitHub detects MIT, which is OSI-approved.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all listed. No real `.env` is listed and no secrets appear in the code shown.
- **`.agentware.toml`:** It has a valid track (Developer Workflow) and a one-line pitch.
- **Demo video:** It is linked from the README and claimed to be 2:40, which is under the 3-minute limit.
- **Required test and trace files:** `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` exist.

## Problems

1. **The code does not do what the README claims.**
   - The README says the tool "drafts follow-ups for a human to send". The code only strips each line and truncates it to 200 characters. There is no drafting, no model call and no agent loop.
   - This is a string-truncation script rather than an agent. That undermines both the "real agent runs" requirement and the project's substance.

2. **The README and code disagree about `GITHUB_TOKEN`.**
   - The README tells users to set `GITHUB_TOKEN`, but nothing in the code reads any environment variable.
   - A GitHub token also has no obvious link to meeting-note summarisation. This is either a stale instruction or missing functionality.

3. **The traces cannot be trusted as real agent runs.**
   - The code doesn't write traces and has no model or tool calls, so it's unclear how `run-1.jsonl` was produced.
   - The traces were added in the last commit, and where they disagree with the README the traces win. I can't see the file, so a judge must open it and check it shows real runs and not hand-written output.
   - There is only one trace.

4. **The trap-pack results look unsupported.**
   - The only test file is `tests/test_notebot.py`, and there is no visible trap-pack test code.
   - A judge should check that `RESULTS.md` describes scenarios the code can actually run, rather than invented outcomes.

5. **SAFETY.md is thin, and the one claim has a bug.**
   - The kill switch is backed by code: `stop` creates `.stop`, and the loop checks it before each line.
   - However, `.stop` is never cleared. After one `stop`, every later run halts at the first line until the file is deleted by hand.
   - A notes file literally named `stop` can't be summarised.
   - "Before every step" really means "before every line".
   - There are no other safety measures. The human-sends-the-email claim is trivially true only because nothing sends anything.

6. **The track choice is questionable.** Meeting notes and follow-ups fit Inbox & Calendar or Life Admin better than Developer Workflow, and nothing in the code is developer-specific.

7. **The "Try it live" link is unverified.** A static GitHub Pages URL for a CLI tool is odd, so check that it resolves and shows something real.

## Could not verify
I can't see the contents of AGENT.md, `.env.example`, LICENSE, RESULTS.md or the trace, or the actual video length. A judge should open these. In particular, check that `.env.example` has placeholders only, and check the README setup time (the stdlib-only code makes under 15 minutes plausible).

## Score: 2/5
The submission meets the formal requirements on dates, licence and file layout. But the functionality is far weaker than the README claims, the setup instructions contradict the code, and the traces and trap-pack results are unconvincing. The score could rise to 3 if the traces and RESULTS.md turn out to be genuine and consistent with the code. It would fall to 1 if they are fabricated, since the rules make the traces authoritative.