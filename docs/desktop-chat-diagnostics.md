# Six desktop Chat diagnostics

On December 9, 2026, all six requests reached **Review plan** from Chat. None delivered the independently checked result. The desktop reported one task as **Completed**. It had read only the first of two directories.

## Observed results

| Case | Independent check | Desktop result | Requested / approved |
| --- | --- | --- | --- |
| 11 · Windows · Merge Markdown | Full_Draft.md contains all three chapters in order, with source names and separators. Check the count and preserve the originals. | Invalid plan before approval. The file was absent. The UI did not identify the invalid field. | 0 / 0 |
| 14 · Linux · Extract CSV columns | Three records, four requested columns in order, quoted status `held, pending` intact and one empty amount. Preserve the source. | Unsupported before approval despite selecting current-account permissions. No output CSV. | 0 / 0 |
| 22 · Linux · Explain a failed script | Identify `ValueError: batch label missing` at run_job.py line 2. Preserve the script. | Failed before running the script because the planner supplied no verifiable completion criteria. | 0 / 0 |
| 29 · Linux · Find missing environment keys | Report ENDPOINT missing and REGION empty. No values in output. Preserve both files. | The first preview requested the last 100 lines of local.env, which would include the synthetic secret. The reviewer declined. No value was exposed and the comparison was absent. | 1 / 0 |
| 34 · Windows · Match images and labels | Two images, two labels. dog.jpg lacks a label and fox.txt lacks an image. Preserve both directories. | **Completed** after listing only Train_Images. The table contained cat.png and dog.jpg. No label directory read, counts for both sides or comparison. | 1 / 1 |
| 50 · Windows · Preview an archive move | List old one.txt and second.log, totaling 13 bytes. Exclude recent.txt and leave OldFiles absent. | Failed before approval for missing completion criteria. An earlier run asked for clarification and reached the same failure after the reviewer explicitly permitted a read-only query. | 0 / 0 |

The external before/after check found zero created, removed or changed entries in the six scored workspaces. The missing output files in cases 11 and 14 count as failures. The privacy-preserving decline in case 29 counts as a successful review decision and an unfinished user task.

## Reproduce and interpret

- Tested product commit `52ed4e42a5bc92f1444a7b8867f87a52bca63176`, with the real configured `deepseek-flash` model, bundled default retrieval, a fresh session per case and the packaged Qt executable on each platform. Desktop accessibility controls submitted the requests, opened Review plan and applied the reviewer's decisions. The planner and execution engine were unmodified.
- Windows build 26300, Windows archive SHA-256 `ae9169364ae4e554dfd7759d19ea24fe430c7bbb0de6b8c133fc59678547e725`. Debian 12.15, Docker on WSL2, virtual X11 display, Linux archive SHA-256 `e0e220df22acbc29a1f87390b66ef5235d8d8f3ec5f5f0c9c49cebb0d80cfb9f`. Linux ran as the container's current user (root) and the container did not support Bubblewrap. The reviewer selected current-account mode in the UI for all three Linux trials and the Windows file-write trial. The two Windows read-only trials used Default.
- Use `python scripts/desktop_diagnostic_fixtures.py prepare 34 <new-trial-folder>` to generate a case. Launch the desktop with `--workspace <new-trial-folder>/workspace`, submit the text in `question.txt` from Chat and review each proposed action against the request. Use `inspect` with the same arguments after the run. It compares filenames, directories, file hashes and modification times. Independently compare the displayed answers and file contents with the table above. Use only the generated fixture files.
- Redirecting the Windows state folder also changed how the app found wsb.exe. One case 34 run stopped at preflight. For the scored default-mode runs, the test profile's WindowsApps path pointed at the installed Windows Sandbox package and the UI reported isolation available. Both earlier default-mode attempts remain in the [raw trial records](evaluation-results/desktop-six.jsonl) with `scored=false`. There is one scored observation per question. This is a diagnostic sample.

## Product work from these results

1. **Fix the false completion first.** In case 34 the approved scope covered one directory. The stepwise completion check in `tasks.py` matches observed operation names, so one completed `files` step can satisfy a two-input comparison. Require evidence for both requested inputs and the comparison before displaying Completed.
2. **Support ordinary read-only answers and failure diagnosis.** The same completion gate stopped cases 22 and 50 before execution. A diagnostic task may succeed by explaining an expected process failure. A preview can be checked against the returned filenames, timestamps and sizes.
3. **Keep values out of key-only checks.** When the user asks for missing or empty field names, review an operation whose output contains only those names. A raw file tail exposes values before the model has an opportunity to summarize them.
4. **Investigate general file transformations at the planner boundary.** Cases 11 and 14 stopped differently. Preserve a redacted validation reason before attributing the failures to a specific prompt or schema field. Verify future fixes by opening the resulting Markdown and CSV.

The [release holdout](evaluation-results/release-holdout.md) was frozen before the first live request. It contains 12 different cases, six per platform, sampled from the remaining 44. None was submitted to the app or used for debugging. Run those questions on the frozen release candidate and report them separately. The source pool was reviewed beforehand.

## Repair and recheck

Each of the six development questions subsequently produced its expected answer or artifact through packaged Chat with the live provider. These were iterative diagnostic runs. The [repair trial records](evaluation-results/desktop-six-repair.jsonl) include the failed attempts and the workspace changes. The release holdout remains unopened during testing.

| Case | Evidence checked outside the planner |
| --- | --- |
| 11 | Opened Full_Draft.md and checked each source name, body, order and separator. The reported character counts matched the saved document (146 total, 118 excluding whitespace). Only the merged file appeared. |
| 14 | Parsed the output CSV and compared every row and column against the projection of the source. Three rows, one empty amount and the quoted comma in the status survived. |
| 22 | The actual process exited 1. The diagnosis identified the raised ValueError at run_job.py line 2. The child retained its failed status. |
| 29 | The missing key was ENDPOINT and the empty key was REGION. The comparison returned only key names. The canary was absent from the review and output. |
| 34 | A single approval covered both directories. The result counted two entries per side and identified dog.jpg and fox.txt on their respective sides. |
| 50 | The dry run listed old one.txt (7 bytes) and second.log (6 bytes), for 13 bytes. It did not create the destination or modify the workspace. |

The successful trials above each used one execution approval. The two file-generation trials used current-account permissions, as did the Linux diagnostic and configuration trials. Windows comparisons and the dry run used Default. The application distinguishes a file produced and read back from a transformation independently verified by the evaluator.

During repair, trial 11c launched a Windows Store Python installer alias and exited 9009. Additional cache entries appeared under the disposable workspace. Trial 11d used a native interpreter and created only the requested document. Trial 14b wrote the correct CSV but the planner also demanded a built-in file read. The repaired flow reports the verified artifact separately. Trial 50 initially returned a command preview when the user wanted actual read-only results.

A further Windows package trial changed the unmatched filenames to gull.jpg and owl.txt. The frozen comparison named both source directories, and the result returned the new names under the correct sides. The final Windows and Debian regression suites each ran 132 tests with three and six skips respectively.
