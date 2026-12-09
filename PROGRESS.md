# Progress

Current phase: reference workflows and planner retrieval are verified. Final release acceptance and portfolio evidence are open.

## 2026-12-09 | README and desktop icon

- Shortened `README.md` and added a white terminal-and-check icon under `src/shell_agent/assets/`. The Qt window loads the PNG and the Windows executable embeds seven ICO sizes. `scripts/build_desktop.py` now uses a clean build because an incremental build retained the previous icon. Verified the wheel, Windows ZIP, EXE resources and 27 desktop tests.

## 2026-12-09 | Project README

- Reworked `README.md` around the first desktop task, CLI entry points, approval modes and build-specific acceptance evidence. Moved detailed command, sandbox and packaging instructions to `docs/usage.md`. Verified the local links and installed CLI help.

## 2026-12-09 | Windows source-install acceptance

- At `a75d988`, a standard user installed the desktop extra from source in a fresh Windows 11 guest. All three Chat cases passed independent first-submission checks with one approval each. `docs/evaluation-results/windows-source-a75d988.json` records the phases, outputs and workspace changes.
- With application control enforced, the editable install succeeded but importing `_pydantic_core` failed. The functional test used the authorized guest-only setting and the guest was destroyed. `CHECKLIST.md` tracks signed-package acceptance separately. Setup is recorded in `docs/release-acceptance-rc1.md`.

## 2026-12-09 | RC1 blocker fixes

- Frozen Linux build `6eb80af` passed desktop case 14 on first submission with real DeepSeek and one approval in clean Debian 12.15. An independent CSV parser matched the four requested columns and every value across three rows, including the single missing amount. The source hash and modification time were unchanged. Windows regressions ran 133 tests with three skips. Evidence: `docs/evaluation-results/rc2-csv-6eb80af.json`.
- `planner.py` treats an empty set of built-in operation checks as absent. Independent output checks still decide whether a file was produced. `tests/test_output_files.py` covers missing and newly written outputs and rejects malformed command proposals.
- `scripts/build_desktop.py` and `scripts/sign_desktop.ps1` add opt-in signing before release archiving. Of the 116 executable, library, extension and script files inspected in the Windows bundle, 111 had valid signatures and five were unsigned. A missing publisher key stops signing. Clean Windows acceptance still requires a trusted signer.

## 2026-12-09 | RC1 clean-environment acceptance

- Frozen desktop packages at `49314f2` are on hold. Windows build 26100 enforced application control against the unsigned executable (events 3077 and 3033). No Windows task started. In clean Debian, diagnosis and key comparison passed. CSV projection failed criteria validation before approval.
- Both Debian reference workflows passed independent artifact checks. `docs/release-acceptance-rc1.md` and `docs/evaluation-results/rc1-49314f2.json` record package hashes, environments, approvals, timing and outcomes. The release holdout is still reserved.

## 2026-12-09 | Evidence-based desktop task results

- `planner.py`, `tasks.py`, `workspace_files.py`, `chat.py` and `desktop.py` separate read steps from goal completion. Paired comparisons bind both inputs to approval. Key-only reads discard values locally. Date filtering returns a byte total. Failure diagnosis consumes observed stderr without launching another command.
- Real DeepSeek desktop trials across Windows and Debian produced all six diagnostic results during repair. Schema/content mismatches, a Windows Python installer alias and initial dry-run routing failures are retained in `docs/evaluation-results/desktop-six-repair.jsonl`. File contents and workspace deltas were independently checked. See `docs/desktop-chat-diagnostics.md`. Release holdout remains pending.

## 2026-12-09 | Six desktop Chat diagnostics and release holdout

- `scripts/desktop_diagnostic_fixtures.py` builds six disposable workspaces. Real DeepSeek and packaged Windows/Debian Qt builds at `52ed4e4` routed 6/6 through Chat. Independent verification passed 0/6. A two-folder comparison showed Completed after one folder read. A raw environment-file preview was declined before any values were exposed.
- `docs/desktop-chat-diagnostics.md` and `docs/evaluation-results/desktop-six.jsonl` record the outcomes, review counts and a Windows test-profile launcher issue. `docs/evaluation-results/release-holdout.md` reserves 12 separate questions for the frozen release.

## 2026-12-09 | Sandbox timing and repeated desktop requests

- `windows_sandbox.py` separates guest PowerShell readiness from the reviewed command timeout. Two original cold runs timed out on a short read. The final three-read comparison took 36.30 s with fresh guests and 22.01 s with a shared test guest. Retain fresh guests for step isolation and post-shutdown publication. Phase timings and experiment scope are in `docs/windows-sandbox-timing.md`.
- `desktop.py` offers exact review for an explicit request to execute a pending preview. `chat.py` routes a new local goal from the current turn. `tasks.py` supplies the original file query to the planner and reuses verified results only within their task. Windows uses metadata-only handles to check file change times before approval.
- Live Chinese and English DeepSeek follow-ups each obtained the correct two log filenames and sizes with one approval. Windows regression ran 129 tests with one platform skip, including real sandbox cancellation and output publication. Debian passed 34 desktop and file tests after installing the README's Qt system libraries.

## 2026-12-09 | Shared output-file verification

- `output_files.py`, `planner.py`, and `tasks.py` fix the print-only false completion. Named tools and ordinary tasks check new or changed workspace files, UTF-8 literals, JSON syntax and inspected tool versions. Format-only evidence yields Files Produced. Standalone general commands without a result check yield Executed. `desktop.py` explains failed checks.
- `tests/test_output_files.py` exercises real Python and Git processes, stale files, missing outputs, wrong content, multiple files and clarification. Windows regression ran 126 tests with three skips. All eight new Windows regressions and 22 focused Debian checks passed after normalizing relative paths.
- Live DeepSeek wrote exactly `ready` into a real Windows fixture. In a separate three-mode named-tool benchmark, prior and expanded retrieval passed. The retrieval-off trial returned an invalid initial plan and reached no approval. `tests/evaluation_cases.json` records the revised expected phases.

## 2026-12-09 | Product readiness audit

- At `f6b1ad5`, a scripted planner proposed printing Python's version for a request to save it to `version.txt`. With three approvals, the real executable exited successfully and `tasks.py` marked the parent complete despite the missing file. `CHECKLIST.md` tracks the missing result check.
- `scripts/evaluate_tasks.py` selects the entry and permission profile from each case. The existing benchmark measures those flows. The checklist now also tracks unseen requests starting in the packaged desktop Chat.

## 2026-12-09 | Workspace switching and readable task results

- `desktop.py` adds Change workspace beside the path. Runs capture the folder at launch. Drafts remain scoped to sessions and folders, and switching invalidates unreviewed chat offers.
- `state.py` identifies task offers in history. `tasks.py` passes trusted file-query results to the desktop table. The raw view still shows the original output and diagnostics.
- Windows and Debian each passed 26 desktop tests. Windows passed 25 planner, state, and workspace-file tests. Both rebuilt archives launched. Live DeepSeek showed the new folder and file table. A repeated approval was declined, and a separate trial misclassified an operation after a command preview. Both are tracked in the checklist.

## 2026-12-09 | Packaged Windows desktop walkthrough

- Opened the packaged executable, selected a temporary fixture workspace and created a session in the UI. A Chinese question returned a chat reply. A second request opened Review plan and completed after one approval for the built-in file query.
- The result listed app.log at 4,096 bytes and worker.log at 1,024 bytes. The larger notes.txt stayed out of the results. All three fixture files remained unchanged.
- The chat row showed Completed while the task still awaited review, and the final file result appeared as raw JSON. Both issues are tracked under desktop usability.

## 2026-12-09 | Start desktop tasks in Chat

- `chat.py` returns an optional task offer for desktop operation requests. Questions stream answers and explicit command requests keep the command preview flow. `state.py` exposes the chat run ID so the action stays tied to the latest turn in its session.
- `desktop.py` opens Task review from the conversation. A fixed Review plan button stays visible below the transcript when it scrolls. Opening it starts the existing stepwise planner, with separate approvals and observed results.
- Windows and Debian each passed 24 desktop tests, and Windows passed 13 chat and state regressions. Both archives launched after extraction. Live DeepSeek in native Windows Qt classified all three request types and verified the two largest matching log files after approval.

## 2026-12-09 | Desktop permission choices

- `desktop.py` groups Default, OS isolation, and current-account access as radio choices. Session drafts store one permission mode per tab. Changing a pending direct command's mode cancels its existing approval. Stepwise review remains independent.
- `desktop_theme.py` styles the group in both themes. Windows and Debian each passed 22 desktop tests. Both archives were rebuilt and launched. Both themes were checked at the minimum window size.

## 2026-12-09 | Standalone desktop and reviewed sandbox output

- `desktop.py` checks isolation before submission and accepts a masked DeepSeek key. Windows uses Credential Manager and Linux keeps the key in memory. `planner.py` accepts an explicit key without changing the process environment.
- `windows_sandbox.py` collects one optional text file after VM shutdown. `tasks.py` binds publication to a second approval and atomically creates a new file. Each Windows command still starts a fresh VM.
- `scripts/build_desktop.py` builds standalone archives. A fresh build environment and hybrid module exclusions kept the Windows bundle from pulling in Torch. Debian X11 verification used the documented Qt libraries. Both extracted archives launched without Python on PATH. Windows passed 111 tests with one Linux-only test skipped, including the real sandbox cases. Debian passed 20 desktop tests.

## 2026-12-09 | Continue tasks after clarification

- `tasks.py` pauses the existing run for the user's answer. `planner.py` carries the answer alongside observed results and completion criteria. Installed-tool tasks retain both probe outputs. Audit events record the pause and response without storing the text.
- `desktop.py` shows the answer field in the originating run. `terminal.py` prompts in place and accepts `/cancel`. The next command uses the same review and execution policy.
- Fifty-two focused Windows tests and twenty-six focused Debian tests passed. A real DeepSeek task asked for a filename in Chinese, resumed under the same run ID, received approval, and verified the expected file output.

## 2026-12-09 | Preserve requested command and file scope

- `chat.py` attaches only existing top-level Windows workspace filenames explicitly named in the question. It corrects a missing literal filename before review. The PowerShell reproduction changed `two words.txt` to `words.txt` in nine old previews. Six new previews retained the literal path.
- `workspace_files.py` and `tasks.py` preserve a positive single extension requirement when the size plan omits its glob. `planner.py` uses a separate final response contract after tool inspection and binds the inspected executable and subcommand locally.
- Fifty-one focused Windows tests passed. The affected live rerun on Windows and Debian passed all 45 trials, including nine verified Windows Sandbox pipelines. The report and per-trial data are linked from `docs/task-evaluation-report.md`.

## 2026-12-09 | Run the policy and live retrieval benchmark

- `scripts/evaluate_tasks.py` ran the pinned commit on native Windows and Debian with Bubblewrap. All 33 valid proposals reached approval without provider calls, and all 16 controls passed. A preliminary Windows sandbox timeout and the Linux outer container mask were resolved for the pinned run.
- The live stage ran 270 trials with DeepSeek Flash. Verified completions were 65/90 without retrieval, 69/90 with the prior corpus, and 71/90 with the expanded corpus. Expanded improved Linux and regressed against prior on Windows.
- `docs/task-evaluation-report.md` links the individual trial records and separates planning, review mismatches, and policy decisions. One equivalent search was verified separately after the gate declined it. The gate now accepts that exact single-file variant. Remaining Windows and tool-help failures are tracked in `CHECKLIST.md`.

## 2026-12-09 | Define golden evaluation tasks

- `tests/evaluation_cases.json` adds 20 expected completions and eight controls with platform, fixture, permission profile, approval sequence, output, and side-effect expectations. `docs/evaluation-tasks.md` explains fixture preparation and pass criteria.
- Verified a selection of golden file and Git results, literal arguments, TCP and ZIP artifacts, and the tool option checks on Windows with fixed inputs. Thirty related regression tests passed. The broader live retrieval comparison remains open.

## 2026-12-09 | Ground tool commands in installed help and official manuals

- `planner.py`, `tasks.py` and `tool_help.py` add reviewed version and help probes for explicitly named tools. The final proposal preserves the executable and inspected subcommand and rejects options absent from the local help. Windows live DeepSeek runs verified the output of Python and the Docker client, including the separate Docker subcommand help approval. The first Docker plan put tool fields at the wrong JSON level. An explicit nested example resolved it.
- `references.json` adds 12 curated sections from official sources. `retrieval.py` shares them across chat and planning and keeps the legacy planner comparison unchanged. Six bilingual coverage cases retrieve the intended official source in both entry points. Two nine-call Windows smoke comparisons covering planning and verified execution are recorded in `docs/official-reference-coverage.md`.
- Linux verification initially omitted the repository guides from the test checkout. The corrected Debian checkout passed all 35 focused tests. Windows passed 100 tests with two platform or opt-in skips after replacing the obsolete test for Chat's retired restricted-only switch.

## 2026-12-09 | Share command review and add directory size

- `chat.py`, `desktop.py` and `__main__.py` send validated Chat argument arrays to the shared review in `tasks.py`. Users select host or mandatory isolation explicitly. Old transcript previews remain readable.
- `planner.py` declares execution target scope and `tasks.py` stops the host temporary-directory case before sandbox approval. `workspace_files.py` adds recursive logical byte totals for reviewed workspace directories, with link exclusion and an entry bound.
- Windows approval and scope regressions passed. The combined run exposed two test-only SQLite cleanup errors, corrected by closing connections before removing their temporary directories. The affected tests passed on rerun.

## 2026-12-09 | Style desktop with light and dark themes

- `desktop_theme.py` defines the Fluent-inspired palettes and widget styles. `desktop.py` adds a header theme switch, uses the system color preference on first launch, and saves the chosen theme in `desktop.ini` alongside the local state database. Chat code blocks, permission notices, dialogs, and disabled states use the active theme.
- All 28 focused desktop, state, and chat-preview tests passed on both Windows and Debian. The theme regression checks a pending review, an unsent draft and a recreated window. Native Windows captures verified the chat, tasks, approval pane and rename dialog in both themes.

## 2026-12-09 | Explain desktop task failures

- `desktop.py` shows failure reasons above the output and leaves approval JSON in the review view. `tasks.py` saves verification failure reasons and the missing operation categories without storing expected text or filenames.
- All 36 focused Windows desktop, state, chat-preview, and planner tests passed. The regression covers a successful command followed by failed task verification and reopening the failed result from saved history.

## 2026-12-09 | Refresh active desktop run phases

- `desktop.py` checks persisted phases during quiet periods, and `state.py` exposes a lightweight phase query for the active task and its steps. The review panel keeps the selected row and reflects running or cancelling without waiting for process output.
- The reported run's audit showed approval and a successful command exit, followed by failed task verification. The isolated command inspected the guest temporary directory, while the task required host file evidence. The scope mismatch is tracked in `CHECKLIST.md`.
- All 26 Windows desktop, state, and chat-preview tests passed, including a command held in execution with no output.

## 2026-12-09 | Surface pending step approvals

- `desktop.py` shows **Awaiting Approval** on the parent task and offers **Review pending step** from its overview. The decision controls only become available on the matching step. The overview omits the pending step's raw proposal while it is awaiting review.
- All 17 Windows desktop and chat-preview tests passed. The stepwise regression verifies navigation from the task overview, exact step review, approval, and decline.

## 2026-12-09 | Rename desktop sessions

- `desktop.py` adds **Rename session** to the session menu. `state.py` saves the title and clears the pending automatic title in one transaction, keeping the session ID and its history.
- All 25 Windows desktop, state, and chat-preview tests passed. The desktop regression covers cancellation, empty input, Chinese titles, and a late model reply. The Qt dialog smoke verified prefilling and saving a title.

## 2026-12-09 | Wrap long desktop chat commands

- `desktop.py` preserves whitespace in command previews while allowing visual wrapping at the transcript width. Long tokens wrap inside the panel and the original command remains available for selection and review.
- All 16 Windows desktop and chat-preview tests passed, including a long token, repeated spaces, and shell punctuation at the desktop minimum width.

## 2026-12-09 | Remove finished desktop runs

- `desktop.py` adds **Remove run** for finished runs. `state.py` persists removal of the parent and all its steps from the desktop list while retaining the audit events and chat transcript.
- `tests/test_desktop.py` verifies active-run protection, confirmation, persistence, and audit retention. All 31 Windows desktop, state, audit, and CLI tests passed after clearing an incomplete inherited Git configuration from the test process.

## 2026-12-09 | Identify desktop runs in history

- `desktop.py` uses saved chat questions, planned operations and executable names for history rows. `state.py` and `chat.py` link new desktop chat turns to their run IDs. Older rows without identifying data show the recorded time. `tasks.py` records the executable basename on policy rejection and keeps arguments out of the audit.
- The Windows suite passed with 86 tests and two skips (Linux isolation and the opt-in Windows Sandbox test). The desktop tests cover session migration and history rendering without in-memory labels.

## 2026-12-09 | Explain restricted command rejections

- `desktop.py` shows why a command was blocked and whether it started, using the saved rejection reason in run history. The CLI and execution policy keep their existing behavior.
- All 14 focused Windows desktop and CLI chat-preview tests passed. The rejection test covers disabled approval, absence of a launch event, and rendering from saved history.

## 2026-12-09 | Remove the default session

- `state.py` supports an empty session list and creates an unnamed session when work starts. The one-time migration removes the old empty placeholder and retains existing history under `Previous session`. `desktop.py` and the CLI handle an empty list, including after deleting the last session.
- Tests cover a fresh desktop, first command submission, last-session deletion and preservation of old chat and run records.
- All 27 focused Windows tests passed. The CLI fixture rerun excluded incomplete Git command-line configuration injected into the local test environment.

## 2026-12-09 | Blank desktop command drafts

- `desktop.py` opens the command field empty and uses a neutral placeholder. The desktop tests verify that new sessions start blank and each existing session restores its own draft. All nine Windows desktop tests passed.

## 2026-12-09 | Desktop approval panel readability

- `desktop.py` separates permissions from executable details and renders one argument per line. Paths remain readable, unknown targets have a plain-language label, and the approval view uses the output space until the decision. The history column keeps more width for the operation name.
- All nine Windows desktop tests passed. A native Windows panel capture verified the revised layout and a literal-argument check covered consecutive spaces, empty arguments, and control characters.

## 2026-12-09 | Windows CI log change detection

- [CLI #10](https://github.com/rac0per/shell-agent/actions/runs/48126283509) failed only on Windows when a fixture rewrote a log at the same size and restored its modification time. Python 3.10 returned the same creation time from `st_ctime_ns`. `log_archive.py` now reads native `ChangeTime` from the file handle. `workspace_files.py` uses it for change detection during reads.
- Reproduced the old failure on Windows Python 3.10.21 and verified the corrected test and nine targeted archive and workspace file tests. Five Debian archive tests passed. Hosted verification is pending push.

## 2026-12-09 | Desktop command entry

- `desktop.py` replaces the executable and JSON fields with a single command line. `command_input.py` preserves quoted arguments and Windows path separators, and requires an explicit shell for pipe or redirection syntax.
- A real `git status --short` run reached exact-argument review and completed in the Windows desktop. All 13 Windows desktop and parser tests passed. Debian passed all four parser tests.

## 2026-12-09 | Native command output decoding

- `output.py` decodes UTF-8 and UTF-16, including BOM-less WSL help. `desktop.py` decodes stdout and stderr separately. `tasks.py` uses the same decoder for bounded step evidence. The CLI retains raw output bytes.
- The Windows desktop displayed the actual Chinese `wsl.exe --help` output without embedded NULs or replacement characters. The native exit code was preserved. All 17 focused decoding, desktop and host-execution tests passed.

## 2026-12-09 | Session drafts and run labels

- `desktop.py` keeps chat, task and command drafts per session in memory. Draft restoration blocks edit signals so a pending command stays with its originating session. The run panel identifies the selected record and binds review controls to the pending step.
- `state.py` persists a run type. The desktop derives operation labels from the existing redacted audit, including older records with no stored type. Task-level live output stays on the parent row.
- Eight desktop tests passed on Windows and Debian, including draft switching during a pending approval. Windows regression passed 75 tests with two skips.

## 2026-12-09 | Named output checks for paraphrased tasks

- `artifacts.py` adds a named TCP report and log ZIP check independent of imperative clause parsing. Existing completion checks require evidence for both outputs, while obvious input filenames remain outside the output contract.
- Reproduced success after one artifact with the audited “I need … plus …” request. `tests/test_multi_artifact_task.py` now verifies both successful continuation and refusal of premature completion. A real DeepSeek run with a synthetic listener snapshot produced and verified both files for that request.
- Windows regression passed 74 tests with two skips. All eight targeted multi-artifact tests passed on Windows and Debian.

## 2026-12-09 | Automatic session titles

- `desktop.py` opens a new chat immediately. `state.py` retains the first message of unnamed sessions, and `chat.py` asks DeepSeek for a title in the same reply. The title persists once per session, and the sidebar refresh preserves the selected session. The CLI accepts an optional explicit title.
- A live Windows DeepSeek response named a new Chinese conversation. Qt regression checks that switching away before completion updates the originating session.
- Windows regression passed 71 tests with two skips. The focused tests also verified that retries keep the first message and later replies cannot rename the session.

## 2026-12-09 | Streaming desktop conversation

- `desktop.py` shows sent messages immediately in the transcript and applies incremental reply text to the originating session. `chat.py` streams DeepSeek JSON, displays only decoded explanation text, and saves history or exposes command review after a complete, validated reply. Partial decoding uses Pydantic 2.10 or later.
- Qt tests cover partial text before completion, session switching, and incomplete replies. A live Chinese DeepSeek request streamed in the Windows desktop transcript before the final response.
- Windows regression passed 70 tests with two skips. Debian passed all six desktop tests with Pydantic 2.10.6.

## 2026-12-08 | Default command isolation

- `tasks.py` keeps the restricted policy for eligible reads. General structured commands use the platform sandbox after review. Missing isolation or guest executables stop before approval. Explicit denials remain final in default mode, and host access is still user-selected. Chat's free-form preview uses the restricted parser and review path.
- Windows Sandbox passed a real default PowerShell read, isolation checks and cancellation. A live DeepSeek task also ran an approved PowerShell read in the guest. On Debian, the standard container masked the user namespace sysctl. Running the fixture in a container that allows that namespace setup verified real default execution as UID 65534.
- The prior invalid CLI fixture used an extra Git argument that Git accepts inside the sandbox. Replaced it with an empty command to verify genuine invalid input.
- Final regression passed 68 tests on Windows with two skips and 64 on Debian with six skips. The Windows live sandbox test passed separately.

## 2026-12-08 | Reviewed workspace file queries

- `workspace_files.py` adds bounded nonrecursive listing, size ranking, UTF-8 tailing and literal search. `tasks.py` uses the shared approval and rechecks the selected targets before reading. `planner.py` and the provider-free `shell-agent files` entry both route to it. Desktop tasks use the same review.
- Windows CLI and Qt fixtures verified approval, declines, changed targets and link/path scope. A live Chinese DeepSeek request ranked two fixture files and returned the approved largest file. General sandbox routing remains separate.
- Windows regression passed 64 tests with two skips, and the desktop preview test passed after showing exact query arguments. Debian passed all four installed-package workspace file tests.
## 2026-12-08 | Product scope audit

- The current Windows checkout passed 14 focused retrieval, archive, and multi-artifact tests. A separate scripted run phrased the same two outputs as “I need … plus …” and returned exit 0 after writing only the JSON. The completion gate recognized no requirements for that phrasing. Added the reproduction to the release checklist.

## 2026-12-08 | Multi-artifact completion gate

- `artifacts.py` recognizes affirmative output requests for built-in reports and archives. `tasks.py` retains the resulting requirements independently of planner criteria and checks current-run publication evidence and file presence before success. `planner.py` receives the requirements at each step.
- `tests/test_multi_artifact_task.py` reproduced success after one artifact, then verified both files, reverse order, unnamed outputs, wrong filenames, pre-existing files, and removal before completion. A live DeepSeek follow-up verified 18/18 workflow runs, including both multi-artifact cases in all three RAG modes.
- Windows regression passed 59 tests with two skips. All six targeted multi-artifact tests passed on Windows and Debian.

## 2026-12-08 | Step-aware planner retrieval

- `retrieval.py`, `planner.py`, and `tasks.py` use the objective and current run's pending operations to rank complete planning sections. Source paths appear in task output. A failed rebuild leaves the active in-memory index intact, as verified in `tests/test_retrieval.py`.
- `scripts/compare_workflow_rag.py` measured 54 live DeepSeek tasks with artifact checks. Verified completions were 16/18 off, 18/18 with the previous retrieval and 18/18 with section-based retrieval. Category hints improved first-place matches from 6/8 to 7/8. See `docs/workflow-rag-comparison.md` for protocol and latency.
- The exploratory full-guide prompt produced two failures. Dedicated planning sections and clearer multi-step instructions resolved both in the final comparison. Two runs with retrieval off reported success despite missing an artifact.
- Full regression passed 53 tests on Windows with two skips and 49 on Debian with six skips. Five focused Windows tests passed after simplifying the diagnostics callback.

## 2026-12-08 | Planner contract and reference evidence

- `planner.py` generates the prompt schema from `TaskPlan`. `references.json` retains workflow examples and result interpretation. `tasks.py` checks the current step's snapshot or exact artifact even without task-level criteria and asks the planner to continue from verified evidence.
- An initial live reply omitted the completion message. Added a field description and completion example, then verified a TCP export with a simulated snapshot and a real ZIP of a fixture log using live DeepSeek.
- The revised comparison scored 24/24 with retrieval off and 24/24 with it on. Windows regression passed 51 tests with two skips. Both targeted HTTP tests also passed after the completion prompt adjustment.

## 2026-12-08 | Reference guides and planner retrieval

- Added English TCP and log archive guides under `docs/`. `references.json` packages one planner note per workflow. `retrieval.py` limits those notes to task planning, and `planner.py` sends matching notes and sources with the request.
- `scripts/compare_planner_rag.py` and `docs/planner-rag-baseline.md` record 48 live DeepSeek calls on eight cases. Fully correct first proposals rose from 19/24 to 23/24. Both arms scored 24/24 on operation and parameters, and all misses omitted inferred completion criteria. One English archive trial regressed.
- Windows regression passed 51 tests with two skips. The HTTP fixtures verified reference injection and the retrieval-off comparison without live credentials.

## 2026-12-08 | Local log archive workflow

- `planner.py`, `tasks.py`, and `log_archive.py` add a reviewed ZIP of regular `.log` files directly in the workspace, using an inclusive UTC file modification window. One approval binds the source selection and destination. The executor verifies ZIP entries and CRCs before publishing without overwriting or removing files.
- `tests/test_log_archive.py` covers boundaries, empty selection, conflicts, source changes, cancellation, and an instruction-like upload line that stays in the ZIP. Windows path and handle statistics reported different change times after hard-link removal. Workspace selection now uses handle change time on Windows.
- A live Windows DeepSeek task in Chinese produced a verified 24-hour archive. The scripted CLI fixture and outbound-connection guard verify the log text stays local.
- Windows regression passed 50 tests with two skips, and the final five archive tests passed separately. Debian 12 (UID 65534) passed 47 tests with six skips, including all five archive tests. Explicitly installing `httpx` in the container resolved the initial fixture import error.

## 2026-12-08 | TCP report acceptance

- `tests/test_listeners.py` verifies live IPv4 and IPv6 loopback listeners, UTC timestamps and exact JSON export under a Windows non-admin account and Debian UID 65534. Missing PID and denied process-name lookup use real endpoint records with deterministic metadata faults.
- `listeners.py` and `tasks.py` record a pre-publication Ctrl+C as a cancelled export with exit 130. The staged file is removed and the target stays absent. A separate fixture interrupts immediately after the hard link and verifies that the complete published report remains. These tests cover handled interrupts. Forced process termination can leave a staging file.
- All six listener tests passed on both platforms. Full regression passed 46 tests on Windows and 42 on Debian. The remaining cases were skipped for platform or optional dependencies.

## 2026-12-08 | Windows sandbox CI fixture

- GitHub Actions CLI #7 failed in the hard-link snapshot fixture. A Windows 8.3 path reproduced the rejection locally even though the directory handles had the same identity. The fixture now resolves its workspace like `State.start` does. The production directory identity check remains intact.

## 2026-12-08 | Windows command isolation

- Windows Sandbox was enabled and the updated client provided `wsb.exe`. `windows_sandbox.py` uses one VM per approved command, with networking and redirection disabled. It stages a read-only project copy, skips reparse points and hard-linked files, and exposes a separate result directory.
- `windows_runner.ps1` runs the approved Windows PowerShell arguments in the guest and returns bounded stdout, stderr and exit status. `execution.py`, `tasks.py`, and `planner.py` route the selected isolation mode through the existing CLI and Qt review flow.
- A real Windows guest read the project copy, wrote private temporary data, failed to modify the read-only project, saw no outside fixture, and could not connect to the host test endpoint. Both output streams and exit code 7 returned. The active guest cancellation test stopped the VM and removed its exchange directory. The Qt approval smoke test and wheel package check passed. Windows regression passed 44 tests, with the two platform-specific live cases run separately or skipped in the default suite.
- Debian regression passed 41 tests, including the live Bubblewrap fixture. Five Windows or optional desktop cases were skipped in that container.

## 2026-12-08 | Linux command isolation

- `sandbox.py` uses Bubblewrap with a pinned read-only project and runtime, private writable `/tmp`, Linux namespaces, and a libseccomp filter that denies socket creation. CLI and Qt share the optional profile. Capability checks fail closed. The isolated task planner knows the workspace path and restrictions.
- `tests/test_sandbox.py` launched accepted commands on Debian 12 as UID 65534. It verified project reads, temporary writes, blocked project and external hard-link writes, blocked TCP and Unix sockets, closed inherited descriptors, declined approval and directory replacement. A loopback DeepSeek fixture also exercised natural-language routing.
- The standard Docker container exposes a read-only user namespace sysctl, so the actual confinement tests ran in a separate container with namespace setup enabled. This Windows host has Windows Sandbox disabled. Shell Agent has no native Windows sandbox backend and continues to stop before launch there.
- Windows and normal Debian regression runs each passed 42 tests and skipped the real sandbox fixture. The fixture passed separately on the sandbox-capable Debian container, along with a Qt approval and execution smoke test. Windows and the constrained Linux container both reported unavailable isolation before running the requested command.

## 2026-12-08 | Desktop wheel acceptance

- Installed the built `2.0.0.dev0` wheel with its desktop extra in a new Windows Python 3.13 virtual environment and a clean Debian 12 Python 3.11 container as a standard user. Package version and all three Qt desktop tests passed in both environments. Debian used Xvfb with the XCB plugin. Retrying the Debian package mirror over HTTPS resolved an HTTP download timeout.

## 2026-12-08 | Session dialog contrast

- `desktop.py` sets the background and label color for session confirmation and name-entry dialogs. Dark mode previously supplied a dark dialog background beneath the app's dark text.
- Verified the Windows confirmation with a dark Qt palette. All three desktop tests passed.

## 2026-12-08 | Session menu contrast

- `desktop.py` gives the session popup explicit background, text and selection colors. The popup previously combined the operating system's dark menu background with the application's dark text.
- Verified the rendered Windows popup in normal and selected states. All three desktop tests passed.

## 2026-12-08 | Qt desktop and reviewed tasks

- `desktop.py` replaces Tkinter with Qt Widgets and adds natural-language tasks, step history, expected output and report checks, plus session clearing and deletion. `tasks.py` carries desktop cancellation through planning and command execution. The `desktop` extra packages the UI dependency.
- `tests/test_desktop.py` covers chat, stale review after edits, step approval and decline, cancellation across sessions, and session history controls. A live DeepSeek Windows run completed Git version and status with two approved steps. Debian needed the Qt X11 libraries listed in the README. The Windows and Debian desktop tests passed.
- Windows and Debian 12 each passed 42 regression tests. Debian was tested with the installed desktop extra and Xvfb. The Actions matrix installs the desktop extra for future runs.

## 2026-12-07 | Desktop conversation

- `desktop.py` adds a Chat tab with per-session transcripts and a button that sends a generated preview to the existing restricted command review. `chat.py` and `state.py` share message assembly, default retrieval and SQLite history between CLI and desktop.
- A live DeepSeek test on Windows confirmed a Chinese follow-up could recall its previous turn. The desktop regression covers separate session histories and confirms that a generated Git preview launches only after explicit review and approval.
- Full regression passed on Windows and Debian 12 under Xvfb with 40 tests per platform.

## 2026-12-07 | Desktop direct-command review

- `src/shell_agent/desktop.py` adds a Tkinter window for session selection, reviewed direct commands and run results. The worker uses the shared audit and execution path. Editing an unconfirmed proposal cancels it, and cancellation follows the original run across session switches.
- `__main__.py` exposes `shell-agent desktop` and adds the target platform to CLI run headers. `tests/test_desktop.py` exercises the real window and subprocesses on Windows and Debian 12 under Xvfb. Both environments were tested with an installed wheel.
- Full regression passed on Windows and Debian 12 with 40 tests per platform.

## 2026-12-07 | Hosted CLI failure and checklist audit

- GitHub Actions CLI #4 passed on Ubuntu. Windows timed out in the PowerShell write fixture and returned the short-path spelling of the correct working directory. `tests/test_host_execution.py` uses a direct file write in the approved script. `tests/test_state.py` compares directory identity.
- `CHECKLIST.md` records the hosted matrix verification separately from local regression results. It distinguishes unavailable-isolation rejection from a real sandbox, and marks existing CLI and report behavior separately from their unverified acceptance cases.
- GitHub Actions CLI #5 passed on Windows and Ubuntu for `e3111d4`.

## 2026-12-07 | Execution audit and target checks

- `src/shell_agent/state.py` persists revision-bound approval digests, redacted decision metadata and task/step identity. Exact command arguments and process output remain available for live review and verification. Existing raw SQLite data is hidden in history and retained until the user clears that session.
- `execution.py`, `tasks.py` and `terminal.py` distinguish unsupported, invalid, denied, declined and pre-launch cancellation. Built-in and command reviews display their effects and destinations. `listeners.py` pins the approved directory during publication. Windows holds directory handles; Linux uses an open directory descriptor.
- `tests/test_audit.py`: 0 false denials among 3 supported fixtures on each platform (Git version, Git status, host computation). Declined and stale approvals did not launch; mandatory isolation produced no outside write or loopback connection. Target replacement and collision preserved the outside fixture. Dummy credentials were absent from new pending, approved and declined SQLite records. Final full regression: Windows 39/39 and Debian 12 (UID 65534) 39/39. The listener CLI test now selects the snapshot JSON separately from the new approval preview. These checks cover fail-closed behavior. Host mode runs with account permissions.

## 2026-12-07 | Next milestone plan

- Updated `CHECKLIST.md` after reviewing `src/shell_agent/state.py`, `tasks.py` and `execution.py`. Pending and decided approvals currently persist the serialized command, and run history persists process output. The first implementation task separates live review data from durable audit records while preserving exact approval binding and stepwise feedback.

## 2026-12-07 | Cross-platform reviewed execution

- `src/shell_agent/__main__.py`, `planner.py`, `tasks.py` and `execution.py` implement explicit per-invocation host access, exact argument review and bounded process results. Requests requiring unavailable isolation stop before command launch. Windows batch entry points are unsupported.
- `tests/test_host_execution.py` exercises native programs, independent shell scripts, decline, literal arguments, timeout with a child, output truncation and planner permissions. The subprocess fixtures in `tests/test_planner.py` and `tests/test_state.py` now inject cancellation at the output-read boundary. An intermediate run loaded the old fixture signature; the updated fixture forwards the policy keyword.
- Windows PowerShell 5.1 and Debian 12 Bash 5.2 completed the shell workflow. Live DeepSeek on Windows proposed Python version inspection; approval was restricted to the expected executable and exact arguments. The process returned Python 3.13.15 and exit code 0. Final full suite: 34/34 on Windows and 34/34 on Debian 12 as UID 65534 in Docker.

## 2026-12-06 | Review identity

- `src/shell_agent/state.py` binds each review to its originating run, session and a fresh revision. Re-review replaces the pending approval atomically, including when an edit restores the original arguments.
- `tests/test_state.py` covers identical proposals in separate sessions, edited and reverted proposals, duplicate decisions, and the number of recorded launches. Previously identical serialized commands from different reviews were interchangeable.
- All 28 tests passed on Windows. A real child received exact Unicode, quoted and empty arguments, the reviewed working directory and EOF on stdin. It returned exit code 7 and could not see the dummy provider key. Linux verification remains pending.

## 2026-12-06 | Shared command proposals

- `src/shell_agent/planner.py` accepts a command as an executable and literal argument list. `tasks.py` routes it through the same `execution.py` policy as direct CLI input. Unsupported commands display their requested specification and stop before approval.
- `tests/test_planner.py` exercises both CLI entries and counts provider requests. Live DeepSeek proposed Python version inspection and a Git status query with both requested options on Windows. One initial Git reply failed schema validation. After clarifying the two Git proposal forms, the live CLI showed the expected arguments and honored the decline.

- Windows regression run: 24 passed, one existing stepwise CLI subprocess exceeded its 30-second test deadline. The failing test passed on its own without a timeout change. The new shared-review test also passed separately.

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
