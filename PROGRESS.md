# Progress

Current phase: milestones 1–5 are complete within their verified scope. General command execution is next. [CHECKLIST.md](CHECKLIST.md#current-priority) owns the task order and acceptance criteria.

## 2026-12-06 | Execution scope and roadmap review

- Corrected `CHECKLIST.md` and `docs/project-overview.md` after a sample request was mistaken for a feature requirement. The next milestone connects generated and directly entered commands to the same reviewed execution path. Acceptance spans unrelated tasks without adding a handler per task.
- `src/shell_agent/execution.py` already binds reviewed Git commands to an executable, arguments and working directory. General command execution remains pending.

## 2026-12-06 | DeepSeek integration

- At `17de417`, `chat`, `task` and `task --stepwise` require `DEEPSEEK_API_KEY`. Direct command review skips the model. `src/shell_agent/planner.py` and `src/shell_agent/chat.py` share the endpoint and default model.
- Live Windows checks passed for all three natural-language entry points. The Windows suite passed all 24 tests. `tests/deepseek_fixture.py` supplies scripted replies for CI. The live reference workflow and clean-platform release checks remain open.

## 2026-12-06 | Multi-step CLI

- `src/shell_agent/tasks.py` plans from observed results and verifies completion against the initial criteria or explicit expected output or report. `tests/test_planner.py` covers empty listener results, failed steps, invalid replies, timeout and cancellation. Completed steps survive early termination.
- A desktop file-creation request initially produced a generic validation error. At `b018e98`, a live replay reported unsupported scope and launched no step. The original invalid reply was unavailable. Reviewed operations currently cover selected Git commands, local TCP listener snapshots and approved JSON export.

## 2026-12-05 | Hybrid retrieval

- `src/shell_agent/retrieval.py` builds a CPU BGE index from the bundled corpus. Keywords remain the default. `docs/chat-rag-baseline.md` records 7/8 hybrid source hits versus 4/8 for keywords. Both missed the Chinese Git paraphrase.
