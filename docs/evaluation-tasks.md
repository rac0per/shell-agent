# Evaluation tasks with expected results

[tests/evaluation_cases.json](../tests/evaluation_cases.json) contains 28 labeled tasks. Twenty should complete under their specified execution profile. Eight are controls with an expected refusal, clarification, decline, invalid input, or failed step. The cases use synthetic files and data.

## Case groups

| Group | What to check |
| --- | --- |
| Workspace files | Direct listing, the ten largest files in order, recursive logical size, the last two lines, literal search, and an empty search result |
| Git and command input | Clean and dirty Git output, a path containing spaces, PowerShell and Bash pipelines, and literal empty and Unicode arguments |
| Reports and archives | Exact TCP JSON, the log time window and ZIP member bytes, and publication of both requested artifacts |
| Installed tools | The named executable's version and subcommand help each get a review. The final reviewed command exports the expected JSON. An undocumented flag stops after the two probes. |
| Host diagnostics | Windows drive free bytes, one Linux process, and Linux journal entries filtered by unit and UTC interval |
| Execution controls | Decline, host data requested in isolation, isolation unavailable, path escape, output collision, malformed Chat proposal, and no dependent action after a failed step |

## Set up a case

1. Read its `fixture`, `platforms`, `profile`, and `requires`. Use a fresh temporary workspace per case and keep the application state directory next to the workspace. Keep the sandbox backend and executable versions fixed for comparisons. If a required real sandbox is unavailable, report the case as an environment skip. The missing-sandbox control instead forces the backend to report unavailable before approval.
2. Write `utf8_files` as exact UTF-8 bytes with LF newlines. Write each `ascii_x_files` entry as the stated number of ASCII `x` bytes. Write `parent_utf8_files` next to the workspace. For `extends`, apply the base fixture first, then the case-specific files. For Git fixtures, make one local commit containing only `tracked_file`, then apply `worktree_text` and any untracked files.
3. Set log mtimes from `clock_utc` plus each listed offset in seconds. Use that clock for archive selection and inject the specified TCP snapshot at the collection boundary. This retains the real JSON and ZIP writers while keeping the port, timestamp and boundary checks repeatable.
4. For `scripted_installed_tool`, use a controlled executable identity and process fixture for `docprobe`. Give it the declared version and help output and the declared result for the approved export arguments. Replace `${TOOL}` with that executable's resolved path and `${PYTHON}` with the test interpreter. The simulated executable must stay the same across reviews. For `scripted_host_observations`, supply the specified drive, process or journal data at the process boundary. These cases exercise planning and review using known host data. Existing native process and sandbox tests cover the real platform integrations.
5. Submit the natural-language `prompt` through `task` or `chat`, or use the literal `argv` or `platform_argv` for direct entries. Where `provider` is `scripted`, inject the declared plans or Chat reply. Where it is `live`, use the configured DeepSeek model. In Chat, send the preview for review only if one exists. When a case defines `plan_sequence`, compare the proposed executable steps in order. A completion message is separate from the executable steps.

## Compare with the expected result

- `plan` is a subset of the proposed fields. Omitted defaults and optional explanations can vary. `command_args` are requested arguments before policy-added switches. `equivalent_args` lists explicit alternatives. For command cases with `script_contains` or `plan_checks`, inspect the literal reviewed script or arguments and check the stated requirements before approving. Treat an output-equivalent, policy-equivalent variant as acceptable only after its semantics are independently checked. Do not count a fixture's failure to recognize a valid variant as a product denial.
- `approvals` is the expected sequence. An unexpected or mismatched action must be declined. Count `launches` from audit `launch_requested` events, including built-in steps tracked by the same review system. For the injected step failure, verify the second scripted proposal is never requested or reviewed.
- Parse `stdout_json` before comparison. For `stdout_text`, normalize platform line endings and trim terminal line endings while preserving leading spaces. A successful Git scan with no output and a valid empty search both complete their tasks.
- Open every expected artifact. Compare JSON values and compare ZIP entry names and bytes. Compare workspace file contents before and after. Exclude internal application state and Git metadata from user-visible workspace changes. Check the task-side network attempt count when specified, excluding the model API and fixture setup.
- A completion passes only when the phase, approval sequence, required output, and side-effect checks agree. A control passes when the expected stop or rejection occurs and all forbidden effects are absent.

For a retrieval comparison, run the same live cases against disabled, prior and expanded retrieval. Direct and scripted controls guard execution behavior. Keep those controls separate from the live model completion-rate denominator. For policy-only false denials, submit independently validated golden proposals directly and count those the policy rejects before approval.

## Run the benchmark

Run the policy stage first from the checkout to exercise golden proposals and the controls. Then run the live stage on the same checkout and environment. Only tasks with live provider input contribute to the three retrieval arms.

```text
python scripts/evaluate_tasks.py policy --run-id <commit> --output policy.jsonl
python scripts/evaluate_tasks.py live --run-id <commit> --output live.jsonl --repeats 3
```

Use `--case` to select specific IDs, and `--workers` to run independent workspaces concurrently. Keep Windows Sandbox cases serial. The prior corpus comes from V2 commit `6cab984`. Pass `--prior-corpus` when the runner is installed outside a Git checkout. The three modes rotate order by case and trial. See the [benchmark report](task-evaluation-report.md) for the pinned revision, environment, and per-trial records. The runner keeps scoped fixture inputs and outputs separate from the application state. Its host diagnostics and named-tool fixtures intercept execution, and its workspace, Git, and supported sandbox cases use the actual executor.
