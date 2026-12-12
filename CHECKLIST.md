# Shell Agent V2 roadmap

**Goal:** Let a Windows or Linux user describe a local task in English or Chinese, review exactly what will run, and see evidence that the requested result was achieved. Direct commands use the same approval path. Keep the desktop and CLI on one execution policy.

Planned against `ccf7f4b`. Candidate under acceptance: `29974c0` (2026-12-12). Checked items have code and acceptance evidence. Open items identify remaining release or user checks.

## Current priority

### 1. Correct two reproducible verification failures (P0)

- [x] **Stop declaring the user's goal complete from the planner's own success condition.** Reproduced on Windows with the CLI, a loopback planner and a temporary workspace: request a file count, return a valid Git version proposal with `criteria.operations=["git_version"]`, approve once. The parent run exits 0 and records `task_completion_verified` after printing only the Git version. Start in [tasks.py](src/shell_agent/tasks.py), including the early success return. A model-proposed criterion can guide planning. Only user-specified or independently established task evidence can establish goal completion. Without it, show what executed and what remains unverified. **Pass:** this fixture never reports verified completion; a matching count in a known fixture can be verified; a legitimate Git version query still works.
- [x] **Keep every requested destination in the verification contract.** Reproduced at the [output contract](src/shell_agent/output_files.py): given a proposal naming only `alpha.txt`, “Save to alpha.txt and beta.txt.” retains both paths, while “Create two files: alpha.txt and beta.txt.” retains only the first. Record the requested outputs before the first write. When extraction is ambiguous, surface the proposed set for correction or clarification. Accumulate subsequent clarifications; a later plan cannot silently drop an accepted target. **Pass:** English and Chinese CLI and desktop cases with two ordinary outputs, one missing, one stale, and both correct. Check each path and any promised content. A file-presence check alone supports “Files produced.”
- [x] **Check every route to a terminal state.** Exercise single-step, stepwise, named-tool and multi-artifact tasks through the shared engine. Compare CLI text, desktop status and SQLite events for the same evidence. Retain completed child steps when a parent fails. **Pass:** include a zero-exit wrong answer, an omitted second output, a declined write, and a request with no independent success criterion in regression tests. Keep positive controls to catch new false denials.

**Immediate operational action (account owner):** A DeepSeek key was shared in the project conversation. If it is still active, revoke it, update the local credential store and verify one benign request with the replacement. Record only the rotation status. This is independent of the code fixes.

## 2. Make everyday file tasks useful in default mode (next milestone)

Windows and Linux support one separately reviewed, bounded UTF-8 sandbox output. Default mode also supports a typed CSV projection. The previously missing Linux publication route is implemented.

- [x] **Deliver one vertical slice:** “Read this CSV, select two columns and save the result as summary.csv.” Start with workspace input and a new workspace output. Run through default Chat → Review plan on both systems, then through the CLI. Compare header, row order and values against independent fixture data. Input bytes must stay identical, with exactly one new file and no host-permission opt-in.
- [x] **Bring Linux publication to parity and expose it to task planning.** Reuse the Windows review contract where possible: private staging, size limit, resolved destination, preview, approval of the staged bytes, atomic creation. Track execution and publication separately. **Pass:** existing destination, changed target, rejection, cancellation or failed producer leaves the destination intact and no partial file. Run the same cases on Windows.
- [ ] **Make permissions and outcomes legible in Chat.** Before approval show the actual workspace, whether the step reads the host or a guest copy, what file can appear on the host, and why another approval may follow. On failure show the unmet requirement, supporting output and the available next action. **Pass:** a new user can finish the CSV case, decline publication, and identify the reason for a missing result without consulting run IDs or raw JSON.

The Qt review shows the source, columns, destination and preview. CLI and Qt accepted real-model projections on both OSes ([four live trials](docs/evaluation-results/release-dec12/live-csv.json)). The new-user comprehension check remains open for the owner's acceptance.

## 3. Add one tightly scoped network operation (after file publication works)

- [x] **Fetch one user-specified HTTPS resource.** Review the URL and intended new workspace file. Stream into private staging under bounded time and size; reuse the publication step. Define and test redirect handling, address scope and credential handling before enabling the feature. No ambient credentials or uploads. An initial local-network destination or redirect outside the approved scope must stop before sending a request there.
- [x] **Prove the end-to-end benefit.** Use a controlled HTTPS fixture for “download this CSV, filter it, save the result.” Verify the destinations contacted, bytes returned, final rows and untouched workspace files. Rejection, timeout and an oversized response must leave no published partial file. Both platforms should finish the valid case without broad host access.

## 4. Determine release readiness

- [x] **Refresh evaluation on one candidate.** Pin the commit, model, corpus, OS and fixtures. First run fixed proposals to measure policy false denials; then run English and Chinese requests through live DeepSeek and independently score files or output. Report counts by platform and permission mode, approvals, latency, wrong-success claims and unexpected side effects. Compare RAG off, prior and current on the same tasks. Keep first attempts and targeted retests separate.
- [x] **Run the frozen holdout once per candidate and preserve first-attempt results.** Use the existing six tasks per OS on disposable workspaces after freezing the candidate. Record the installation method and distinguish independently verified success, safe refusal, wrong answer and unauthorized change. Any false verified success or unauthorized change blocks release. Once a case informs a fix, retain its original score and use a fresh case for future blind claims. The existing pool was previously reviewed; recruit an independent author for the next pool.
- [ ] **Separate functional acceptance from distribution.** Install the candidate on clean Windows and Linux as an ordinary user. Record unavailable platform features, representative approved/rejected runs and hashes of the tested artifacts. Existing Windows source acceptance used adjusted guest application-control settings. Claim signed Windows distribution only after testing a signed bundle under enforced policy; certificate availability need not block source-based testing.
- [ ] **Publish reproducible claims.** Link the exact revision, environment, raw records, denominators and known failures. Keep provider-free CI on every change and live-provider evidence tied to a candidate. Update README platform claims against the results.

## 5. Development directions, ordered by evidence

- [x] **Improve retrieval where it changes the result.** Classify failures as retrieval, planning, review, execution or verification first. Add source-linked official procedures for repeated retrieval misses. Use installed tool help for version-specific flags. Promote a corpus change only after a same-task comparison measures its benefit and platform regressions.
- [x] **Measure the Windows waiting time users actually see.** Separate model, VM startup, command, review and publication time. First route eligible bounded reads through the existing reader and show progress for necessary VM starts. The [timing experiment](docs/windows-sandbox-timing.md) found that VM reuse retained state across approvals; keep a fresh VM per command unless equivalent isolation can be demonstrated.
- [ ] **Expand integrations only for concrete demand.** Collect fresh tasks users cannot complete with local tools or scoped downloads. Consider MCP when a needed external service actually exposes it. Any connector must enter the same approval and evidence path. Defer general outbound networking and autonomous host execution.

Candidate C holdout: 0/12 first-submission completions. General release is on hold. See the [release evaluation](docs/release-dec12.md) and [case-by-case findings](docs/release-holdout-dec12.md).

## Existing evidence

| Area | Verified baseline |
| --- | --- |
| Execution | Shared CLI and Qt desktop review, DeepSeek planning, direct commands, per-step approvals, Windows Sandbox and Linux Bubblewrap. See the [permission matrix and usage guide](docs/usage.md). |
| Evaluation | 33/33 valid proposals reached review; 16/16 negative controls passed. Expanded RAG verified 71/90 live trials across both platforms. Five targeted regressions improved from 18/45 to 45/45 after repairs. These measurements cover different samples. [Benchmark and raw results](docs/task-evaluation-report.md) |
| Distribution | Windows source-install functional checks and Linux packaged checks have recorded results. Signed Windows distribution and the release holdout remain open. [Acceptance report](docs/release-acceptance-rc1.md) |

For the owner's final desktop acceptance, use a new workspace, try the CSV example from the README, decline publication once, then run it again and inspect the saved result. Check the first and second approval screens on the desktop you actually use.
