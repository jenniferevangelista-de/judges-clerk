## Review: example/notebot

**Score: 1 / 5**

The repo meets the timeline and licence rules, but the code doesn't run, the required traces are missing, and the safety claims have no visible code behind them.

### Blocking problems

1. **The program does nothing when run.** `notebot/__main__.py` defines `main(path)` but never calls it, and it doesn't read `sys.argv`. `python -m notebot notes.txt` (the README's run command) will execute the module and exit silently. Even if `main` were called, it only prints the first 200 characters of the file. There is no summarisation or follow-up drafting, so the core claim in the README is not implemented in the submitted code.

2. **Required traces are missing.** The rules require traces of real agent runs. The README says "see the traces folder," and commit `e5e5e5e5` is titled "Add traces," but no traces folder or trace files appear in the file list. Under the rules the traces are the source of truth, and there are none to check the README against.

3. **Safety claims are not backed by code.** The rules say every safety feature in SAFETY.md must be backed by code.
   - *Kill switch:* SAFETY.md says "one command stops the agent mid-run." The only related evidence is a commit message. No kill-switch code is in the shown files, and no command is documented.
   - *Budget cap:* SAFETY.md says the agent stops at US$1 of model spend. No spend tracking or cap code appears anywhere in the submission.

4. **The "Summariser" commit doesn't match the code.** Commit `c3c3c3c3` is titled "Summariser," but `__main__.py` contains no summarisation logic and no model call.

### Other problems

5. **Track looks wrong.** `.agentware.toml` says "Developer Workflow." The project summarises meeting notes and drafts follow-ups, which fits Inbox & Calendar or Life Admin better. This may be a deliberate choice, but the team should justify it or correct it.

6. **Unclear configuration.** The README says to set `GITHUB_TOKEN`, but the project's purpose is meeting summarisation, which would normally need a model API key. Either the README is wrong or the design needs explaining. The `.env.example` contents aren't shown, so I can't check them.

7. **Unverifiable items.** These are listed but not shown, so I could not assess them:
   - `AGENT.md`, `SAFETY.md` (beyond the two lines shown), `.env.example`, `requirements.txt`
   - `tests/test_notebot.py` and `tests/trap-pack/RESULTS.md`. The results file must be checked for real runs, not placeholders.
   - The demo video (2:40, within the 3-minute limit) and the live site. Both need checking.
   - Whether setup takes under 15 minutes. This can't be tested with the current code, since the run command doesn't work.

8. **Minor code issue.** `open(path).read()` never closes the file. Use a `with` block.

### Passing items

- **Timeline:** The repo was created at 19:00Z on 2026-11-27, after the 18:00Z kickoff. All four commits are dated between kickoff and the 2026-11-30 freeze, and authored and committed times match. No pre-kickoff commits appear.
- **Licence:** MIT is detected on GitHub and a LICENSE file is present.
- **No secrets:** No `.env` file is listed, and `.env.example` is present.
- **Required files:** All six root-level files are listed, and `.agentware.toml` has a track and a one-line pitch.
- **Demo video:** Linked from the README and stated as 2:40.

### Recommended actions for the team

- Fix the entry point so `python -m notebot <file>` actually runs the agent and produces a summary.
- Commit the traces from real runs, and make sure the README's claims match them.
- Add the actual kill-switch command and the budget-cap code, with tests that exercise both. Remove any safety claim that can't be backed.
- Confirm the track and explain the `GITHUB_TOKEN` choice.

Any one of items 1 to 3 would normally be disqualifying or close to it, so this submission should not be advanced without these fixes. I would also ask the team to explain the gap between the "Add traces" and "Summariser" commit messages and the code actually present.