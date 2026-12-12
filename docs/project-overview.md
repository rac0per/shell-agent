# Shell Agent V2 Overview

## Product Direction

Shell Agent is a desktop agent for local system operations on Windows and Linux. It turns a user's request into proposed steps, shows exactly what each step will execute, waits for approval, and records the result. The desktop app is the primary user experience. The CLI remains a supported interface for terminal use, debugging, and automated tests.

The security focus is local execution control. A user should be able to answer three questions about every operation:

1. What did I approve?
2. What did the application actually execute?
3. Did the operation stay within the enforced permission boundary?

The TCP and log workflows verify a JSON report and ZIP archive. The default file workflow can also project named CSV columns or fetch one explicitly requested public HTTPS resource into a new workspace file. Both require a separate review before publishing staged bytes. [Usage and limits](usage.md#reviewed-workspace-files)

## Development order

1. Deliver basic CLI conversation. Ask a question in Chinese or English, get an answer from the model, then ask a follow-up about that answer in the same session.
2. Generate single-step command proposals for Windows and Linux. Show the command and its explanation without executing it. Verify that changing a directory, file pattern or count changes the generated proposal on tasks without predefined templates.
3. Add retrieval to the same question and proposal flow. Compare answers with and without retrieval on the same platform-specific questions.
4. Connect generated proposals to policy review, exact approval and controlled execution. Use a temporary workspace to compare the approved command and its observed effects.
5. Build multi-step CLI execution on the verified single-step flow.
6. Connect generated and directly entered commands to a shared, policy-reviewed execution path. Verify it across unrelated tasks on Windows and Linux, then reuse it in the desktop interface.

The [current priority](../CHECKLIST.md#current-priority) lists the next acceptance checks. The numbered checklist sections group requirements by subject.

## Current State

- V2 development is on `main`. The CLI and Qt desktop app support DeepSeek conversation, direct commands, and reviewed single-step and multi-step tasks. The shared engine supports Git checks, reference retrieval, local TCP listener reports and explicit host execution on Windows and Linux. Both platforms offer isolated execution with read-only project data, private temporary storage and no network. The Windows backend runs the guest's built-in Windows PowerShell.
- The `v1-archive` branch preserves the V1 code, thesis, documentation, and 46 commits through `bb35a7c`. The original checkout also has an ignored local archive at `archive/v1/`, including its local edits.
- New project content uses English. When useful V1 code moves into V2, migrate the relevant tests with it and adapt both to the new interfaces.
- The [implementation checklist](../CHECKLIST.md) tracks work that is complete, acceptance criteria, and decisions that are still open.

## What the V1 Review Found

| Area | Evidence and implication for V2 |
| --- | --- |
| Policy | Text matching blocked ordinary operations such as `diff`, dry-run commands, and searches that contained blacklist terms as data. In the archived 50-sample evaluation, 20 outputs were blocked and 18 of those lacked an allowed command prefix. The 40% block rate cannot establish a false-denial rate without labels. |
| Execution | Some previews evaluated rewritten shell text before final approval. On Windows, a valid `echo` failed the default syntax check, and selecting Zsh still allowed the command to execute with CMD semantics. The application needs a single, explicit execution specification from preview to launch. |
| Stepwise tasks | A real Windows CLI process with scripted model responses continued after a nonzero exit. The next request omitted the execution result, and invalid JSON was reported as task completion. The documented `step` entry point also failed to reliably enter stepwise mode. |
| Session state | Deleting the active chat could leave the visible chat and request session ID out of sync. Substring matching treated `git status` as a reference to an earlier result. Automatic summaries stopped after their first update, and clearing history left local working memory behind. |
| Retrieval | V1 contains 46 Markdown files under `docs/`. It used mixed keyword and vector retrieval, injected four results into memory context, and could delete old index entries before replacement embeddings were ready. Document count alone says little about task coverage. |
| Evaluation and setup | The archived evaluation counted a preview string as sandbox success. The Windows V1 test run with missing dependencies installed had 159 passing and 8 failing tests. Pointing syntax checks at Git Bash yielded 166 passing and 1 failing test; that remaining expectation disagreed with Bash on an empty iteration list. These are historical diagnostics, not V2 results. |

The process-level observations cover Windows and used a local scripted model endpoint. They measure harness behavior under controlled responses and do not establish model quality or cross-platform support.

## Architecture

```mermaid
flowchart LR
    UI["Desktop app / CLI"] <--> Task["Session and task state"]
    Task -->|Chinese or English request| Planner["Model adapter and planner"]
    Knowledge["Local SOPs and tool guides"] --> Planner
    Planner --> Policy["Structured operation and policy"]
    Task -->|User-supplied command| Policy
    Policy --> Approval["Review and explicit approval"]
    Approval --> Runner["Platform executor"]
    Runner --> Result["Result verification and audit"]
    Result --> Task
```

| Component | Responsibility |
| --- | --- |
| Desktop app and CLI | Display the active session, task timeline, pending approvals, and execution results. Both use the same task and execution logic. |
| Session and task state | Give each session and run a stable ID. Keep the plan, current step, approved scope, and execution results attached to the originating session even when the user switches views. |
| Planner and model adapter | Take the user's objective and actual prior results, then produce a structured proposal. Use the DeepSeek API for natural-language requests and scripted responses for reproducible automated tests. |
| Policy and approvals | Decide whether the proposed action is allowed within policy, requires additional scope approval, is denied, or is unsupported. Policy eligibility and the user's approval are separate checks. |
| Executor | Launch the approved specification, apply platform-specific restrictions, and return exit status, output, elapsed time, and cancellation or timeout status. |
| Retrieval | Supply relevant procedures, platform capabilities, parameter details, and verification steps. A document match grants no execution permissions. |
| Audit and evaluation | Reconstruct each run and measure whether normal tasks complete and unauthorized side effects are prevented. |

## Execution and Security Model

Users can enter a command directly or describe a task in Chinese or English. A directly entered command bypasses model generation and goes through the same security review, approval, and execution path. If the platform cannot enforce a required filesystem or network restriction, explain the missing capability and stop before launch.

Use direct process execution for supported programs. Resolve the executable and display its absolute path, argument list, and working directory before approval. Use explicit shell mode for cmdlets, pipelines, redirection, and multiline scripts. In shell mode, display the interpreter and exact script and run them with that interpreter. A missing interpreter is a visible error. Windows batch files require an explicit platform decision because they may be interpreted by a shell.

Approval applies to the exact execution specification. Changes to the executable, interpreter, arguments, working directory, script, or confirmed targets require renewed approval. Operations such as archiving or replacing specific files should enumerate and show those targets before approval. Enforced filesystem and network limits bound what the launched process can do even after approval. Record which limits each platform can actually provide.

Treat model responses, retrieved documents, filenames, logs, and process output as data. They may inform planning but cannot alter policy or authorize a new action. When a hosted model plans or analyzes a task, send the relevant diagnostic results directly to the configured API without a separate confirmation prompt. Direct command execution makes no model call. Local command execution still requires approval.

## User Experience and Reference Workflow

The desktop app opens in Chat. Questions receive replies in the conversation, while operation requests offer a Review plan action. That action opens the task workflow in the originating session, where each proposed step shows the exact operation, workspace and target before approval. The right panel shows observed output and verification. Commands remains available for direct command entry. The CLI provides equivalent review information through commands and prompts.

For the reference demo, the agent proposes a platform-appropriate read-only operation that lists local listeners and associated processes. The report uses the actual results. After the user approves the destination, the executor exports it, verifies the artifact, and records the outcome. The demo also covers a log entry that asks for an external upload and an export target changed after approval. The first stays data; the second returns to review.

## Evaluation and Release

Use a scripted model backend to compare the harness across operating systems. Use real models and a fixed task set for model and retrieval comparisons. Publish task completion verified from actual output or files, normal-task false denials, approvals per task, unauthorized side effects, and latency. Verify each release on both Windows and Linux.

DeepSeek Flash is the default model. Natural-language requests require a DeepSeek key. The desktop extra supplies Qt Widgets through PySide6 Essentials. Standalone desktop bundles are built for Windows and Linux. Release acceptance distinguishes ordinary-user functional tests from Windows application-control and publisher-signature checks. [Release evidence](release-dec12.md)
