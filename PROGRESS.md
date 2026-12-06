# Progress

Current phase: planning multi-step tasks. See [CHECKLIST.md](CHECKLIST.md) for task status and priority.

## 2026-12-06 | Chat wording

- `src/shell_agent/chat.py` tells the model to answer directly, skip repeated capability reminders, and explain /run when asked about execution. Live DeepSeek checks and three chat tests passed.

## 2026-12-06 | Chat reply recovery

- `src/shell_agent/chat.py` uses a shared DeepSeek model name in requests and the prompt. The local `/model` command reports the configured model. Invalid replies are discarded without closing the session or restoring a stale command preview.
- Updated `README.md` and `tests/test_chat_preview.py`. A live DeepSeek replay of the Chinese prompts passed, as did 22 tests. The original rejected reply was unavailable, so the precise validation failure could not be determined.

## 2026-12-06 | Output completion gate

- `src/shell_agent/__main__.py`, `planner.py`, and `tasks.py` support `--stepwise --expect-output TEXT`. The check uses bounded observed output from successful steps. If a report is also required, both checks must pass.
- Updated `README.md` and `tests/test_planner.py`. The CLI fixture verifies a real match and rejects text appearing only in the planner summary. All 21 tests passed. Completion-path timeout and cancellation coverage remains open.

## 2026-12-06 | Report completion gate

- `src/shell_agent/__main__.py` accepts `--stepwise --expect-report NAME.json`. `planner.py` includes the filename in the request, and `tasks.py` verifies a matching current-run export before accepting completion. `README.md` documents the option. Other completion criteria are pending.
- `tests/test_planner.py` exercises success and missing evidence through the CLI. A report from an earlier run cannot satisfy the gate. All 21 tests passed. The initial source lookup used unsupported PowerShell brace expansion, so the lookup was rerun against the source directory.

## 2026-12-06 | Report evidence check

- Added `has_verified_report` in `src/shell_agent/tasks.py` and five cases in `tests/test_planner.py`. It checks execution evidence for a matching verified export. CLI completion integration is pending. All 21 tests passed.

## 2026-12-06 | Operation verification

- `src/shell_agent/tasks.py` distinguishes empty successful status from missing version output. Listener collection and staged JSON export retain their existing checks. `README.md` documents the criteria. Overall goal verification is pending.
- `tests/test_planner.py` checks that a real Git status failure on step two prevents the next proposed export. The empty-output unit fixture initially returned a nonserializable mock. Supplying a concrete details dictionary fixed it. All 20 tests passed.

## 2026-12-06 | Stepwise feedback

- `src/shell_agent/__main__.py` adds `task --stepwise`. `src/shell_agent/tasks.py` and `planner.py` pass bounded outputs, actual exit codes and verified report filenames between hosted calls. Each action still requires review. A failed or declined step stops the task. Overall goal verification is pending.
- `tests/test_planner.py` verifies the real CLI against a local HTTP provider, including report publication and stopping on decline. 19 tests passed.

## 2026-12-06 | Planner response contract

- `src/shell_agent/planner.py` validates operation, filename and message together. `src/shell_agent/tasks.py` displays clarification without approval and rejects proposed completion without observed evidence. `tests/test_planner.py` covers both cases and invalid payloads. All 19 tests passed.
- Windows used GBK when reading a UTF-8 source file during the edit. Running the edit script in Python UTF-8 mode resolved it.

## 2026-12-05 | Project memory

- Added root `CHECKLIST.md` and `PROGRESS.md`, updated `AGENTS.md`, and redirected links in `README.md`, `docs/project-overview.md`, and `docs/pre-implementation-review.md`. The root checklist owns task status. No runtime changes or implementation errors.

## 2026-12-05 | Hybrid retrieval

- `src/shell_agent/retrieval.py` builds a CPU BGE index from bundled references. `chat.py` and `__main__.py` expose `--hybrid`. `pyproject.toml` declares the extra. Concurrent pip installs caused a Windows file lock. Waiting for the first install resolved it.
- `scripts/compare_chat_rag.py` and `docs/chat-rag-baseline.md` record 7/8 hybrid source hits versus 4/8 for keywords. The Chinese Git paraphrase still misses. First model load adds startup time. The wheel includes the corpus and 17 tests passed.

## Earlier V2 milestones

- CLI conversation, bilingual shell previews, reference retrieval and reviewed Git execution are usable. `chat.py` uses `/run` for the latest preview. `state.py`, `tasks.py` and `execution.py` bind the decision to the reviewed proposal. General shell execution remains preview-only.
