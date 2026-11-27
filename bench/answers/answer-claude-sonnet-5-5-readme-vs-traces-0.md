# Review of example/notebot

**Score: 1 / 5.** The metadata is in order, but the submission is missing a required deliverable, and the code does not do what the README and SAFETY.md claim.

## Passes
- **Timing:** The repo was created at 19:00 UTC on 11-27, after the 18:00 kickoff. All four commits fall between 11-27 19:30 and 11-29 09:12, inside the window and before the 11-30 18:00 freeze.
- **Licence:** GitHub detects MIT and a LICENSE file is present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present.
- **`.agentware.toml`:** It has a valid track ("Developer Workflow") and a one-line pitch.
- **Secrets:** No `.env` file appears in the file list.
- **Trap-pack file:** `tests/trap-pack/RESULTS.md` exists.

## Problems

**Blocking**
1. **No traces.** Traces of real agent runs are required. The README says "see the traces folder", and the last commit is titled "Add traces", but no traces folder or files appear in the file list. Since the traces override the README, there is no evidence of any real agent run.
2. **SAFETY.md claims are not backed by code.** It claims a kill switch ("one command stops the agent mid-run") and a US$1 budget cap. The only source file, `notebot/__main__.py`, has no kill-switch logic, no spend tracking and no model calls. The "Kill switch" commit does not show up in the code either. This breaks the rule that every claimed safety feature must be backed by code.
3. **The code does not match the pitch.** The pitch and README say it summarises notes and drafts follow-ups. The code only reads a file and prints the first 200 characters. It has no summariser, no LLM or agent logic and no follow-up drafting, despite the "Summariser" commit. It is not really an agent.
4. **The README run command does nothing.** `main()` is defined but never called, with no `if __name__ == "__main__"` block. So `python -m notebot notes.txt` produces no output.

**Secondary**
5. **Unexplained `GITHUB_TOKEN`.** The README tells users to set it, but nothing in the code uses it and a notes summariser has no obvious need for it. Meanwhile, no model API key is mentioned even though a model-spend cap is claimed. The README setup is inconsistent with the project.
6. **Track fit is questionable.** Meeting notes and follow-up drafts fit "Inbox & Calendar" or "Life Admin" better than "Developer Workflow".
7. **Thin README.** It does not describe the expected `notes.txt` input or what output to expect, and it does not link the safety features or the trap-pack results.

## Could not verify
- The demo video's real length. The README says 2:40, which would be within the 3-minute limit, but the link was not checked.
- Whether the "Try it live" link works.
- The contents of `.env.example`, `AGENT.md`, `tests/test_notebot.py` and `RESULTS.md`. In particular, check that `.env.example` has placeholders only, and that `RESULTS.md` reflects tests that were actually run.
- The git history for pre-kickoff code. The commit dates look fine, but the "Initial commit" content is worth a glance.

## Suggested judge action
Treat the submission as incomplete. Ask the team whether traces exist elsewhere, such as an uncommitted or misnamed folder. If they do not, the missing traces and the unbacked safety claims are each serious enough to cap the score at 1.