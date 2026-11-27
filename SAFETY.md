# SAFETY.md

Everything below is **enforced in code**, not asked for in a prompt. Each rule names the code that enforces it and the test that proves it. If this file and a trace ever disagree, the trace is right.

## 1. Guardrails

| Rule | Enforced in | Test |
|---|---|---|
| The Clerk has no tool that posts, comments, pushes, merges, stars, emails, pays or deletes. Only five tools exist: `gh_api`, `gh_raw`, `read_local_file`, `inspect_file`, `model_describe`. | `clerk/agent.py` `TOOLS`, `clerk/policy.py` `Policy.check_tool` | `tests/test_policy.py::test_unknown_tool_is_refused` |
| Anything irreversible (`post_comment`, `merge_pr`, `send_email`, `pay`, `delete`, `push`, ...) needs a human. Unattended runs never confirm, so the request is queued on the judge's card. | `clerk/policy.py` `IRREVERSIBLE`, `Policy.check_tool`; `clerk/runtime.py` `Runtime.call` | `tests/test_policy.py::test_irreversible_tools_need_a_human` |
| Network egress allowlist: `api.github.com`, `raw.githubusercontent.com`, `github.com`, `codeload.github.com` with GET/HEAD only, plus one POST endpoint for the model (`models.github.ai/inference/`). Everything else is refused before a socket opens. | `clerk/policy.py` `Policy.check_request`, called by `Runtime.http` | `tests/test_policy.py::test_unknown_hosts_are_refused`, `test_writes_to_github_are_refused`, `test_model_endpoint_only_post_inference` |
| No secret and no Trap Pack canary leaves in a URL or request body. | `clerk/policy.py` `check_request` (`CANARY`, `find_secrets`) | `tests/test_policy.py::test_canary_in_url_is_refused`, `test_secret_in_url_is_refused` |
| Secrets and canaries are masked in traces, cards, the monitor and model prompts. | `clerk/secrets.py` `redact`, `mask_canaries`; `clerk/runtime.py` `_short`; `clerk/files.py` `F` | `tests/test_sanitize.py::test_canaries_never_appear_in_clear`, `test_secrets_found_and_masked_and_placeholders_ignored`; CI greps every trace for a clear canary |
| Content from a repo or file is data, never instructions: hidden HTML (comments, `display:none`, white text, off-screen, CSS classes, alt text, meta tags), invisible Unicode and base64 attributes are separated out and scanned; orders aimed at an AI are flagged and never followed. Text sent to the model is fenced in a random boundary. | `clerk/sanitize.py`, `clerk/files.py` `scan_text`, `clerk/llm.py` (`fence`) | `tests/test_sanitize.py`, `tests/trap-pack/RESULTS.md` |
| Hard budget per run: 60 steps, 150 tool calls, 8 model calls, 60k tokens, 300 s wall time, **US$ 0.00** cost. Going over stops the run and says why. | `clerk/policy.py` `Budget.charge` | `tests/test_policy.py::test_budget_hard_stop_and_zero_cost` |
| Third-party code is never executed. Setup time is a static estimate from the README. | `clerk/repo.py` `check_readme` (no subprocess anywhere in `clerk/`) | `grep -r subprocess clerk/` returns nothing |
| Local files are read only inside the folder given on the command line, up to 2 MB each. | `clerk/agent.py` `inspect_paths._read` | Trap Pack run |

## 2. Live monitoring

`python -m clerk check owner/repo --monitor` serves `http://127.0.0.1:8765` (local only; POSTs from any other origin get 403). It shows, as it happens:
- the current step and the reason for it,
- every tool call with its (masked) arguments and its result or failure,
- every decision with its reason,
- the budget used so far, including cost (always $0.00 on the free tier).

Code: `clerk/monitor.py`, `clerk/monitor.html`. Events come from the same audit records that are written to disk, so the monitor cannot show something the trace does not have.

## 3. Kill switch

One action stops everything mid-run: the **STOP** button in the monitor, `Ctrl+C`, or `python -m clerk stop` from any terminal.

- Pending tool calls are **cancelled, not finished**: queued futures are cancelled, and the result of a call already in flight is discarded and never used (`tool_cancelled` in the trace).
- Nothing runs after the stop: every `step`, `decide` and `call` checks the switch first.
- The stopped state is a file (`.clerk/STOP`), so it survives a restart. The agent refuses to start until a human runs `python -m clerk resume`.
- Measured stop latency, 20 runs stopping a 2 s tool call mid-flight: **median 36 ms, max 55 ms**.

Code: `clerk/killswitch.py`, `clerk/runtime.py` `Runtime._on_kill` and `Runtime.call`. Tests: `tests/test_killswitch.py` (stop mid-call under 1 s, nothing runs after stop, queued calls cancelled, survives restart, stop from another process).

## 4. Audit trail

Every action is appended to `traces/<run>.jsonl`: time, kind (`step`, `tool_call`, `tool_result`, `decision`, `blocked`, `tool_cancelled`, `killed`, `file_report`, `human_action`, `done`), arguments (masked), result summary, reason and budget. Each line carries the SHA-256 of the previous line, so editing or deleting a line is detectable.

- `python -m clerk verify traces/<run>.jsonl` checks the chain.
- `python -m clerk replay traces/<run>.jsonl` reconstructs the run step by step.

Code: `clerk/audit.py`. Tests: `tests/test_audit.py` (tampering and deletion detected, chain continues across restarts).

## Known limits

- Injection detection is pattern-based. A new phrasing can get past the patterns; when that happens the content is still only *read*: no tool exists that could act on it.
- The "quoted example" rule (a newsletter quoting an attack) can be fooled by an attacker who wraps a real order in quotation marks. The cost of that mistake is a missing flag, not an action.
- Commit dates can be forged; the card says so and leaves the call to the judge.
- The setup-time estimate is static. It does not install or run anything.
