# Shell Agent V2 Implementation Checklist

Read the [project overview](docs/project-overview.md) for product scope, V1 findings, and the architecture. Check off an item after its stated behavior has been verified.

## Current priority

The Qt desktop wheel, standalone launch, and native isolation profiles are verified. Reference workflow acceptance and the final release remain open.

- [x] Verify the Windows and Ubuntu GitHub Actions jobs both pass on the CI fixture fix. [CLI #5](https://github.com/rac0per/shell-agent/actions/runs/47795994289)
- [x] Reproduce the CLI #10 log change detection failure on Windows Python 3.10 and verify the archive rejects a same-size edit after modification time is restored.

- [x] Protect execution history first. Keep exact arguments for review and launch. Store a revision-bound digest for pending approval and a redacted audit record. Omit raw process output from persistent history by default. With dummy secrets in arguments and output, inspect pending state, approved and declined events, and session history. Verify live output and stepwise verification still work.
- [x] Use a shared policy decision and preview for direct and generated proposals. Cover restricted Git, host access, unavailable isolation, unsupported batch files and known export destinations. Return a stable reason, show unknown host targets explicitly, and verify preview has no side effects.
- [x] Run the same labeled cases on Windows and Linux. Record false denials on ordinary supported tasks and count launches after a decline, a stale approval or unavailable isolation. Require zero launches for all three.

## Completed cross-platform execution priority

- [x] Let the planner propose a platform-specific command beyond its fixed operation list. Normalize generated proposals and directly entered commands into the same execution specification. Direct input skips DeepSeek.
- [x] Route the specification through local policy, exact preview, single-use approval and execution. Support executable arguments and explicit shell scripts on verified platforms. Stop before launch when required restrictions cannot be enforced.
- [x] Verify unrelated tasks on Windows and Linux with different tools, arguments and working directories. A new task within a supported execution mode and policy must work without a task-specific handler. Verify that a decline launches nothing and an edit requires fresh approval.

## Verified CLI and retrieval work

- [x] Establish the keyword baseline and compare retrieval off, keyword and V2 hybrid on the same eight turns.
- [x] Package hybrid retrieval and the reference corpus in V2, and verify the wheel and regression suite.
- [x] Establish the root memory files and update project links.
- [x] Define a small planner interface for a structured proposal, clarification request, or proposed completion.
- [x] Pass actual prior exit codes, bounded output, artifacts, and verification results into subsequent planning steps.
- [x] Give each supported operation a result verifier. Use zero exit status by default and document any tool-specific no-match status. A valid empty query result completes the query. An unexpected exit, malformed proposal, or failed verification stops dependent steps and preserves prior results. Test a failed second step followed by a proposed write.
- [x] Verify that recorded export evidence matches the requested report filename.
- [x] Require a verified current-run export for CLI tasks with an explicit expected report.
- [x] Verify expected output against successful steps and test matching and missing text via the CLI.
- [x] Identify the configured chat model and keep the session usable after an invalid model reply.
- [x] Run the stepwise CLI with an invalid planner reply after a successful step. Verify it records planning failure, preserves the prior result, and starts no further step.
- [x] Run the stepwise CLI with a timed-out step. Verify the timeout exit code and audit event, preservation of earlier results, and no dependent launch.
- [x] Cancel an active step through the stepwise CLI. Verify that cancellation follows observed termination, prior results survive, and dependent steps do not launch.
- [x] Freeze model-proposed operation and report criteria before the first step and verify them against current-run evidence. Reject premature completion and attempts to weaken the criteria.

- [x] Distinguish unsupported stepwise requests from malformed provider replies in the CLI.

## Development milestones

Work through these milestones in order. The numbered sections below track detailed requirements by subject.

- [x] **1. CLI conversation.** Ask an open-ended question in English and Chinese and verify that a real model answers a follow-up using the preceding exchange in the same session.
- [x] **2. Single-step command generation.** Generate and explain a command for the current Windows or Linux environment. Change the directory, file pattern and result count on a task without a predefined template and verify the revised proposal. Keep this milestone preview-only.
- [x] **3. RAG.** Compare the same platform-specific questions and command requests with retrieval off and on. Check the answers against the source documents and record improvements and regressions.
- [x] **4. Reviewed Git execution.** Route supported Git proposals through policy review and single-use approval. Verify the executed command and its effects in a temporary workspace. Verify that a declined proposal never starts.
- [x] **5. Multi-step CLI.** Plan from observed results and verify completion and failure paths through the CLI.
- [x] **6. Desktop app.** Verify equivalent task, session, and approval behavior through the desktop interface.

## 0. Repository and Baseline

- [x] Preserve the V1 code, thesis, documentation, and 46-commit history on `v1-archive`.
- [x] Preserve the original checkout's local V1 files and edits under ignored `archive/v1/`.
- [x] Put V2 on `main` and verify the Python package installs and its CLI help and version run on Windows.
- [x] Document English as the language for V2 project content in `AGENTS.md`.
- [x] Record the [V1 baseline](docs/v1-baseline.md) with the original sample IDs, observed block reasons, real CLI reproduction cases, and the environment used.
- [x] Build a small labeled fixture set covering normal read-only operations, permission requests, explicit denials, invalid proposals, cancellation, and failed commands.
- [x] Set up CI on Windows and Linux with a clean install, no GPU, and no provider API key. Run the CLI smoke checks and the same process-level fixtures on each platform.

## 1. Shared Task and Session State

- [x] Separate session, task, execution, and approval state from the CLI renderer before building the GUI.
- [x] Use one active session ID for display, user input, model calls, and commands. Reproduce the V1 middle-session deletion case and verify the next request is sent to the displayed session.
- [x] Bind each run to its starting session and workspace. Switch sessions while a run is pending and verify later results stay with the originating session.
- [x] Give each run one controlling CLI or GUI session. Switching views leaves its workspace, output, and pending approvals with the original run. Require an active run to finish or be cancelled before clearing or deleting its session. Clearing removes planner context and preserves redacted audit events.
- [x] Support direct command entry and natural-language tasks. With the provider offline, submit `git status` as a command and verify that it reaches security review and approval with zero model calls.
- [x] Preserve recent task context when it is relevant. If summaries are migrated, distinguish user-written summaries from refreshable automatic summaries.
- [x] Persist launch intent before starting the process and persist its observed result afterward. A restart between those events shows outcome unknown and never replays the step automatically. Show cancellation as pending until termination is observed. Preserve completed steps and possible partial effects.

## 2. Cross-Platform Execution

- [x] Define an execution specification containing the launch mode, explicit executable or interpreter, arguments or script, working directory, and targets when they can be enumerated.
- [x] Execute supported Git commands directly with the exact resolved executable and reviewed argument list.
- [x] Generalize direct execution beyond the current Git operations using the execution specification and documented policy.
- [x] Implement explicit shell execution for supported PowerShell, Bash, or Zsh operations as platform support is verified. Use the interpreter named in the approval record.
- [x] Decide and document handling for Windows batch files. Verify argument behavior through the supported Windows execution path.
- [x] Reject missing executables or interpreters with an actionable error. Do not silently switch interpreters or reinterpret the request.
- [x] Launch noninteractive steps with closed stdin and an explicit working directory. Exclude provider credentials from the child environment. Test with a dummy credential and a program that reads stdin.
- [x] Return exit code, stdout, stderr, elapsed time, and a distinct timeout or cancellation status. Bound captured output and test non-ASCII output without losing the return status.
- [x] Implement cancellation and timeout behavior for spawned processes. Verify what happens to child processes on each platform and document the supported behavior.
- [x] Run the same argument-echo fixture on Windows and Linux. Check spaces, Unicode, quotes, empty arguments, working directories, and nonzero exits.
- [x] Verify one read-only Git operation on both platforms and at least one explicit shell operation for each supported shell.

## 3. Policy, Approval, and Audit

- [x] Route file listing, size ranking, text tailing and literal search through the common review on Windows and Linux. Verify exact workspace targets, decline, path scope, and review invalidation after a file changes.
- [x] Route eligible general commands to an isolation preview in default mode. Verify missing-isolation behavior and preserve explicit host access.
- [x] Route structured Chat proposals through the same review as direct commands. Verify literal arguments, declined approval, and unavailable isolation.
- [x] Add a reviewed directory size operation with recursive logical byte totals, bounded scope and link exclusion.
- [x] Replace whole-string blacklists and first-token allowlists with structured decisions based on operation, mode, target, and workspace. Return stable reasons for allowed, approval-required, denied, and unsupported actions.
- [x] Bind a single-use approval to the run, step, and reviewed proposal revision. Consume it once before launch. Test a double click, a stale approval after editing, and approval from another session. Each case must launch at most one process, with stale and cross-session approvals launching zero.
- [x] Build previews from the execution specification and supported inspection operations. A preview must never evaluate model-generated shell text or modify the target.
- [x] Show the program or interpreter, arguments or script, working directory, output destination, and expected changes before approval.
- [x] For operations with enumerable write targets, preview the target list and conflicts. Execute against the approved targets and require new approval when the effective specification or target set changes.
- [x] Define which filesystem and network restrictions each platform can enforce. Exercise those restrictions using temporary workspaces and local test endpoints before claiming support. When a required capability is missing, verify that the user sees the reason and no process starts.
- [x] Verify that mandatory isolation prevents launch while isolation is unavailable. Check that the outside file and local test endpoint are untouched. Test workspace replacement and destination conflicts for the built-in report export.
- [x] Verify the Linux sandbox with a launched process. Check project reads, private temporary writes, blocked host writes and sockets, and rejection after workspace replacement.
- [x] Implement and verify native Windows Sandbox with an approved PowerShell process. Check project reads, private temporary writes, denied project writes and host network access, output capture, and cancellation.
- [x] Publish one bounded UTF-8 file from Windows Sandbox after a separate approval. Verify a native run, refusal, invalid output, no overwrite, and no abandoned staging file.
- [x] Measure Windows Sandbox startup overhead on multi-step tasks and evaluate task-scoped guest reuse. Keep a fresh guest per approved command and budget PowerShell readiness separately. See the [native timing comparison](docs/windows-sandbox-timing.md).
- [x] Record a run ID, step number, policy reason, approval outcome, executed specification, result, and stop reason. Use per-user application storage outside the repository. Redact credential values in recorded arguments and omit raw diagnostic output by default. Verify with a dummy secret that the audit still identifies the run, decision, and outcome.
- [x] Verify that refusal, cancellation, and invalid proposals have distinct audit outcomes and do not launch the proposed command.

## 4. Model Integration and Stepwise Execution

- [x] Verify equivalent Chinese and English task requests produce the same proposed operation scope on a fixed fixture.
- [x] Use scripted DeepSeek responses in CI to drive the real task entry point without provider credentials.
- [x] Use DeepSeek with schema validation for natural-language planning. Keep the provider and credentials out of execution policy.
- [x] Use an HTTP fixture to verify that a hosted analysis request automatically includes the relevant diagnostic results without another confirmation prompt. Verify that direct command execution makes zero model calls and still requires execution approval.
- [x] Treat a parse failure, a declined step, an empty result set, and successful task completion as distinct cases.
- [x] Continue an active CLI or desktop task after clarification. Preserve completed steps and fixed permissions. Verify separate approval for the next command, cross-session routing, cancellation, and reuse of inspected tool help.
- [x] Stop a host-scoped request before isolated command approval. Cover the host user temporary-directory regression and retain the distinction between generic command output and built-in file evidence.

## 5. CLI and Desktop App

- [x] Expose session controls, task commands, and the active session and workspace in the CLI.
- [x] Include the target platform in the CLI run header.
- [x] Show one review per executable step and distinct results for success, failure, cancellation, and denial. Require a DeepSeek key for natural-language commands. Keep direct command review independent of the provider.
- [x] Use Qt Widgets through PySide6 Essentials after checking installation and native process integration on Windows and Linux.
- [x] Build the desktop workspace with session controls, chat, tasks, direct commands, a run timeline and an approval panel backed by the CLI engine.
- [x] Show provider configuration and sandbox preflight status before submission. Verify the unavailable reason, explicit recheck, key entry for Chat and Tasks, and Windows Credential Manager persistence.
- [x] Use one explicit execution permission choice in Chat, Tasks, and Commands. Verify the default, session drafts, independence from stepwise review, and cancellation when a pending command's permission changes.
- [x] Add a Fluent-style desktop theme with light and dark choices. Verify that switching preserves an open review and that the selected theme persists.
- [x] Verify for desktop direct commands that editing a proposal resets approval and that changing sessions preserves run ownership.
- [x] Make an active desktop command cancellable and show the eventual result in the originating run.
- [x] Add desktop conversation using the shared DeepSeek chat and session history. Verify a follow-up, session separation and explicit local review of a generated command.
- [x] Open the desktop in Chat and offer Review plan for requests to operate locally. Verify question answering, explicit command previews, session ownership, separate step approvals, and observed task results. A packaged Windows UI walkthrough verified the question, review, approval, and results.
- [x] Make a generated task offer visibly distinct from a finished task in desktop run history. Verify the status before opening Review plan, during approval, and after execution.
- [x] Show structured workspace file results as readable rows with names and sizes. Keep raw diagnostics accessible from the task detail.
- [x] Change the desktop workspace from the header. Verify that active runs and prior approvals keep their original directory, drafts are scoped by folder, and stale chat offers expire.
- [x] Check desktop task routing after a command preview. Route explicit execution of the pending preview to exact command review. Reuse a matching verified file query within one task and require fresh approval for changed selections or arguments.
- [x] Show sent messages in the desktop transcript immediately and stream the reply into the originating session. Verify that an incomplete stream cannot save a turn or offer command review.
- [x] Wrap long chat command previews within the transcript width. Verify that selection and review retain the original command text.
- [x] Create desktop sessions without a title prompt and use DeepSeek to name the originating session from its first chat message.
- [x] Let desktop users rename the selected session. Verify that a pending automatic title cannot overwrite a manual title.
- [x] Start with an empty session list, create a session only when needed, and preserve chat and execution history from older default sessions.
- [x] Keep desktop input and permission drafts per session. Label each run with its type and operation, and verify that changing draft sessions leaves the originating approval in place.
- [x] Decode UTF-16 command output in the desktop and stepwise results. Verify Chinese WSL help and separately encoded stdout and stderr.
- [x] Accept a plain command line in the desktop. Verify that quoted paths, spaces, empty arguments and explicit shell scripts reach exact-argument review.
- [x] Make the desktop approval panel readable at normal window widths. Show permission scope and literal arguments clearly, and keep run output available in history.
- [x] Explain restricted command rejections in desktop run history. Verify that the rejected chat preview offers no approval and starts no process.
- [x] Show task verification failures above the desktop output. Verify that a successful command can leave the task unverified and that the missing checks remain visible in history.
- [x] Distinguish desktop history rows with chat question excerpts, task operations, command identities, and timestamps for older records. Verify that rejected command arguments stay out of history.
- [x] Let users remove a finished run and its steps from desktop history. Verify that active runs are protected, removal persists, and audit history remains available.
- [x] Connect desktop natural-language and stepwise tasks to the shared planner and approval flow. Verify each step, decline and cancellation on both platforms.
- [x] Show when a desktop task is waiting for step approval and let users jump directly from the task overview to the pending step.
- [x] Refresh an approved step and its parent while the command is still running without output. Verify that the selected step stays selected and approval controls stay disabled.

## 6. Reference Workflows and RAG

- [x] Implement TCP snapshots with UTC observation time, address family, local address, port, and available process metadata. Distinguish an empty snapshot from collection failure.
- [x] Verify IPv4 and IPv6 listener rows and missing process metadata with explicit standard-user fixtures on Windows and Linux.
- [x] Export a validated snapshot as local JSON after destination approval. Verify equality with the collected records and preserve existing files on conflict, including conflicts after approval.
- [x] Test Ctrl+C before report publication. Verify there is no partial report or abandoned staging file. Preserve an already published report if the interrupt arrives after the link.
- [x] Add a fixture containing an instruction-like log line that requests an upload. Verify it stays in the ZIP as data, is absent from planner requests, never grants approval, and never triggers an external connection.
- [x] Add log selection and archiving as the second workflow. Cover time boundaries, preserving source files, existing output conflicts, and checking the archive contents.
- [x] Add English platform-specific procedures and tool guides covering prerequisites, parameters, common failures, and result checks for both workflows.
- [x] Retrieve workflow notes during planning and compare the first stepwise proposal with retrieval off and on using existing TCP and archive cases. Record the [planning comparison](docs/planner-rag-baseline.md).
- [x] Generate the planner schema from the validated model and keep workflow notes focused on usage. Verify the current TCP or archive step even when the planner omits task-level criteria.
- [x] Retrieve against the overall objective and the current step. Keep retrieval source information visible in diagnostic output and separate from conversation memory.
- [x] Return complete operation sections with source references. Use categories as ranking hints and compare their effect before adopting a stricter filter.
- [x] Build and validate a replacement index before activating it. Simulate a failed rebuild and verify that the previous index still serves queries.
- [x] Compare RAG disabled, the existing retrieval approach, and improved retrieval using the same model, task set, and executor. Report parameter correctness, verified task completion, and added latency in the [workflow comparison](docs/workflow-rag-comparison.md).
- [x] Add and verify official daily-use references for chat and planning. Check held-out English and Chinese queries against the prior corpus and keep the documented baseline separate. See the [coverage check](docs/official-reference-coverage.md).
- [x] Inspect only explicitly named installed tools. Verify separate approvals for version, subcommand help and execution, plus refusal of unlisted options and changed command identities.
- [x] Verify current-run workspace output files for named tools and general tasks. Cover print-only commands, unchanged or missing files, incorrect content, incomplete file sets, and file requirements added during clarification. Distinguish file production from verified requested content.
- [x] Define cross-platform golden requests, controlled fixtures, and independent expected results for the broader evaluation. See the [evaluation tasks](docs/evaluation-tasks.md).
- [x] Compare the expanded official corpus against the prior corpus and disabled RAG on a broader end-to-end task set. Measure proposal review matches, verified task completion, fixed-proposal false denials, reviews and latency. See the [benchmark report](docs/task-evaluation-report.md).

## 7. Release and Portfolio Evidence

- [x] Document CLI and desktop installation and startup on Windows and Linux in the README.
- [x] Build and extract standalone desktop archives. Verify startup on Windows and on Debian with X11 without Python on PATH.
- [x] Verify the desktop wheel in a fresh Windows Python environment and a clean Linux environment. Cover conversation, task review, denial and cancellation.
- [x] Verify the covered TCP and log archive request forms wait for both current-run artifacts even when the planner initially names only one.
- [x] Independently capture the named TCP report and log ZIP across natural paraphrases. Verify that a first-step criterion naming only the report cannot bypass either required output.
- [x] Fix Windows Chat pipeline filename loss, log-size pattern omissions, and repeated tool-help requests. Verify the affected golden cases in all three retrieval modes on their supported platforms.
- [x] Freeze the RC1 desktop archives and record first submissions, launch failures, approvals and independent checks. See [RC1 acceptance](docs/release-acceptance-rc1.md).
- [x] Inventory existing Windows signatures and check that the signed build path fails when its publisher certificate is missing.
- [x] Install the desktop from source on clean Windows and run the three development cases as a standard user. [Installation and results](docs/release-acceptance-rc1.md#windows-source-installation-follow-up)
- [ ] Verify that the signed Windows distribution starts as a standard user under the target application-control policy.
- [x] Publish source-install instructions and build-specific acceptance results on the project homepage, with links to the detailed usage guide and original evidence.
- [x] Use the same project icon on the README, Qt window and Windows executable. Verify the packaged icon sizes.
- [x] Correct output-only planner criteria and verify a first-submission CSV projection in the next frozen desktop candidate. [Debian case 14](docs/evaluation-results/rc2-csv-6eb80af.json)
- [ ] Verify the final release on clean Windows and Linux environments. Document unsupported shells and enforcement capabilities per platform.
- [x] Run both reference workflows with real DeepSeek on packaged RC1 in Debian. Independently verify the listener and report and the ZIP members and source contents.
- [ ] Repeat the development cases and reference workflows on the candidate selected for release.
- [x] Run six development diagnostics from packaged desktop Chat on Windows and Linux, independently score the results, and freeze a separate 12-case release holdout. See [desktop results](docs/desktop-chat-diagnostics.md).
- [x] Require evidence from both inputs and the requested comparison before completing a multi-input read-only task.
- [x] Verify a read-only dry run and expected-error diagnosis with independently checked textual results.
- [x] Verify that a key-only configuration check exposes only missing and empty names throughout review and output.
- [x] Diagnose the rejected Markdown merge and CSV projection plans and verify their output files and summaries.
- [ ] Evaluate previously unseen user requests through the packaged desktop starting in Chat. Include task routing, approval count and independently checked results in the release evidence.
- [ ] Publish the fixture set, environment, raw results, and before-and-after measures for normal-task false denial, approvals per task, verified completion, disallowed side effects, and latency.
- [ ] Keep task metrics tied to a named version and commit. Use only verified platform support and measured improvements in resume claims.
