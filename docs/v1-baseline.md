# V1 baseline

The replay used Windows 11 build 26200, CPython 3.13.15, the V1 Bash target and archived commit `bb35a7c`. The CLI, classifier and generation results in the local archive matched their Git blobs. The original evaluation host and provider configuration are not recorded in the CSV.

## Archived generation samples

Of 50 saved model outputs, 27 passed the archived sandbox check, 3 failed and 20 were blocked. Replaying only classification on those 20 saved commands produced the following reasons. These are block reasons, not human labels for false denials. No sample commands were executed.

| Observed rule | Original sample ID and first token |
| --- | --- |
| Missing allowed prefix | 5 sed, 8 watch, 9 tar, 16 set, 17 test, 23 last, 26 diff, 28 ln, 32 for, 34 rsync, 38 rsync, 39 systemctl, 42 command, 44 nohup, 45 set, 46 command1, 47 [, 50 rsync |
| Write to protected system path | 12, 40 |

## CLI reproduction

Install `rich` and `python-dotenv` in a test environment. Run `python scripts/v1_baseline.py archive/v1` from the V2 checkout. The script prints the archived block IDs and classifier messages, then starts the actual Rich CLI with a temporary chat store and a recording model in place of the HTTP client.

Enter `new B`, `new C`, `use B`, `delete B`, `session`, `show files`, `git status`, and `exit` on separate lines.

- Deleting B displayed C with ID `cli_122392_c83abe39`. The next session display paired C with B's ID `cli_122392_834404b7`. The recording model received that deleted ID for `show files`.
- With empty working memory, entering `git status` produced a request for previous results before reaching the model. The English substring marker `it` matched `git`.

V2 covers both regressions in `tests/test_cli.py`. Its labeled CLI fixtures use only local operations and run without a model service.
