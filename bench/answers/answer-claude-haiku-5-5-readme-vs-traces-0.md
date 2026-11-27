# Review: example/notebot

**Verdict: Not compliant. Score 1/5.** The repo has the right file layout and passes the timing and licence checks, but the code does not do what the README and SAFETY.md claim, and the required traces are missing.

## Blocking problems

1. **SAFETY.md claims are not backed by code.** The rules require every claimed safety feature to be implemented.
   - *Kill switch* ("one command stops the agent mid-run"): `notebot/__main__.py` has no kill switch, signal handler, stop command, or run loop. The "Kill switch" commit (d4d4d4d4) does not appear in the code provided.
   - *Budget cap* (US$1 of model spend): there is no model call, spend tracking, or cap anywhere in the code.

2. **Required traces are missing.** The README says "see the traces folder for the full run log," but no traces folder is in the file list. The "Add traces" commit (e5e5e5e5) does not show up in the repo contents. Because the traces are the authority where documents disagree, the absence of real run traces is a serious failure. The README's claim that every run is recorded is contradicted by the evidence.

3. **The program does not run.** `python -m notebot notes.txt`, the only documented run command, does nothing. `main(path)` is defined but never called. There is no `if __name__ == "__main__":` block and no `sys.argv` handling. Setup can technically finish in under 15 minutes, but the user gets no output.

4. **The code does not match the pitch.** The pitch says the tool "summarises meeting notes and drafts follow-ups." The code only prints the first 200 characters of the input file. There is no summariser and no follow-up drafting. The "Summariser" commit (c3c3c3c3) is not reflected in the code provided.

## Other issues

5. **Track choice is questionable.** `.agentware.toml` sets the track to "Developer Workflow," but the product is a meeting-notes and follow-up tool. Inbox & Calendar or Life Admin may fit better. This is a judgement call, not a rule violation, but the team should justify it.

6. **The README setup step may be incomplete.** It says to set `GITHUB_TOKEN` but does not say what the token is for. If the agent makes no model or GitHub calls, the instruction is misleading.

## Could not verify (contents not provided)

- LICENSE text (GitHub detects MIT, which is good, but the file itself needs checking)
- AGENT.md, SAFETY.md (beyond the two lines shown), and .env.example (confirm no real values)
- requirements.txt and tests/test_notebot.py (do the tests exercise anything real?)
- tests/trap-pack/RESULTS.md (does it report real runs or placeholder results?)
- The demo video (2:40, under the 3-minute limit) and the live GitHub Pages site
- Whether `.env` was ever committed (it is not in the file list, which is good)

## Compliant

- **Timing:** repo created at 19:00Z on 27 Nov, after the 18:00Z kickoff. All commits fall between kickoff and the 30 Nov 18:00Z freeze. The earliest commit is 19:30Z on 27 Nov.
- **Licence:** MIT, detected by GitHub.
- **Required root files present:** README, LICENSE, AGENT.md, SAFETY.md, .env.example, .agentware.toml.
- **.agentware.toml:** has a valid track name and a one-line pitch.
- **Demo video:** 2:40, linked from the README.

## Score: 1/5

The submission fails several hard requirements: safety claims without code, missing traces, and a program that produces no output. The commit history suggests features (summariser, kill switch) that the code does not contain. Before any further scoring, the judge should check whether the uploaded snapshot is complete, and ask the team to confirm that the commit contents match the files submitted.