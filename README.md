<p align="center"><img src="src/shell_agent/assets/shell-agent.png" width="88" height="88" alt="Shell Agent icon"></p>

<h1 align="center">Shell Agent</h1>
<p align="center">A desktop app and CLI for reviewed command execution on Windows and Linux.</p>
<p align="center"><a href="docs/usage.md">User guide</a> · <a href="docs/project-overview.md">Architecture</a> · <a href="CHECKLIST.md">Roadmap</a></p>

## Try it

**“Which files in this folder are older than 60 days, and how much space do they use?”**

Ask in English or Chinese, then open **Review plan** to see the directory and filter. Approve the read once to get the filenames and total size. You can also enter a command directly, such as `git status --short`, to skip the model and go straight to review.

For a first write, put a UTF-8 CSV in the workspace and ask **“Read orders.csv, keep the value and id columns in that order, and save to summary.csv.”** Review the source and columns, then review the staged file before publishing it. Default mode can also fetch one explicitly named public HTTPS text resource. [Supported file workflows](docs/usage.md#reviewed-workspace-files)

## Install from source

From the repository root, use Python 3.10 or later.

**Windows · PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop]"
.\.venv\Scripts\shell-agent.exe desktop
```

**Linux**

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[desktop]"
shell-agent desktop
```

Choose **Change workspace** to select a folder. For chat and planning, enter your key under **DeepSeek key** or set `DEEPSEEK_API_KEY`. Planning can send relevant command output to DeepSeek. Direct commands work without a key.

## How execution works

Each step shows its operation, working directory and known targets before approval. Default mode handles bounded workspace queries and sends eligible general commands to OS isolation. Running with your account’s file and network access requires your explicit selection. The result shows what ran and which output checks passed. [Permissions and platform limits](docs/usage.md#command-sandbox)

## Release status

The December 12 candidate is available for hands-on evaluation. Its reviewed CSV workflow passed with real DeepSeek in the CLI and desktop app on both platforms. The two desktop holdouts each scored **0/12** on first submission in default mode. The app still struggles with unfamiliar multi-file tasks, and the Windows holdout also encountered a test-environment limitation. [Release results and raw records](docs/release-dec12.md)

To try the desktop bundle, extract the entire archive and launch `ShellAgent` from its folder. The Windows candidate is unsigned. Enforced Smart App Control blocked it on a clean Windows 11 guest. [Installation and platform requirements](docs/usage.md#desktop) · [Five-minute acceptance walkthrough](docs/usage.md#five-minute-desktop-acceptance)
