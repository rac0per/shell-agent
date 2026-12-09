# Windows Sandbox timing and task isolation

On December 9, 2026, Windows 11 Pro build 26300 ran three serial PowerShell reads with Windows Sandbox CLI 0.8.114.0 and Python 3.13.15. Each read used `Get-Content -LiteralPath` on a different file in a three-file temporary project. Each file contained its own short name. The harness checked the exit code and returned text for every read.

| Three reads | Fresh guest per command | One experimental guest per task |
| --- | ---: | ---: |
| Original launcher, one successful pair | 29.28 s | 22.99 s |
| Launcher with a PowerShell readiness check, one successful pair | 36.30 s | 22.01 s |

The fresh-guest arm used the stepwise task engine, a fixed planner, three exact-command approvals, and the normal runner. The experimental arm supplied the same three fixed argument lists serially through the same runner in one guest. It staged one read-only project copy, cleared the old result marker between reads and stopped the guest at the end. The experiment measured reuse costs using trusted inputs. It did not implement interactive approval, cancellation or publication for a shared guest. Timings exclude model latency and human decision time.

| Native phase in the final pair | Fresh guest, steps 1 / 2 / 3 | Shared guest |
| --- | --- | --- |
| Start instance | 1.67 / 1.70 / 1.53 s | 1.51 s |
| Start guest PowerShell and exit | 3.02 / 3.49 / 3.22 s | 3.35 s |
| Invoke runner and return | 6.28 / 6.59 / 6.31 s | 6.56 / 5.10 / 4.73 s |
| Stop instance | 0.88 / 0.77 / 0.71 s | 0.74 s |

Two other trials with the original launcher timed out on a trivial read, once at step three and once at step two. It started the 15-second execution timer as soon as the instance ID was available. The revised launcher allows up to 75 seconds for instance creation and a fixed guest PowerShell readiness check together, then starts a separate 15-second budget for the reviewed runner invocation. Startup, execution and shutdown remain cancellable or bounded. The check costs time on a healthy machine. These samples measure one machine and workload.

## Decision

Keep one guest per approved command. The shared guest saved about 14 seconds in the final comparison. It also retained the earlier command's processes and writable guest state while later commands ran as guest SYSTEM. A later approval could no longer assume a fresh interpreter environment. The current publication path stops the VM before reading and approving the exported bytes. A shared VM would require an independently protected per-step result channel and process cleanup before offering equivalent guarantees. Ordinary read-only workspace file queries use the built-in reader and avoid a VM launch.
