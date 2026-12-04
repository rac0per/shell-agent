# Pre-implementation Review

Reviewed baseline: `73890ea`. The installed CLI has help and version entry points. The following findings concern the proposed product and its acceptance criteria. Suggested defaults are proposals until adopted.

## Decisions that affect the public contract

| Decision | Suggested first-release behavior | Acceptance example |
| --- | --- | --- |
| Command entry and execution scope | **Confirmed.** A user-supplied command bypasses model generation and enters security review and approval directly. Start with documented direct programs and verified shell operations. Decide explicitly whether arbitrary scripts belong in the first release. | With the provider offline, a user can review and run a supported command. An unsupported operation explains the missing capability. |
| Approval granularity | One review authorizes one launch. A low-risk rating makes an operation eligible for review. An edited proposal supersedes the previous one. An approval is single-use and belongs to its run and step. | A double click launches one process. An approval from an earlier session or revision launches none. |
| Scope and privileges | Define the workspace root, permitted read and write locations, allowed network access, and launch identity for each execution mode. Start with a standard user. **Confirmed.** If required isolation is unavailable, explain why and stop before launch. | On a machine missing the required enforcement capability, the app reports the limitation before launching. A workspace path and working directory are represented separately. |
| Data sent to the model | **Confirmed.** Send relevant diagnostic results to the configured API automatically when a hosted model needs them for planning or analysis. | The HTTP fixture receives listener records for a hosted analysis request without a second prompt. Direct command execution makes zero model calls. |
| Supported interactions | Start with bounded, noninteractive processes. Decide separately about password prompts, terminal applications, background services, and persistent shell state. Set the working directory on each execution. | A task requiring interactive input yields a clear unsupported result without hanging. A later step uses its recorded working directory. |
| Input language | Keep project text and the UI in English. **Confirmed.** Accept both Chinese and English natural-language requests. | Equivalent English and Chinese requests produce the same proposed scope on a fixed fixture. |

## Gaps identified at review time

The [implementation checklist](implementation-checklist.md) now specifies the first-release behavior for single-use approvals, session ownership, interrupted execution, step verification, TCP snapshots, report publication, and audit storage. The list below records the original review findings.

- **Execution context.** Define the environment inherited by child processes, shell startup behavior, and stdin. Keep provider credentials out of child environments. For file operations, specify what happens if the approved destination appears, changes, or resolves elsewhere before the write. Test an existing destination without touching its contents.
- **Interrupted work.** Distinguish cancellation requested, process stopped, partial effects, and outcome unknown. Decide how progress is persisted and what the GUI displays after restart. A crash between launch and receipt of the exit code must never cause automatic replay of a write.
- **Task semantics.** Define which component verifies each operation and how expected nonzero exits, empty results, partial observations, and timeouts are represented. Set a finite step budget and a stop condition for repeated proposals. Test failure on the second step after a successful first step.
- **Session lifecycle.** Define the behavior of closing a window, switching workspaces, clearing memory, and deleting a session with a pending approval or running process. Specify whether CLI and GUI can control the same run. A minimal first release can allow one owner per run.
- **Listener report.** Freeze a sample report before choosing commands. Specify protocol coverage, address family, local endpoint, process identity when available, observation time, and incomplete results. The TCP listening snapshot and local JSON export were subsequently adopted for the first workflow. Agree on UDP separately. A missing process name or a process that exits during collection should produce a partial observation. Show source data even if the planner is unavailable.
- **Export and archive.** Distinguish permission to collect from permission to export. Specify overwrite behavior, temporary output cleanup, and how final contents are verified. An interrupted export must preserve any pre-existing report. For the second workflow, define the age cutoff, link handling, and whether files changed since preview are excluded or require review.
- **Local storage and audit.** Choose user-scoped locations for configuration, run state, logs, and retrieval indexes. Designate what clearing a session removes, which audit records remain, and how to handle sensitive argument values. A run should be traceable without retaining entire private logs or API keys.
- **RAG scope.** Specify who supplies trusted knowledge sources, platform and shell metadata, and behavior with an empty or unavailable index. Keep a fixed held-out task set. Freeze the core harness before comparing retrieval variants. The scripted demo and basic direct commands should work with retrieval disabled.
- **Release evidence.** Specify supported OS versions, CPU architectures, and interpreters per release. Record standard-user and missing-tool outcomes. Distinguish source installation, packaged CLI, and installable desktop app in the support matrix. Before distribution, confirm project licensing and redistribution rights for bundled materials.
- **Evaluation.** Define denominators. False denial rate uses labeled actions that policy should permit. Count human declines, unsupported operations, invalid proposals, and partial results separately. Verify unauthorized effects using pre/post fixtures. Publish sanitized traces, never raw personal diagnostics.

## First end-to-end milestone

Run a single supported read-only command using a scripted planner and the real CLI. Display its execution specification, accept or decline it, execute at most once, and record the actual result. Run the same tests on both supported systems. Then implement listener collection, review and export of the report, and a failure case. Use that working flow to select the GUI and hosted provider and to evaluate RAG.

The breadth of supported commands remains open. It determines the executor interface, approval UI, and first release claims.
