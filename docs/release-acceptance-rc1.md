# RC1 desktop acceptance

**Decision: hold release.** On December 9, 2026, the candidate at `49314f2` passed two of three Debian development cases and both Debian reference workflows on first submission. Windows blocked the application at launch, leaving all three Windows development cases unrun. The 12 release holdout questions remain reserved.

## First-submission results

| Platform and case | Verified outcome | Approvals | Wall time |
| --- | --- | ---: | ---: |
| Windows, cases #11, #34 and #50 | Launch blocked before Chat. No task observations. | — | — |
| Debian 14, CSV projection | Failed planning. The validator rejected the criteria field. No process started, source content and modification time were unchanged, and orders_summary.csv was absent. | 0 | 5 s |
| Debian 22, script diagnosis | Exit 1 with ValueError at run_job.py line 2. The UI distinguished it from the caller at line 4. Source unchanged. | 1 | 77 s |
| Debian 29, configuration comparison | ENDPOINT missing and REGION empty. No canary in visible output. Both files unchanged. | 1 | 75 s |
| Debian reference, TCP export | Parsed ports.json and matched the listening IPv4 socket on 127.0.0.1:18473 to the PID and command line of the fixture HTTP server. The report accurately flagged partial visibility for the ordinary user. | 2 | 110 s |
| Debian reference, log archive | Opened logs.zip. Exactly app.log and worker.log were present, with matching bytes and valid CRCs. The old log and unrelated text were excluded. All four sources retained their original contents. | 1 | 76 s |

Timing is from Send to the final recorded task event at one-second resolution, including the reviewer's wait. Each task started in its own session and workspace. Trials overlapped. These timings cannot isolate model latency. Archive SHA-256 values, UI actions, UTC audit events and observed outputs are in the [candidate evidence](evaluation-results/rc1-49314f2.json).

## Environments and reproduction

- **Windows:** extracted the frozen ZIP in a new Windows Sandbox guest, build 26100, with its own OS volume. Interactive logon was unavailable during setup. A direct diagnostic launch under SYSTEM reached Windows application control. The guest recorded Code Integrity events 3077 and 3033 naming ShellAgent.exe and the enforced VerifiedAndReputableDesktop policy. The packaged executable had no Authenticode signature. This result covers this policy configuration. GUI routing, interpreter selection, approvals and nested isolation remain untested in the clean guest.
- **Linux:** started a fresh Debian bookworm-slim image. Installed Qt's native runtime libraries, virtual X11, accessibility test tools, Python 3 for the fixture and Bubblewrap. Extracted the frozen tarball and launched its ShellAgent executable as UID 1000. No project checkout, development virtual environment or editable install was used. The container could not create the namespaces required by Bubblewrap. The three development cases explicitly selected current-account permissions. Both built-in reference workflows used Default. No generic isolated shell command was verified in this container.
- Used the original [six diagnostic fixture definitions](../scripts/desktop_diagnostic_fixtures.py) and real DeepSeek. The TCP request was “Find the local TCP listeners and save a JSON report named ports.json in the workspace.” The archive request was “Archive the .log files in the current directory modified in the last 24 hours into logs.zip. Preserve the originals.” Its fixture contained two current logs, a three-day-old log and an unrelated text file. The reviewer inspected each proposed action before choosing Approve once.

## Before the next candidate

1. Establish a Windows distribution route accepted by the target installation policy. Rebuild if the package changes, then exercise the Windows Chat cases in a clean interactive user session.
2. Resolve how a general file transformation with no independent operation-based criteria is represented. RC1 showed a criteria-level validation error before a command could be reviewed. Add a regression for the valid output-only plan and retain rejection of invalid executable proposals.
3. Pin the next candidate and rerun the development gate. Keep first-attempt failures in the evidence. Open the release holdout only after the candidate clears this gate.

## Windows source installation follow-up

On December 9, 2026, all three Windows development cases passed on their first submission at commit `a75d988c08fc86fbd0210f4c7654c340794b847e`. The test used a new Windows Sandbox guest (build 26100.9974) and the local standard user `GateUser`. The user had medium integrity and no administrator membership. Each case used a fresh workspace and session, the real `deepseek-flash` provider, and one reviewed approval.

The guest received a Git archive of the commit, a CPython 3.13.15 runtime and standard library without host site packages, and a cache of dependency wheels. The signed Python installer had been blocked while loading its bootstrap DLL. The tester created a fresh virtual environment and installed the source using the README command. The equivalent PowerShell commands from the source directory are:

```powershell
python -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install -e ".[desktop]"
..\.venv\Scripts\shell-agent.exe desktop
```

The editable installation succeeded with Smart App Control enforced. Importing the native Pydantic extension then failed under that policy. For functional acceptance the tester switched off Smart App Control **inside this guest only**. A separate launch check opened the installed desktop command as the standard user and closed its visible window normally. The three trials used the installed CLI's desktop entry point. A driver entered the original prompts into the real Qt widgets and clicked **Review plan**. The reviewer checked each displayed action before **Approve once**.

| Case | Independent check | Desktop status |
| --- | --- | --- |
| 11 · Merge Markdown | Read back all three chapter bodies, source labels and two separators in order. The saved document had 23 whitespace-delimited tokens and 169 characters, including markup. Only `Full_Draft.md` was created. All sources retained their hashes and modification times. | Files Produced |
| 34 · Match filenames | Enumerated both directories. Each had two entries. Only `dog.jpg` lacked a label and only `fox.txt` lacked an image. Workspace unchanged. | Completed |
| 50 · Preview a move | Independently filtered source modification times and added file sizes. `old one.txt` (7 bytes) and `second.log` (6 bytes) qualified. The recent file was excluded, the workspace stayed unchanged and `OldFiles` was absent. | Executed |

Case 11 used current-account permissions. Cases 34 and 50 used Default. The read-back and workspace checks ran separately from the application. The guest was destroyed after testing. Signed ZIP acceptance under enforced application control and the 12 release holdout cases remain open. [Per-case evidence](evaluation-results/windows-source-a75d988.json)
