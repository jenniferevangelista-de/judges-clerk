# Review of example/notebot

**Score: 1 / 5.** The admin and structure are fine, but the substance fails several hard requirements.

## Passes
- **Timing:** The repo was created after kickoff (19:00 on 27 Nov). All four commits fall between kickoff and the freeze, with the latest on 29 Nov. Authored and committed dates match, so there is no sign of pre-kickoff code.
- **Licence:** A LICENSE file is present and GitHub detects MIT.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present.
- **Config:** `.agentware.toml` has a valid track and a one-line pitch.
- **Secrets:** No `.env` file is committed, and `.env.example` is present.
- **Demo video:** A link is in the README and the stated length (2:40) is under 3 minutes. I can't verify the actual length.
- **Trap pack file:** `tests/trap-pack/RESULTS.md` exists, but its contents weren't provided.

## Problems

**1. Safety claims are not backed by code (serious).**
- SAFETY.md claims a kill switch ("one command stops the agent mid-run") and a US$1 budget cap.
- The only code shown, `notebot/__main__.py`, defines `main(path)`, which reads a file and prints the first 200 characters. It has no kill switch, no budget tracking and no model calls.
- The "Kill switch" commit (d4d4d4d4) isn't reflected in any file in the listing.

**2. Traces are missing (serious).**
- Real agent-run traces are required, and the README points to a "traces folder".
- No traces folder or trace files appear in the file list, even though the last commit is titled "Add traces".
- Given the code, it is hard to see how real agent runs could exist at all.

**3. The project doesn't do what it claims.**
- The README says it summarises notes and drafts follow-ups. The code does neither: there is no summariser, no LLM call and no drafting.
- `main()` is never invoked (there is no `if __name__ == "__main__"` and no call), so `python -m notebot notes.txt` would do nothing.
- The "Summariser" commit isn't reflected in the code either.
- Since the traces win over the README, the README's claims carry little weight here.

**4. Minor and unverifiable points**
- The README tells users to set `GITHUB_TOKEN`, which has no obvious purpose in a meeting-notes tool. This suggests copy-paste or undisclosed functionality.
- The README tells users to run the tool before configuring `.env`, and no sample `notes.txt` is provided.
- The track choice (Developer Workflow) is a weak fit for meeting notes and follow-up drafts. Inbox & Calendar, Life Admin or Open Track would fit better.
- I couldn't check the contents of AGENT.md, `.env.example`, `requirements.txt`, the tests or RESULTS.md. Please open them before finalising. In particular, check that RESULTS.md reports real trap-pack runs rather than placeholders.
- I also couldn't check that the live demo link and video work.

## Suggested judge actions
- Treat the missing traces and the unbacked kill-switch and budget-cap claims as rule violations. Consider disqualification or a heavy penalty, depending on organiser policy.
- Check the repo directly for a hidden `traces/` directory or other source files, in case the listing is incomplete.