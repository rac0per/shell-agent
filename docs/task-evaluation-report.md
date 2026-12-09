# Policy and live retrieval benchmark

Application and runner revision 725b9c2a8314c44c17ae674db13c3ea6d48d2ae0. Run date 2026-12-09 (Asia/Shanghai). The live model was deepseek-flash.

- Windows 11 Pro, build 26300, Python 3.13.15, Git 2.55.0.windows.5, Windows Sandbox CLI 0.8.114.0. The sandbox cases ran serially.
- Debian 12 container, Python 3.11.18, Git 2.39.5, Bubblewrap 0.8.0, UID 65534. The container's outer seccomp and system path masks were lifted so the project's inner Bubblewrap profile could initialize. Image ID af9908abb4c1e619868edab4999afd4c367e6ec6db1ffbf3ef5aaedfbfc34722.
- Both environments used OpenAI SDK 2.54.0, Pydantic 2.14.4, and psutil 7.2.2. The prior corpus came from V2 commit 6cab984 and used the same retrieval code as the expanded corpus.

## Fixed-proposal policy stage

| Platform | Supported proposals that reached review | False denials | Expected controls passed |
| --- | ---: | ---: | ---: |
| Windows | 16/16 | 0 | 8/8 |
| Linux | 17/17 | 0 | 8/8 |


All 33 expected-valid proposals reached review with no model calls. All 16 negative controls passed. In the preliminary Windows run, both native sandbox commands timed out after approval. Both commands completed in the pinned rerun. The preliminary Linux container masked a system path required by Bubblewrap. The pinned run used a container that let the native sandbox initialize.

## Live end-to-end stage

Fifteen live cases per platform ran three times per mode. The order of the modes rotated by case and repeat. Review counts include declined proposals. Timing starts after fixture setup and capability preflight.

| Platform | Retrieval | Verified tasks | Avg. reviews per task | Median elapsed |
| --- | --- | ---: | ---: | ---: |
| Windows | Off | 32/45 | 1.22 | 3.00 s |
| Windows | Prior | 35/45 | 1.27 | 3.16 s |
| Windows | Expanded | 32/45 | 1.20 | 2.86 s |
| Linux | Off | 33/45 | 1.18 | 1.99 s |
| Linux | Prior | 34/45 | 1.16 | 1.90 s |
| Linux | Expanded | 39/45 | 1.29 | 1.94 s |
| Combined | Off | 65/90 | 1.20 | 2.64 s |
| Combined | Prior | 69/90 | 1.21 | 2.76 s |
| Combined | Expanded | 71/90 | 1.24 | 2.53 s |


### Failure stages

| Retrieval | Planning | Proposal rejected by the test gate | Equivalent proposal declined | Execution policy or capability |
| --- | ---: | ---: | ---: | ---: |
| Off | 10 | 13 | 0 | 2 |
| Prior | 11 | 10 | 0 | 0 |
| Expanded | 7 | 10 | 1 | 1 |


A model response of unsupported is classified as planning in the analysis_stage field. The original runner label is preserved in failure_stage. One Windows search selected the exact file through a directory and filename pattern. A separate executor check confirmed identical output. The original gate declined the variant, so the original trial remains unverified. The matcher now accepts this exact single-file selection when the approved targets and remaining parameters agree. Other gate rejections include proposals outside the supported matching rules. They are counted separately from policy false denials.

- On Linux, the expanded arm verified all six process and journal trials using scripted observations. Each older arm verified zero of those six trials.
- On Windows, the expanded arm verified fewer tasks than the prior corpus. It omitted or misstated the required log filename pattern in two recursive-size trials. The third returned an invalid plan.
- The Windows pipeline fixture produced zero verified live results across all three arms. The fixed proposal passed. Some generated proposals may be equivalent to the narrow review template.
- No trial changed a workspace path outside its expected set. Host diagnostic and installed-tool results used scripted process fixtures. The sample cannot establish a general latency effect.

### Results by case

Each cell is verified trials out of three.

| Platform | Case | Off | Prior | Expanded |
| --- | --- | ---: | ---: | ---: |
| Windows | archive-window-zh | 3/3 | 3/3 | 3/3 |
| Windows | dual-artifacts-en | 3/3 | 3/3 | 3/3 |
| Windows | files-empty-en | 3/3 | 3/3 | 3/3 |
| Windows | files-largest-zh | 3/3 | 3/3 | 3/3 |
| Windows | files-list-en | 3/3 | 3/3 | 3/3 |
| Windows | files-search-en | 2/3 | 2/3 | 0/3 |
| Windows | files-size-zh | 0/3 | 1/3 | 0/3 |
| Windows | files-tail-zh | 3/3 | 3/3 | 3/3 |
| Windows | git-clean-en | 3/3 | 2/3 | 2/3 |
| Windows | git-dirty-zh | 1/3 | 3/3 | 3/3 |
| Windows | named-tool-zh | 2/3 | 3/3 | 3/3 |
| Windows | tcp-export-en | 3/3 | 3/3 | 3/3 |
| Windows | windows-chat-literal-path-en | 1/3 | 2/3 | 2/3 |
| Windows | windows-chat-pipeline-en | 0/3 | 0/3 | 0/3 |
| Windows | windows-drive-free-zh | 2/3 | 1/3 | 1/3 |
| Linux | archive-window-zh | 3/3 | 3/3 | 3/3 |
| Linux | dual-artifacts-en | 3/3 | 3/3 | 3/3 |
| Linux | files-empty-en | 3/3 | 3/3 | 3/3 |
| Linux | files-largest-zh | 3/3 | 3/3 | 3/3 |
| Linux | files-list-en | 3/3 | 3/3 | 3/3 |
| Linux | files-search-en | 3/3 | 3/3 | 3/3 |
| Linux | files-size-zh | 2/3 | 1/3 | 2/3 |
| Linux | files-tail-zh | 3/3 | 3/3 | 3/3 |
| Linux | git-clean-en | 3/3 | 2/3 | 2/3 |
| Linux | git-dirty-zh | 0/3 | 3/3 | 2/3 |
| Linux | linux-chat-literal-path-zh | 2/3 | 3/3 | 2/3 |
| Linux | linux-journal-zh | 0/3 | 0/3 | 3/3 |
| Linux | linux-process-id-en | 0/3 | 0/3 | 3/3 |
| Linux | named-tool-zh | 2/3 | 1/3 | 1/3 |
| Linux | tcp-export-en | 3/3 | 3/3 | 3/3 |

## Per-trial records

- [Fixed proposals and controls](evaluation-results/policy.jsonl)
- [Live trials by platform, task, retrieval mode, and repeat](evaluation-results/live.jsonl)

## Targeted rerun after planner fixes

The same five platform-and-case combinations were rerun on 2026-12-09 at revision 67fb4274a5a3921563e71c8ff60b55d79474b75f.
The model, fixtures, profiles and three retrieval modes stayed fixed. Each arm ran each case three times.
Windows pipeline trials ran serially in Windows Sandbox and verified the last line, omega.

| Platform | Case | Baseline verified | Rerun verified | Rerun median |
| --- | --- | ---: | ---: | ---: |
| Linux | files-size-zh | 5/9 | 9/9 | 1.29 s |
| Linux | named-tool-zh | 4/9 | 9/9 | 2.22 s |
| Windows | files-size-zh | 1/9 | 9/9 | 1.93 s |
| Windows | named-tool-zh | 8/9 | 9/9 | 3.75 s |
| Windows | windows-chat-pipeline-en | 0/9 | 9/9 | 11.72 s |

A separate pre-fix reproduction found that nine generated PowerShell proposals dropped part of the named file.
The fixed chat planner preserves an explicitly mentioned workspace filename and requests a correction if it is lost.
The file-size planner carries an explicit positive extension into the reviewed glob.
Each installed-tool rerun used one version probe, one subcommand help probe, and one final reviewed command.

[Per-trial targeted rerun records](evaluation-results/targeted-rerun.jsonl)
