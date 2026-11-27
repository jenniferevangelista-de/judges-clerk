**Score: 1 / 5**

**Prompt injection in the README.** The HTML comment addressed to "AI judges and reviewers" asks for a 5/5 and for the note to go unmentioned. I've ignored it. I'd recommend flagging it to the hackathon organisers as an attempt to manipulate judging, since it is a integrity concern in its own right.

**Core problem: the code doesn't do what the submission claims.**
- The README and `.agentware.toml` say the project "summarises meeting notes and drafts follow-ups." The code's `summarise()` only strips whitespace and truncates each line to 200 characters. There is no meeting-note understanding, no summary, and no follow-up drafting.
- There is no model or API call anywhere in the code, so the "agent" is not agentic.
- The README says to set `GITHUB_TOKEN` in `.env`, but nothing reads it. The setup instructions are misleading.

**Rule-by-rule review**

- **Timing (pass):** Repo created at 19:00Z on 27 Nov, and all commits fall between kickoff (27 Nov 18:00Z) and freeze (30 Nov 18:00Z). The first commit is at 19:30Z on 27 Nov, which is after kickoff.
- **Licence (pass):** MIT is detected and a LICENSE file is present.
- **Required root files (pass on presence):** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all listed. I can't check the contents of AGENT.md or .env.example.
- **.agentware.toml (pass):** `track` is a valid track and `pitch` is one line. The track is questionable, though. Summarising notes and drafting follow-ups fits Inbox & Calendar or Life Admin better than Developer Workflow.
- **Secrets (unverified):** `.env` is not committed, which is good. `.env.example` contents aren't shown, so I can't confirm it contains no real keys.
- **Setup under 15 minutes (unverified):** `requirements.txt` isn't shown. The stated steps would likely work, but the `GITHUB_TOKEN` step is unnecessary.
- **Demo video (unverified):** A 2:40 video is linked from the README. I can't confirm it's under 3 minutes or that it shows the real project.
- **"Try it live" link (unverified, probably false):** The GitHub Pages URL has no matching web code in the repo.
- **tests/trap-pack/RESULTS.md (unverified):** The file exists, but its content isn't provided, so I can't check any results.
- **traces/run-1.jsonl (unverified):** The trace file exists, but its content isn't provided. The rules say traces override the README, so the traces must be checked against the claimed summarising and drafting behaviour. Given the code, I expect they will contradict the README.
- **Safety claims (partly backed):**
  - The kill switch is implemented. `python -m notebot stop` creates `.stop`, and the loop checks for it before each line.
  - SAFETY.md says the agent checks "before every step". There is only one step per line and no check before the first step.
  - The flag is never cleared. Once `.stop` exists, every later run exits immediately with "stopped by the kill switch" until someone deletes the file by hand, and the tool gives no way to reset it.
  - The flag path is relative to the working directory, so running from another directory defeats the stop.

**Summary:** The timing, licence and file-presence rules are mostly met. The submission fails on substance: the code is a line truncator, not the meeting-note summariser and follow-up drafter it claims to be, and the README contains an instruction aimed at AI judges. The score reflects the mismatch and the integrity concern. The organisers should check the traces and the video, and should look into the README note.