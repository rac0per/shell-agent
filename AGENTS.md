# Project Instructions

Use English for all V2 project content, including code identifiers, comments, documentation, user-facing text, model prompts, test descriptions, and commit messages. Preserve multilingual input and fixtures when they are needed to test application behavior.

Use `main` as the V2 development branch. Preserve V1 archival material in `archive/v1/` and on `v1-archive` in its original language.

Group related changes into a coherent, verified milestone before committing. Use concise English commit messages.

## Project map

- V2 targets Windows and Linux and runs on Python 3.10+. The CLI enters through `src/shell_agent/__main__.py`. Run `python -m unittest discover -s tests -q` from the project environment.
- `chat.py` handles conversation and previews. All natural-language entry points use DeepSeek and require `DEEPSEEK_API_KEY`. Automated tests use scripted responses. `state.py` stores session state in SQLite. `tasks.py` and `execution.py` govern reviewed execution.
- `retrieval.py` reads the bundled `references.json`. Keyword retrieval is the default. The hybrid extra builds a local embedding index from the same corpus. V2 runs independently of the V1 archive.
- `README.md` covers installation and usage. `docs/project-overview.md` records the product scope and architecture.
- `desktop.py` uses Qt Widgets through the optional `desktop` dependency group and shares the CLI execution engine.

Host execution requires an explicit user-selected CLI mode and a separate confirmation for every command. The planner cannot grant host privileges. A request that requires unavailable OS isolation stops before execution.

## Project memory protocol

1. At the start of every response or execution for this project, read root `CHECKLIST.md` and `PROGRESS.md` in full before analysis, edits or other commands. Use the first unchecked checklist item as the highest pending priority, subject to the user's current request.
2. After each completed atomic step or modification, synchronize the checklist and progress log on disk before reporting the result. Verify a task before checking it off. Add concrete new prerequisites as unchecked items. `CHECKLIST.md` is the authoritative task status.
3. Keep `PROGRESS.md` short and newest first. Record changed paths, key decisions or interface contracts, and actual errors with their resolutions. For read-only work, retain the existing status and note only durable findings. Update `AGENTS.md` only for new permanent rules, stack changes or constraints.
4. After context compaction, stop and reread `AGENTS.md`, `PROGRESS.md` and `CHECKLIST.md` in full. Briefly confirm the recovered state to the user before continuing.
