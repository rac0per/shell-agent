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

## Tested workflows

| Environment | Results |
| --- | --- |
| Windows 11 · source install | A standard user merged Markdown chapters, matched images to labels and previewed a file move. All three passed on first submission with one approval each. [Windows results](docs/release-acceptance-rc1.md#windows-source-installation-follow-up) |
| Debian · desktop bundle | Verified script diagnosis, configuration comparison, TCP report export and log archiving. CSV projection passed on the rebuilt candidate. [Candidate results](docs/release-acceptance-rc1.md) · [CSV retest](docs/evaluation-results/rc2-csv-6eb80af.json) |

Windows functional tests ran with Smart App Control off inside a disposable guest. Signed Windows distribution and release blind testing remain open.
