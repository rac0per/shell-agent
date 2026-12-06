# Progress

Current phase: multi-step CLI milestone complete. [CHECKLIST.md](CHECKLIST.md) owns the task order and status.

- The CLI plans from observed step results. Explicit output and report checks verify completion. For supported open-ended goals, the CLI locks the first proposal's criteria and checks current-run evidence.
- Reviewed execution supports selected Git commands and local listener reports. General PowerShell/Bash execution remains preview-only.

## 2026-12-06 | DeepSeek-only natural-language commands

- `src/shell_agent/planner.py` and `chat.py` share the DeepSeek endpoint and default model. `task` no longer falls back to fixed phrases or another provider. `--model` accepts DeepSeek names.
- `CHECKLIST.md`, `AGENTS.md`, `README.md`, and the project docs now require a live DeepSeek release demo. `tests/deepseek_fixture.py` keeps the CLI tests on loopback with a fake key. Live calls through all three natural-language entry points passed. All 24 tests passed on Windows. During test migration, reindentation broke an embedded CLI script; restoring its source layout fixed compilation.

## 2026-12-06 | Unsupported task reporting

- `src/shell_agent/planner.py` supplies an explicit unsupported response example. `tasks.py` separates schema errors from unsupported requests and lists the supported operations. `tests/test_planner.py` covers the two outcomes.
- The original invalid response was unavailable. A live replay of the desktop file-creation request returned unsupported without launching a step. All 23 tests and the targeted planner rerun passed.

## 2026-12-06 | Multi-step CLI acceptance

- `src/shell_agent/tasks.py` sends the listener count with observed results. The process-level HTTP fixture in `tests/test_planner.py` returns an empty snapshot at the collector boundary, verifies the planner receives zero listeners, and checks that the next approved step completes the task. There is no extra prompt for the planning call.
- All 23 tests passed on Windows, covering completion evidence and rejection, invalid proposals, execution failure, timeout and cancellation. The offline direct-command fixture blocks model imports and still passes approval. The updated suite has not yet run in Linux CI.

## 2026-12-06 | Inferred completion criteria

- `src/shell_agent/planner.py` defines structured operation and report criteria. `tasks.py` freezes and displays them before execution, then verifies current-run evidence. `README.md` documents this flow. Criteria are limited to supported local operations and report exports.
- DeepSeek initially returned criteria as text. A full JSON response example fixed the live two-operation check. `tests/test_planner.py` covers report completion and rejects an attempt to drop a required operation. All 23 tests passed.

## 2026-12-06 | Stepwise cancellation acceptance

- `tests/test_planner.py` injects SIGINT after a real child signals readiness. The CLI terminates the child, records cancellation, returns 130, preserves prior results, and skips dependent work. The test injects the interrupt inside the CLI process rather than using a terminal keypress.
- A nested string escape initially broke the child fixture. Using a readiness file and separate output resolved it. All 23 tests passed on Windows.

## 2026-12-06 | Stepwise timeout acceptance

- `tests/test_planner.py` drives the CLI with a scripted planner and a real sleeping child. The runtime timeout terminates the child, returns 124, records the timeout, preserves the first step, and stops before requesting another plan. All 23 tests passed on Windows.

## 2026-12-06 | CLI acceptance and checklist review

- `tests/test_planner.py` sends a schema-invalid reply after a real Git version check. The CLI records planning failure and preserves the completed step in session history. All 22 tests passed.
- `CHECKLIST.md` now separates the multi-step CLI from the desktop milestone and scopes verified Git execution. The timeout and cancellation entries above record subsequent acceptance checks.

## 2026-12-06 | Chat behavior

- `src/shell_agent/chat.py` configures DeepSeek Flash, exposes `/model`, and recovers from invalid replies without retaining stale previews. Live checks confirmed direct answers to greetings and model questions.

## 2026-12-06 | Stepwise planning and verification

- `src/shell_agent/__main__.py`, `planner.py`, and `tasks.py` implement `task --stepwise` and the `--expect-report` and `--expect-output` gates. Report evidence comes from the current run. Output matching uses bounded output from successful steps.
- `tests/test_planner.py` covers approval, result feedback, report publication, completion gates, and stopping after a failed step. A zero exit can verify empty Git status. A Git version check also requires version output.

## 2026-12-05 | Hybrid retrieval

- `src/shell_agent/retrieval.py` builds the CPU BGE index from bundled references. The keyword mode remains the default. `docs/chat-rag-baseline.md` records 7/8 hybrid source hits versus 4/8 for keywords, with the Chinese Git paraphrase still missing.
