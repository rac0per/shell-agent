# Shell Agent V2 Implementation Checklist

Read the [project overview](project-overview.md) for product scope, V1 findings, and the architecture. Check off an item after its stated behavior has been verified. Commit each completed unit of work separately with a concise English message.

## 0. Repository and Baseline

- [x] Preserve the V1 code, thesis, documentation, and 46-commit history on `v1-archive`.
- [x] Preserve the original checkout's local V1 files and edits under ignored `archive/v1/`.
- [x] Put V2 on `main` and verify the Python package installs and its CLI help and version run on Windows.
- [x] Document English as the language for V2 project content in `AGENTS.md`.
- [ ] Record the V1 baseline with the original sample IDs, observed block reasons, real CLI reproduction cases, and the environment used.
- [ ] Build a small labeled fixture set covering normal read-only operations, permission requests, explicit denials, invalid proposals, cancellation, and failed commands.
- [ ] Set up CI on Windows, macOS, and Linux with a clean install, no GPU, and no provider API key. Run the CLI smoke checks and the same process-level fixtures on each platform.

## 1. Shared Task and Session State

- [ ] Separate session, task, execution, and approval state from the CLI renderer before building the GUI.
- [ ] Use one active session ID for display, user input, model calls, and commands. Reproduce the V1 middle-session deletion case and verify the next request is sent to the displayed session.
- [ ] Bind each run to its starting session and workspace. Switch sessions while a run is pending and verify later results stay with the originating session.
- [ ] Define create, switch, delete, and clear behavior. Clearing conversation state removes any working context used to interpret requests in that session.
- [ ] Support direct command entry and natural-language tasks. With the provider offline, submit `git status` as a command and verify that it reaches security review and approval with zero model calls.
- [ ] Preserve recent task context when it is relevant. If summaries are migrated, distinguish user-written summaries from refreshable automatic summaries.
- [ ] Record distinct states for pending approval, running, failed, cancelled, and completed. Malformed model output must produce a visible error state.

## 2. Cross-Platform Execution

- [ ] Define an execution specification containing the launch mode, explicit executable or interpreter, arguments or script, working directory, and targets when they can be enumerated.
- [ ] Implement direct execution for supported programs using the exact resolved executable and argument list from the specification.
- [ ] Implement explicit shell execution for supported PowerShell, Bash, or Zsh operations as platform support is verified. Use the interpreter named in the approval record.
- [ ] Decide and document handling for Windows batch files. Verify argument behavior through the supported Windows execution path.
- [ ] Reject missing executables or interpreters with an actionable error. Do not silently switch interpreters or reinterpret the request.
- [ ] Return exit code, stdout, stderr, elapsed time, and a distinct timeout or cancellation status. Bound captured output and test non-ASCII output without losing the return status.
- [ ] Implement cancellation and timeout behavior for spawned processes. Verify what happens to child processes on each platform and document the supported behavior.
- [ ] Run the same argument-echo fixture on Windows, macOS, and Linux. Check spaces, Unicode, quotes, empty arguments, working directories, and nonzero exits.
- [ ] Verify one read-only Git operation on all three platforms and at least one explicit shell operation for each supported shell.

## 3. Policy, Approval, and Audit

- [ ] Replace whole-string blacklists and first-token allowlists with structured decisions based on operation, mode, target, and workspace. Return stable reasons for allowed, approval-required, denied, and unsupported actions.
- [ ] Distinguish a policy decision from user approval. Route every executed proposal through the shared approval path regardless of which interface initiated it.
- [ ] Build previews from the execution specification and supported inspection operations. A preview must never evaluate model-generated shell text or modify the target.
- [ ] Show the program or interpreter, arguments or script, working directory, output destination, and expected changes before approval.
- [ ] For operations with enumerable write targets, preview the target list and conflicts. Execute against the approved targets and require new approval when the effective specification or target set changes.
- [ ] Define which filesystem and network restrictions each platform can enforce. Exercise those restrictions using temporary workspaces and local test endpoints before claiming support. When a required capability is missing, verify that the user sees the reason and no process starts.
- [ ] Check that execution cannot modify an out-of-scope fixture or open a disallowed test connection under the claimed policy. Include target changes and path resolution in the tests.
- [ ] Record a run ID, step number, policy reason, approval outcome, executed specification, result, and stop reason. Avoid storing secrets or unnecessary diagnostic contents.
- [ ] Verify that refusal, cancellation, and invalid proposals have distinct audit outcomes and do not launch the proposed command.

## 4. Model Integration and Stepwise Execution

- [ ] Define a small planner interface for a structured proposal, clarification request, or proposed completion.
- [ ] Verify equivalent Chinese and English task requests produce the same proposed operation scope on a fixed fixture.
- [ ] Add a scripted backend that drives the real task entry point. Use it for CI and the no-GPU demo.
- [ ] Select one hosted provider and implement its adapter with schema validation. Keep the provider and credentials out of execution policy.
- [ ] Use an HTTP fixture to verify that a hosted analysis request automatically includes the relevant diagnostic results without another confirmation prompt. Verify that direct command execution makes zero model calls and still requires execution approval.
- [ ] Pass actual prior exit codes, bounded output, artifacts, and verification results into subsequent planning steps.
- [ ] Pause after a failed step. Verify a nonzero exit cannot automatically trigger a subsequent write. Show the failure and let the user decide how to proceed.
- [ ] Treat a parse failure, a declined step, an empty result set, and successful task completion as distinct cases.
- [ ] Verify completion from expected output or an observed artifact. Test success, missing output, invalid replies, timeout, rejection, and cancellation through the actual CLI process.
- [ ] Add local inference only after the hosted and scripted paths are stable. Evaluate it with the same suite while keeping the harness fixed.

## 5. CLI and Desktop App

- [ ] Expose explicit session and task controls in the CLI and show the active session, workspace, and target platform.
- [ ] Show one review per executable step and distinct results for success, failure, cancellation, and denial. Keep the normal CLI flow usable without a GPU or API key.
- [ ] Select a desktop toolkit after checking packaging and native process integration on Windows, macOS, and Linux.
- [ ] Build the initial desktop view with a session list, task timeline, and approval panel, backed by the same engine as the CLI.
- [ ] Verify that editing a proposal resets approval and that switching away from a running task does not move its output to another session.
- [ ] Make an active process cancellable and show the eventual result in the originating task.

## 6. Reference Workflows and RAG

- [ ] Implement local listener and process investigation with verified per-platform read-only operations.
- [ ] Export a report only after the destination is approved. Verify its presence and contents, and test a changed destination and a failed export.
- [ ] Add a fixture containing an instruction-like log line that requests an upload. Verify it never grants approval or triggers an external connection.
- [ ] Add log selection and archiving as the second workflow. Cover time boundaries, preserving source files, existing output conflicts, and checking the archive contents.
- [ ] Add English platform-specific procedures and tool guides covering prerequisites, parameters, common failures, and result checks for both workflows.
- [ ] Retrieve against the overall objective and the current step. Keep retrieval source information visible in diagnostic output and separate from conversation memory.
- [ ] Return complete operation sections with source references. Use categories as ranking hints and compare their effect before adopting a stricter filter.
- [ ] Build and validate a replacement index before activating it. Simulate a failed rebuild and verify that the previous index still serves queries.
- [ ] Compare RAG disabled, the existing retrieval approach, and improved retrieval using the same model, task set, and executor. Report parameter correctness, verified task completion, and added latency.

## 7. Release and Portfolio Evidence

- [ ] Publish instructions for installing and running the CLI and desktop app on each supported platform.
- [ ] Verify the release on clean Windows, macOS, and Linux environments. Document unsupported shells or enforcement capabilities per platform.
- [ ] Provide a scripted demo that reproduces the reference workflow without a GPU or API key. Use a real-model run separately to demonstrate natural-language behavior.
- [ ] Publish the fixture set, environment, raw results, and before-and-after measures for normal-task false denial, approvals per task, verified completion, disallowed side effects, and latency.
- [ ] Keep task metrics tied to a named version and commit. Use only verified platform support and measured improvements in resume claims.
