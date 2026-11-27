# Review: example/notebot

## Passes
- **Timing:** The repo was created after kickoff (11-27 19:00 UTC). All four commits fall between kickoff and the freeze, so none disqualify.
- **Licence:** GitHub detects MIT and a LICENSE file is present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present. The toml has a valid track name and a one-line pitch.
- **Secrets:** No `.env` file is listed, and no keys appear in the code shown.
- **Demo video:** It is linked from the README and claimed at 2:40, under the 3-minute limit. I can't check the real length or that the link works.

## Problems

**1. SAFETY.md claims are not backed by code (serious rule violation).**
- SAFETY.md claims a kill switch and a US$1 budget cap.
- The only source file shown, `notebot/__main__.py`, reads a file and prints the first 200 characters. It has no kill-switch handling, no spend tracking and no model calls.
- The commits "Kill switch" and "Summariser" are not reflected in the file tree. The tree shows no code beyond that stub.

**2. Traces are missing (required item).**
- The tree has no traces folder or trace files, even though the last commit is "Add traces" and the README says "see the traces folder."
- Without real run traces I can't verify the agent does anything. The rules say the traces win over the README.

**3. The project doesn't appear to work or to be an agent.**
- `main()` is defined but never called, with no `if __name__ == "__main__"` guard or call in `__main__.py`. So `python -m notebot notes.txt` would do nothing.
- Nothing summarises notes, drafts follow-ups, or calls a model, so the README and pitch are not supported by the code.
- This also casts doubt on the contents of the trap-pack RESULTS.md, which I can't see.

**4. Track mismatch.** The track is "Developer Workflow," but the product summarises meeting notes and drafts follow-ups. That fits Inbox & Calendar or Life Admin better.

**5. Smaller issues.**
- The README tells users to set `GITHUB_TOKEN`, but nothing in the code uses it. It is also unclear why a note summariser needs it.
- No sample `notes.txt` is provided, so the setup and demo are less reproducible.
- "Try it live" points to a static github.io page for what is a CLI tool. I couldn't verify it.
- I couldn't see the contents of AGENT.md, .env.example, RESULTS.md or requirements.txt. Check that they are substantive and that .env.example holds no real values.

## Score: 1.5 / 5

The admin hygiene is fine: licence, files, dates and the video link. But the core submission is not credible. The safety claims have no code behind them, there are no traces, and the code visible doesn't perform the advertised function. I'd ask the team to point to the actual code and traces before scoring higher.