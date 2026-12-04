# Shell Agent V2

Shell Agent is a cross-platform agent for local system operations. It is designed for Windows, macOS, and Linux. Users review the exact program, arguments, working directory, and targets before approving execution.

## Project Status

The CLI supports one directly approved external command (`git --version`), local TCP listener inspection and JSON export. English and Chinese task requests can use the offline demo or DeepSeek for free-form planning. General shell execution, OS sandboxing, and the desktop app are planned.

Listener collection runs locally with the current account. Collection and export have separate prompts. Missing process metadata and known visibility limits are recorded in the snapshot.

See the [project overview](docs/project-overview.md) and [implementation checklist](docs/implementation-checklist.md).

## Quick Start

Requires Python 3.10 or later.

```sh
python -m pip install -e .
python -m shell_agent --help
shell-agent --version
shell-agent run git --version
shell-agent task "show git version"
shell-agent task "list local TCP listeners and save to report.json"
shell-agent listeners --export report.json
```

The offline demo accepts fixed English and Chinese phrases. For free-form requests, set `DEEPSEEK_API_KEY` in the environment and run `shell-agent task "your request"`. The default hosted model is `deepseek-flash` in non-thinking mode. With no key or model override the offline demo is used. Explicit OpenAI model overrides still use `OPENAI_API_KEY`. The model receives the request and selects a supported operation. The local application validates the proposal and asks for approval. Direct commands skip the planner. Report exports accept a new JSON filename in the current directory. Publication requires a filesystem supporting hard links and preserves existing files. The audit log records decisions and outcomes in the user state directory without retaining listener rows.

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
