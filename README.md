# Shell Agent V2

Shell Agent is a cross-platform agent for local system operations. It is designed for Windows, macOS, and Linux. Users review the exact program, arguments, working directory, and targets before approving execution.

## Project Status

The current version provides a Python package and a CLI entry point. Command execution, approvals, model integration, knowledge retrieval, and the desktop app are planned. The CLI and desktop app will share the same execution and approval logic.

The first planned workflow is to inspect local listening ports and their associated processes, then export a report after the user approves its destination.

See the [project overview](docs/project-overview.md) and [implementation checklist](docs/implementation-checklist.md).

## Quick Start

Requires Python 3.10 or later.

```sh
python -m pip install -e .
python -m shell_agent --help
shell-agent --version
```

## Repository Layout

| Path | Purpose |
| --- | --- |
| `src/shell_agent/` | Python package and CLI entry point |
| `pyproject.toml` | Packaging configuration and CLI registration |
| `archive/v1/` | Local V1 archive ignored by Git |

V2 development takes place on `main`. Migrate reusable V1 code and its relevant tests as each feature is implemented. Local Conda environments and model weights can stay in `.conda/` and `models/`. Git also ignores generated `__pycache__/` and `*.egg-info/` directories.

## V1 Archive

The `v1-archive` branch preserves the V1 source code, thesis, documentation, and commit history. The original local checkout also has an ignored copy in `archive/v1/`.

Use a separate worktree to inspect or run V1.

```sh
git fetch origin
git log origin/v1-archive
git worktree add --detach ../shell-agent-v1 origin/v1-archive
```
