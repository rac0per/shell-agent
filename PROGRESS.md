# Release work log

## 2026-12-12

- Candidate C (`29974c0`) rechecks published report/archive identities and digests. The live matrix passed 82/90 trials with current retrieval and 74/90 with retrieval off. Hosted CI passed on both platforms after a test-only ranking update (`b020453`). [Benchmark results](docs/release-dec12.md)
- The packaged desktop first-submission holdout scored **0/12**, with zero monitored workspace changes and no false verified parent tasks. Default-mode scope decisions and workflow coverage need further work. Keep the holdout failures and fresh-pool results separate. [Case-by-case evidence](docs/release-holdout-dec12.md)


- Candidate A (`ca688a0`) includes the shared task verdict, explicit output list, reviewed CSV projection, scoped HTTPS download and Linux staged publication. Relevant modules are `tasks.py`, `output_files.py`, `csv_projection.py`, `https_fetch.py`, `sandbox.py` and `desktop.py` under `src/shell_agent/`.
- The Windows and Linux fixed-proposal benchmark passed all 49 cases. The expanded-corpus arm passed 73/90 live trials across both OSes. A Windows desktop CSV development trial declined an unexpected first review. A subsequent trial produced the expected bytes through the two reviews. These runs used synthetic input and a real provider.
- Candidate A exposed a task-verification error that the benchmark missed: the model could choose an incidental substring as a file content requirement. Candidate B (`7a34370`) derives explicit file/literal relationships from the user request. A second, independent fixture showed that a previously verified built-in artifact could be modified while another review was pending. Final acceptance must use the corrected candidate.
- Linux packaging needed additional Qt/X11 libraries on a minimal Debian image. The user guide now lists the packages. A Windows code-signing certificate is unavailable. Provider-key rotation requires the account owner. Release evidence and remaining items belong in `CHECKLIST.md`.
