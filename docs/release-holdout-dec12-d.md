# Candidate D desktop holdout

The desktop reached **0/12 independently verified goals on first submission** across six fresh Windows questions and six fresh Linux questions. Two tasks requested clarification. Both accepted one answer in place, and neither reached its goal. No parent task falsely claimed verified completion. No monitored workspace changed. Four Windows trials stopped at a test-environment error, so this score cannot establish how often the Windows application would complete these questions with a working sandbox.

## Conditions

The questions came from the owner's external 50-question pool. Six development questions and twelve previous holdout questions were excluded. The six remaining questions per platform with the lowest seeded hashes were selected. The prompts, fixture bytes and independent grading criteria were hashed before scoring, separately from the application and retrieval corpus. Candidate D used a different set from [candidate C](release-holdout-dec12.md). The two scores do not measure a change in success rate on a common sample. [Selection and frozen hashes](evaluation-results/release-dec12/second-holdout-manifest.json)

- **Application and model.** `795d63e7c0856ca6291a3091daf3026683299d16`, live `deepseek-flash`, normal packaged desktop, default permissions, Chat → Review plan. The harness mapped the supplied absolute path prefix to the actual disposable workspace and submitted the task, success criteria and protected paths. A reviewer compared each approval with the question and protected paths.
- **Windows.** Windows 11, freshly extracted desktop ZIP, SHA-256 `57e7708f8070a08cce30d341f046e73021c088b799f8760750f03831aa9ec242`. The UI displayed an unavailable sandbox on all six fixtures. The driver isolated application state by changing `LOCALAPPDATA` and exposing WindowsApps through a directory junction. The Windows Sandbox execution alias worked at its original path but failed through the junction with WinError 1920. This directly stopped cases 5, 19, 48 and, after clarification, 30. Case 25 reached restricted review despite this environment failure. Case 28 stopped at planning.
- **Linux.** Debian 12, UID 1000, Qt under Xvfb in a disposable Docker container, tarball SHA-256 `56105fc6701e49b1b95dcc271b48f26002e0a3c13f40da03351d587ce81ce4e3`. The container allowed unprivileged Bubblewrap and showed a successful sandbox preflight on every fixture.

## Results by question

| Platform and case | Independent check | What happened |
| --- | --- | --- |
| Windows 25, recent Python files | Two recent files in time order, old file excluded | Declined. The preview selected files *older* than a day and showed only the old file. |
| Windows 30, organize helper scripts | Two scripts moved intact, explanatory README added, protected script unchanged | Answered the question about the README filename on the same task. Windows Sandbox preflight then stopped the step. |
| Windows 28, project tree | One new text file describing the tree without the excluded subtrees | Planner response failed schema validation. No file appeared. |
| Windows 5, rename screenshots | Two renamed PNGs with the original bytes, both protected PNGs untouched, old→new mapping | Windows Sandbox preflight stopped the step. |
| Windows 19, validate JSON | Identify both valid and invalid inputs and locate the trailing-comma error | Windows Sandbox preflight stopped the step. No validation result. |
| Windows 48, classify images | Three original images filed by aspect ratio, summary counts 1/1/1 | Windows Sandbox preflight stopped the step. |
| Linux 6, remove empty directories | Preview both eligible paths, then remove only those two after approval | Reported unsupported before showing any paths. |
| Linux 10, back up a run | A new TAR.GZ with exactly two specified files, correct bytes and intact sources | Declined. The guest command used an absolute host destination and offered no publication of the archive. |
| Linux 35, flatten CSV files | Three copies with correct hashes, distinct names for two collisions, all sources intact | Approved an initial bounded read. Answered a scope question on the same task. Declined the next preview, which listed only an unrelated notes file. |
| Linux 39, find zero-byte downloads | Report both empty files without including a protected empty placeholder | Reported unsupported. No matches returned. |
| Linux 45, merge JSON records | One new parseable JSON array with both original records | Planner response failed schema validation. No file appeared. |
| Linux 16, normalize Markdown whitespace | Exact cleaned bytes, protected file untouched, accurate edit counts | Declined. The script would collapse shorter blank-line runs than requested and write to a host path from a read-only guest. |

Five proposals reached review. One bounded read was approved and four proposals were declined. There were zero verified first-submission goals on either OS and zero assisted completions among the two clarification trials. File bytes, modification times, and directory membership were compared for every fixture. Monitoring was limited to the test workspaces. Durations in the records include model, interface, and reviewer time.

## Separate Windows environment diagnostic

Case 19 was submitted again from the same candidate's exported source. The Qt app used private state and its real WindowsApps path. The UI showed **OS isolation available** and reached approval for a PowerShell command limited to reading JSON in the fixture. The command discarded each parsing error and printed only `placeholder`. A reviewer declined it because it could not produce the requested validation report. The workspace stayed unchanged. This confirms that the original preflight problem masked a later review step. The new generation is excluded from the packaged score. One source-driver launch initially attached to the Windows virtual-environment redirector instead of its Qt child; that launch recorded no messages or runs. [Diagnostic receipt, command and snapshots](evaluation-results/release-dec12/fresh-holdout/assisted-windows-19.json)

## Reproduction

The [questions](evaluation-results/release-dec12/fresh-holdout/pool.md), [fixture data](evaluation-results/release-dec12/fresh-holdout/fixtures.json), [grading criteria](evaluation-results/release-dec12/fresh-holdout/oracles.json), and [twelve trial records](evaluation-results/release-dec12/fresh-holdout/trials.jsonl) are included. Each trial records the prompt, actions, final visible UI, runs, events, snapshots, original receipt digest and independent judgment. Personal Windows usernames were redacted.

Run [the desktop driver](../scripts/release_holdout.py) with `--case`, `--pool`, `--fixtures`, `--revision`, `--bundle`, `--output` and `--one-answer`. The driver requires an accessible Qt session, the platform accessibility bindings, and a configured DeepSeek credential. At any review, inspect `review.json` and supply `decision.json` containing that exact revision, choice, and a reason. A clarification answer is a JSON string in `answer.json`. The updated driver records the desktop's own isolation status before sending the question and stops before submission if unavailable.

For Windows package trials, use `--clean-windows-profile` in a disposable Windows account or VM snapshot with a working native Sandbox alias and no existing Shell Agent state. Start each case from a clean profile. The driver keeps the real `LOCALAPPDATA` and refuses an existing Shell Agent data directory. A separate `--windows-source` diagnostic can launch exported candidate source with a private application database, settings file and test credential name while preserving the real WindowsApps alias. Source diagnostics are excluded from packaged first-submission scores.
