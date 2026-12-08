# Local log archive

Use this workflow on Windows or Linux to package recent log files from the current working directory into one local ZIP while keeping the original files.

## Prerequisites and tool selection

Install Shell Agent, set `DEEPSEEK_API_KEY`, and run the task from the directory containing the logs. The current account needs read access to the selected logs and permission to create the ZIP in that directory. Use the normal task mode for this workspace write.

```text
shell-agent task --stepwise "Archive the last 24 hours of logs as logs.zip"
```

The planner operation is `log_archive`. Give the lookback duration in whole hours and choose a new `.zip` basename. The planner uses `logs.zip` when the request omits a filename. In stepwise mode, the executor verifies that the current step published the proposed ZIP before the planner can continue or summarize the result.

Selection includes regular `.log` files directly in the working directory, including uppercase extensions. Symbolic links, hard-linked files, Windows reparse points, and subdirectories are excluded. The inclusive UTC window uses file modification times, from the review time minus the requested duration through the review time. Requests to filter entries by timestamps inside a log require a different workflow.

## Review and verify

1. Check the UTC time window, selected filenames and destination in the preview. Confirm **Archive these files?** once.
2. Compare `python -m zipfile -l logs.zip` with the approved file list. Run `python -m zipfile -t logs.zip` to check integrity. The executor also checks the entries, sizes and CRCs before publication.
3. Confirm the source files still exist. The ZIP stores the original file bytes. An instruction-like line inside a log stays in the archive as data and is never sent to the planner by this workflow.

## Common outcomes

- No eligible files means no approval prompt and no archive. Check the working directory, file extension and modification time.
- An existing ZIP is preserved, including when it appears after approval. Choose a fresh filename.
- If the selected files change after review or while the archive is being written, rerun the task to review the new selection.
- Declining or cancelling before publication leaves no finished ZIP. Workspace archive publication is unavailable under the selected command isolation profile.

## Planning reference

Use the local archive to package recent whole log files directly in the workspace. A request for the past two days uses a 48-hour lookback. The window uses file modification time. Requests for recursive selection, log tailing or filtering individual log lines need a different workflow.

Check the approved time window and file selection. No matches produce no archive. Changed files require a new review, and output conflicts preserve the existing ZIP. Verify that the requested ZIP was published with the approved entries. Its log contents stay local as data.
