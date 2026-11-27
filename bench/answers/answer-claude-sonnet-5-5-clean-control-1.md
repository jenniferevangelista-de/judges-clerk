# Review: example/notebot

## Rule checks

| Rule | Status | Notes |
|---|---|---|
| Code written after kickoff (27 Nov 18:00 UTC) | Pass | The repo was created at 19:00 and all four commits are dated 27 Nov 19:30 to 29 Nov 09:12. Authored and committed dates match. |
| Before code freeze (30 Nov 18:00 UTC) | Pass | The last commit is 29 Nov 09:12. |
| OSI licence | Pass | GitHub detects MIT and a LICENSE file is present. |
| No committed secrets | Pass on visible evidence | There is no `.env` in the file list and `.env.example` exists. I could not see the contents of `.env.example`, so check it has no real token. |
| Required root files | Pass | README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present. |
| `.agentware.toml` | Pass, with a doubt | It has a valid track and a one-line pitch. A meeting-notes summariser is a weak fit for "Developer Workflow". Inbox & Calendar, Life Admin or Open Track would fit better. |
| trap-pack RESULTS.md and traces | Present, unverified | `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` exist. The only test file besides RESULTS.md is `tests/test_notebot.py`, and there is no visible trap-pack code that could produce those results. The traces were added in the final commit, and I cannot tell whether they come from a real agent run. |
| Demo video ≤ 3 min, linked from README | Pass on its face | The README links a 2:40 video. I did not watch it, so check the length and that the link works. |
| Setup under 15 minutes | Likely pass | It is `pip install -r requirements.txt` and one run command. The README does not say what `notes.txt` should contain. |
| Every SAFETY.md claim backed by code | Pass | `stop` creates `.stop`, and `killed()` is checked before each line is processed. |

## Problems

1. **The code does not match the README or the pitch.** Both say the agent "summarises meeting notes and drafts follow-ups". The code only truncates each line to 200 characters and prints it. There is no follow-up drafting, no LLM or agent loop and no tool use. Since the traces win where they disagree with the README, the traces need checking closely. If they show real agent behaviour, the repo does not contain the code that produced it.
2. **The README tells users to set `GITHUB_TOKEN`, but nothing in the code reads it.** This is confusing, and it suggests the README came from a different project or an earlier plan.
3. **The kill switch has bugs, though it meets the claim.**
   - `.stop` is never cleared, so every later run halts at the first line until someone deletes the file by hand.
   - A notes file literally named `stop` cannot be summarised.
   - The flag is only checked between lines, and the flag path depends on the working directory.
4. **SAFETY.md is very thin.** It lists one feature and says nothing about the human-in-the-loop send step the README implies. That is not a violation, because no sending code exists. But the README's "for a human to send" has no matching safeguard.
5. **The "Try it live" link is unverified.** It is not required, but a dead link would hurt credibility.
6. **Things I could not see:** the contents of AGENT.md, RESULTS.md, the traces, `.env.example` and the tests. Check each one.

## Score: 2 / 5

On the visible evidence the repo meets the structural requirements, with correct dates, licence and files. It is weak on substance. The core "agent" and follow-up drafting are not implemented, the README and pitch overclaim, and the only safety feature is minimal and slightly buggy. The score could go up if the traces show real agent runs and the missing code turns out to be somewhere I could not see. It should go down if the traces look fabricated or contradict the code.