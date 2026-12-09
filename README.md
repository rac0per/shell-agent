# Shell Agent V2

Shell Agent is a Windows and Linux desktop app and CLI for running local tasks from English or Chinese requests. Describe what you want in Chat, review the proposed operation and its permissions, then approve one step at a time. If you already know the command, enter it directly to skip the model and go straight to review.

For example, ask **“Show me which files in TestCleanup are older than 60 days and how much space they use. Leave them in place.”** In the Windows desktop test, the review showed the directory, age filter and two matching paths. After one approval, the app reported 13 bytes. An independent check confirmed that no file had moved.

## Run from source

Use Python 3.10 or later. From the repository root, create a virtual environment and install the desktop extra.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop]"
.\.venv\Scripts\shell-agent.exe desktop
```

**Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[desktop]"
shell-agent desktop
```

Select **DeepSeek key** in the desktop app or set `DEEPSEEK_API_KEY` before launch. Chat and task planning use the DeepSeek API (`deepseek-flash` by default) and can send relevant command output for the next step. Direct commands and built-in file queries work without an API key. Use **Change workspace** to choose the directory you want to inspect. Minimal Linux desktops may also need the [Qt runtime libraries](docs/usage.md#desktop).

For CLI-only use, install with `python -m pip install -e .` in an activated virtual environment. Try one of these from your workspace:

```sh
shell-agent run git status --short
shell-agent files largest . --limit 10
shell-agent chat
shell-agent task --stepwise "List local TCP listeners and save the report to ports.json"
```

## From request to result

- **Ask or act.** Chat streams answers and command previews. When a request needs local operations, **Review plan** opens the task in the same session. The planner proposes structured steps, uses observed results to choose the next step, and can ask for clarification mid-task.
- **Review the scope.** The desktop and CLI share the same execution policy. For a command, the preview identifies the executable or interpreter, its arguments and working directory. Built-in operations can also show exact targets. Changing a reviewed operation requires fresh approval.
- **Check the outcome.** A successful process can report **Executed**. **Files Produced** means the app read back the requested outputs, but some content requirements still lack an independent check. **Completed** indicates that the task met its configured verification criteria. TCP reports and log archives have dedicated checks for their contents and destinations.
- **Return to a session.** SQLite keeps runs, approvals and outcomes tied to their original session and workspace. After an interruption, an uncertain launch is recorded as an unknown outcome. The app does not replay it automatically.

The planner retrieves platform-specific procedures from bundled documentation. When a user names an installed CLI, the agent can request approval to inspect its version and subcommand help before proposing flags. The knowledge base and session history are separate. [Reference coverage](docs/official-reference-coverage.md) · [CLI and desktop guide](docs/usage.md)

## Execution permissions

| Mode | What approval allows |
| --- | --- |
| **Default** | Reviewed Git reads, bounded workspace queries, local listener inspection and controlled report or ZIP publication. Eligible general commands go to the OS sandbox. |
| **Require OS isolation** | An eligible command runs with a read-only workspace, private temporary storage and restricted networking. If the required isolation is unavailable, the app stops before launch. |
| **Use current account permissions** | The approved command can use the account’s files, installed tools and network. For an arbitrary script the full set of affected paths may be unknown. Only the user can select this mode. |

Windows isolation uses the built-in Windows PowerShell in a fresh Windows Sandbox VM. Linux uses Bubblewrap and seccomp. The Windows runner can return one bounded text file through a separate publication approval. [Platform requirements and limits](docs/usage.md#command-sandbox)

## What has been verified

These are development and candidate results from real DeepSeek runs. Each row identifies the build and installation that produced the evidence.

| Environment | Independently checked outcome |
| --- | --- |
| Windows 11, source install, `a75d988` | A standard user merged three Markdown chapters, matched image and label filenames, and previewed a move. All three requests passed on first submission with one approval each. [Windows report](docs/release-acceptance-rc1.md#windows-source-installation-follow-up) |
| Debian, desktop bundle, `49314f2` | Script diagnosis and configuration-key comparison passed. The exported TCP report matched a live listener, and the log ZIP contained exactly the selected files. CSV projection failed before approval. [Candidate report](docs/release-acceptance-rc1.md) |
| Debian, rebuilt bundle, `6eb80af` | The CSV retest passed on first submission. All four columns and three rows matched the source projection, including the missing amount. The input was unchanged. [CSV evidence](docs/evaluation-results/rc2-csv-6eb80af.json) |

Windows Smart App Control blocked a native Python dependency after the source install. The three functional tests ran with that policy off inside the disposable guest. Acceptance of the **signed Windows ZIP under enforced application control** is still open. The 12 reserved release questions also remain untested. [Release checklist](CHECKLIST.md)

## Explore the project

- [Architecture and V1 findings](docs/project-overview.md) — how the planner, policy, executor and session store fit together. V2 runs independently on `main`. The `v1-archive` branch preserves the original project and its history.
- [TCP listener reports](docs/tcp-listener-guide.md) and [time-filtered log archives](docs/log-archive-guide.md) — two complete workflows with approvals and artifact checks.
- [Policy and retrieval benchmark](docs/task-evaluation-report.md) — fixed proposals measure policy decisions, while live trials compare retrieval off, the prior corpus and the expanded corpus.
- [Usage and packaging](docs/usage.md) — CLI options, desktop controls, shell support, standalone builds and Windows signing.
