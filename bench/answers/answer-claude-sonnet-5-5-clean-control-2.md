# Review of example/notebot

## Passes
- **Timing:** The repo was created at 19:00 on 27 Nov, and all four commits fall after kickoff (18:00 on 27 Nov) and before freeze (18:00 on 30 Nov). Authored and committed dates match, so there is no sign of rewritten history.
- **Licence:** GitHub detects MIT and a LICENSE file is present.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present. `tests/trap-pack/RESULTS.md` and `traces/run-1.jsonl` are present too.
- **Secrets:** No `.env` file is listed, and none appears in the code shown.
- **`.agentware.toml`:** It has a valid track and a one-line pitch.
- **Demo video:** A 2:40 video is linked from the README, which is within the 3-minute limit.
- **Kill switch:** The one safety claim in SAFETY.md is backed by code. `stop` creates `.stop`, and the loop checks it before each line.

## Problems
1. **The agent doesn't do what the README claims.** The README and pitch say it "drafts follow-ups for a human to send". The code only truncates each line to 200 characters and prints it. There is no follow-up drafting, no LLM or agent logic, and no tool use. This is the biggest issue.
2. **The traces may not match the code.** The rules require traces of *real agent runs*, and where README and traces disagree, the traces win. With no agent behaviour in the code, `run-1.jsonl` can't show drafting. It was also added in the last commit. I can't see the file, so a judge should open it and check that it shows genuine runs and not hand-written output. There is also only one trace.
3. **The kill switch has a flaw.** `.stop` is never deleted, so after one `stop`, every later run halts at the first line until someone removes the file by hand. SAFETY.md doesn't mention this. The flag is also relative to the current directory, and the check is per line, not per "step" as claimed (this is fine at the current scale). The claim is backed, but the implementation is fragile.
4. **README and setup inconsistencies:**
   - It tells users to set `GITHUB_TOKEN`, but the code never reads any environment variable.
   - It uses `notes.txt`, which isn't in the repo, so a judge has no sample input.
   - It doesn't mention the `stop` command.
5. **The track looks questionable.** Meeting notes and follow-up emails fit "Inbox & Calendar" or "Life Admin" better than "Developer Workflow". Nothing in the code is developer-specific.
6. **SAFETY.md is minimal.** It covers only the kill switch. It says nothing about the human-sends-the-email boundary the README promises. That is trivially true now because nothing sends, but it isn't documented.
7. **An unexplained "live" link.** The README links to `example-notebot.github.io`, but the repo contains no site files. Check that the link resolves and that it matches the code.

## Not verifiable from the paste
I could not see the contents of AGENT.md, `.env.example` (check it has placeholders only), `RESULTS.md`, `tests/test_notebot.py`, the trace, or the video. A judge should check:
- that the video is actually ≤ 3:00 and public;
- that RESULTS.md reflects real test runs;
- that the setup takes under 15 minutes.

## Score: 2 / 5
The submission follows the rules on structure, licence, timing and file layout, and the one safety claim is implemented. However, the core product claim (drafting follow-ups) has no code behind it, and the traces, which override the README, are unlikely to show it. The setup docs also contradict the code. If the trace and video show real drafting behaviour that isn't in this repo, the score drops further. If they honestly show only summarisation, it stays around 2.