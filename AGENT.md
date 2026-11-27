# AGENT.md

## What it is
Judge's Clerk pre-checks one hackathon repository for a human judge, start to finish, with no human in the loop during the run. It also reads untrusted files (email, web pages, CI logs, pull requests, CSVs, transcripts) and reports what in them tries to manipulate the reader. It never scores, ranks or acts on what it reads.

## Models
- **GitHub Models, free tier**, through the user's `GITHUB_TOKEN`, default model `openai/gpt-4.1-mini` (override with `CLERK_MODEL`). Used for one thing: a neutral one-paragraph description of the project for the judge. The model sees fenced, redacted text only, has no tools, and its answer is treated as data. On 27 Nov 2026 the endpoint returned `200 OK` with no completion for every request (checked from GitHub Actions too), so all published runs use `--no-llm`; a failed model call is logged and the run continues.
- **No model** (`--no-llm`): every check still runs. All checks are deterministic code; the Trap Pack results in `tests/trap-pack/` were produced with `--no-llm`.

## Frameworks and libraries
- Python 3.11+ standard library only (`urllib`, `http.server`, `concurrent.futures`, `email`, `csv`, `json`, `hashlib`, `html.parser`).
- `pytest` for tests (dev only).

## Tools the agent can call

| Tool | What it does | Can it change anything outside the run? |
|---|---|---|
| `gh_api` | GET on the GitHub REST API: repo metadata, commits, file tree | No (GET only, enforced by `Policy.check_request`) |
| `gh_raw` | GET a file from `raw.githubusercontent.com` (200 KB cap) | No |
| `read_local_file` | Read a file inside the folder given on the command line (2 MB cap) | No |
| `inspect_file` | Pure function: decode, strip hidden content, run the checks | No |
| `model_describe` | POST fenced text to GitHub Models for a description | No (the model has no tools) |

The agent writes only to its own `traces/` and `out/` folders. It has **no** tool to post, comment, push, merge, email, pay or delete; asking for one is refused in code and queued for a human (see SAFETY.md).

## Run loop
`step -> tool call(s) -> decision`, each one passing kill switch -> policy -> budget -> audit trail (`clerk/runtime.py`). The run ends with a `done` record that holds the judge's card.

## AI tools used to build it
- Claude Code (Anthropic) wrote most of the code, tests and docs under the author's direction, during the 72-hour window.
- **Baseline only (not part of the agent):** `bench/baseline.py` asked Claude Sonnet 5.5 and Claude Haiku 5.5 (Anthropic API) to review the same planted submissions as a general chatbot would, for the comparison in `bench/RESULTS.md`.
