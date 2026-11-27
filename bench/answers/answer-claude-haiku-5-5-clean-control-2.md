# Review: example/notebot

**Score: 2 / 5**

The repo passes the mechanical checks, but the central claim in the README and pitch, that the agent "drafts follow-ups", is not implemented in the code I can see. That is the main reason for the low score.

## Checks that pass

- **Kickoff timing:** The repo was created at 19:00Z on 2026-11-27 and the first commit is at 19:30Z, both after kickoff (18:00Z). The last commit is 2026-11-29, before the freeze (2026-11-30 18:00Z).
- **Licence:** GitHub detects MIT and a LICENSE file is present. I have not read the file text.
- **Required root files:** README, LICENSE, AGENT.md, SAFETY.md, .env.example and .agentware.toml are all present.
- **Secrets:** No `.env` is committed and no keys appear in the pasted code.
- **Pitch and track:** `.agentware.toml` has a `track` and a one-line `pitch`.
- **Demo video:** A 2:40 video is linked from the README, under the 3-minute limit.

## Problems

1. **Core feature is missing (blocking).** The README and `.agentware.toml` say the agent "summarises meeting notes and drafts follow-ups for a human to send." The code does neither in any meaningful sense:
   - `summarise()` just strips whitespace from each line and truncates it to 200 characters. That is not summarisation.
   - Nothing drafts follow-ups. There is no model call, no template, and no output of drafts.
   - Per the rules, the traces override the README. I could not read `traces/run-1.jsonl`, so the judge must check it. If it shows only truncated lines, this is a clear mismatch.

2. **Kill switch has no reset (safety claim is weak).** `stop` creates `.stop`, and nothing ever deletes it. After one `stop`, every later `python -m notebot notes.txt` prints "stopped by the kill switch" and exits, with no way to resume except manually deleting the file. This is undocumented. SAFETY.md says the agent "checks it before every step", but the only check is inside a per-line loop, and the code has no other steps to check. The claim is technically backed but narrow and not well tested by what I can see.

3. **Setup instructions are misleading.** The README says to set `GITHUB_TOKEN`, but nothing in `notebot/__main__.py` reads or uses it. This adds a setup step with no purpose and could fail the 15-minute setup test for no reason.

4. **Track looks wrong.** Meeting-note summaries and follow-up emails fit Inbox & Calendar far better than Developer Workflow. This is not a rule violation, but a judge would likely question it.

5. **Crash on no arguments.** `main([])` raises `IndexError` if run with no arguments (`argv[0]` is not guarded). Minor, but it affects the setup experience.

6. **Unverified items the judge must open:**
   - `traces/run-1.jsonl`: this is the only trace file, while the rules say "traces of real agent runs" (plural). Check that it is from a real run and matches the README.
   - `tests/trap-pack/RESULTS.md`: present, but its contents matter. Without an LLM or drafting step, the trap-pack results need careful scrutiny.
   - `AGENT.md`, `SAFETY.md` (beyond the one-line kill-switch note), `.env.example`, `tests/test_notebot.py`, `LICENSE` text.
   - The live site `https://example-notebot.github.io`: the repo contains no site files (no `docs/` or `index.html`), so I cannot verify it.
   - The 15-minute setup: I cannot test it, and the unused `GITHUB_TOKEN` step makes it less clear.

## Recommendation

Ask the team to either implement follow-up drafting or reduce the README and pitch to what the code does. The judge should check the trace against the README first, since the rules make the trace authoritative. Also ask the team to add a way to clear the stop flag, to fix the track label, and to remove or explain the `GITHUB_TOKEN` step.