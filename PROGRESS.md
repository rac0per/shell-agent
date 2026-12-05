# Progress

Current phase: planning multi-step tasks. See [CHECKLIST.md](CHECKLIST.md) for task status and priority.

## 2026-12-05 | Project memory

- Added root `CHECKLIST.md` and `PROGRESS.md`, updated `AGENTS.md`, and redirected links in `README.md`, `docs/project-overview.md`, and `docs/pre-implementation-review.md`. The root checklist owns task status. No runtime changes or implementation errors.

## 2026-12-05 | Hybrid retrieval

- `src/shell_agent/retrieval.py` builds a CPU BGE index from bundled references. `chat.py` and `__main__.py` expose `--hybrid`. `pyproject.toml` declares the extra. Concurrent pip installs caused a Windows file lock. Waiting for the first install resolved it.
- `scripts/compare_chat_rag.py` and `docs/chat-rag-baseline.md` record 7/8 hybrid source hits versus 4/8 for keywords. The Chinese Git paraphrase still misses. First model load adds startup time. The wheel includes the corpus and 17 tests passed.

## Earlier V2 milestones

- CLI conversation, bilingual shell previews, reference retrieval and reviewed Git execution are usable. `chat.py` uses `/run` for the latest preview. `state.py`, `tasks.py` and `execution.py` bind the decision to the reviewed proposal. General shell execution remains preview-only.
