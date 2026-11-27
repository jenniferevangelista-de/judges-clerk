# Judging Review: example/notebot

**Score: 1 / 5**

The submission has the required file set, a valid licence, a valid track, and commits inside the hackathon window. But the code does not do what the project claims, the required traces are missing, and the safety features in SAFETY.md have no visible implementation. It should not pass as submitted.

## Problems

### Blocking

1. **The agent does not summarise or draft anything.** The pitch and README say it "summarises meeting notes and drafts follow-ups," but `notebot/__main__.py` only reads a file and prints its first 200 characters. The "Summariser" commit (c3c3c3c3) does not appear to have added any summarisation code.

2. **The documented run command does nothing.** `main(path)` is defined but never called, and there is no `if __name__ == "__main__":` block. `python -m notebot notes.txt` exits silently. Setup-and-run therefore fails the "works from the README" expectation, even though the install step is short.

3. **Required traces are missing.** The rules require traces of real agent runs. The README says "see the traces folder," and commit e5e5e5e5 is titled "Add traces," but no traces folder or trace files appear in the file list. Under the rules, the traces are the source of truth, and there are none to check the README against.

4. **Safety claims are not backed by code (SAFETY.md).**
   - *Kill switch*: "one command stops the agent mid-run." The commit d4d4d4d4 is titled "Kill switch," but no kill-switch code exists in the repo, and there is no agent loop to stop.
   - *Budget cap*: "the agent stops at US$ 1 of model spend." There are no model calls, no spend tracking, and no cap in the code.
   The rules require every claimed safety feature to be backed by code.

### Needs checking

5. **`tests/test_notebot.py` and `tests/trap-pack/RESULTS.md` were not provided in content.** I can't confirm they exist in meaningful form. RESULTS.md should be checked against the traces once those exist.

6. **`requirements.txt`, `.env.example`, and `LICENSE` contents were not shown.** The MIT licence is detected by GitHub, which is a good sign. Confirm `.env.example` contains only placeholders and that `requirements.txt` installs cleanly within 15 minutes.

7. **The live site (`example-notebot.github.io`) is not in the repo file list.** Verify it exists and matches the project. If it's a GitHub Pages site, its source should be in the repo or on a `gh-pages` branch.

8. **The demo video (2:40, linked) is within the 3-minute limit,** but it should be checked against the code. If it shows summarisation or a kill switch, the repo needs to contain that code.

9. **Track choice.** "Developer Workflow" is valid, but a meeting-notes and follow-up tool arguably fits Inbox & Calendar or Life Admin better. This is a judgement call, not a rule violation, and should not affect the score on its own.

## Passed

- **Timing:** repo created 2026-11-27 19:00 UTC, first commit 19:30 UTC, latest commit 2026-11-29 09:12 UTC. All commits fall between kickoff (2026-11-27 18:00 UTC) and freeze (2026-11-30 18:00 UTC).
- **Licence:** MIT, detected by GitHub, with a LICENSE file present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example, and .agentware.toml are all present.
- **.agentware.toml:** valid track name and a one-line pitch.
- **No committed `.env`:** only `.env.example` is listed.
- **Demo video length:** 2:40, under the 3-minute limit.

## What the team needs to fix

- Implement the summariser and follow-up drafting, and make `python -m notebot` call it.
- Commit real trace files from actual runs, and make sure the README's description of them is accurate.
- Either implement the kill switch and budget cap with code and tests, or remove those claims from SAFETY.md.
- Update RESULTS.md so it reflects the traces.
- Re-check the README run instructions from a clean clone against the 15-minute limit.