# Local TCP listener snapshot

Use this workflow on Windows or Linux to see which local TCP endpoints are listening at the time of inspection. The snapshot includes IPv4 and IPv6 and adds process information when the current account can see it.

## Prerequisites and tool selection

Install Shell Agent and run it from the workspace where the report should be saved. The built-in inspection uses the installed `psutil` dependency and the current account's visibility. Natural-language tasks require `DEEPSEEK_API_KEY`. The direct `listeners` subcommand works without a model.

```text
shell-agent listeners
shell-agent listeners --export ports.json
shell-agent task "List local TCP listeners and save the result to ports.json"
shell-agent task --stepwise --expect-report ports.json "Export the local TCP listener snapshot"
```

The planner operation is `listeners`. Omit `filename` for terminal-only output. Use a new `.json` basename for an export, such as `ports.json`. In a stepwise task, `--expect-report` supplies the required filename and requires a verified export from the current run. The tool collects the whole local TCP listener snapshot and has no port, UDP, or remote host parameter.

## Review and verify

1. Confirm **Collect snapshot?** to inspect the host. Inspect the returned records.
2. For an export, review the workspace destination and confirm **Export this snapshot?**. The executor verifies the staged JSON against the collected snapshot before publishing.
3. Check the result with `python -m json.tool ports.json`. The report should match the displayed snapshot. Check `observed_at` for the UTC observation time and each row for `family`, `address`, `port`, `pid`, and `process`.

## Common outcomes

- An empty `listeners` array is a successful snapshot if collection succeeded. An inspection error stops the task and produces no snapshot to export.
- On Windows, unavailable process metadata is represented by null fields. On Linux, a snapshot from a non-root account is marked partial because endpoint visibility can be limited. On both platforms, `partial` also signals that some process names could not be resolved.
- Collection and export have separate approvals. Declining export leaves the snapshot visible in the terminal. A destination that already exists is preserved, including when it appears after review. Choose a fresh basename and review it again.
- A handled interrupt before publication removes the staged report. A report already published remains complete. Host listener inspection is unavailable under the selected command isolation profile.

## Planning reference

Use the local snapshot for questions about TCP ports listening on this computer. A request to inspect a remote host or UDP needs a different workflow. When the user asks for an export, collection and publication are separately reviewed within the same listener step.

An empty listener list can be a successful inspection. Partial results and missing process metadata reflect limited visibility. For a report request, verify the named JSON was published in the current run. Declined exports and destination conflicts produce no new report.
