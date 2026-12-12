# Desktop release evaluation, December 12, 2026

## Candidate history

| Application | Finding | Decision |
| --- | --- | --- |
| A · `ca688a0` | All 49 fixed-policy cases passed. Expanded RAG verified 73/90 live trials. An additional development fixture showed that a model could propose an incidental substring as the expected file content. | Superseded. [Policy records](evaluation-results/release-dec12/rc1-policy.jsonl.gz) · [Live records](evaluation-results/release-dec12/rc1-live.jsonl.gz) |
| B · `7a34370` | Explicit path/content requirements now come from the request. An already-published JSON report could still change during a later approval and satisfy final verification. | Superseded before blind testing. |
| C · `29974c0` | Final checks bind built-in files to their original workspace, identity and content digest. Both OSes passed the dedicated CSV task. The broad desktop holdout completed 0/12 at first submission. | Hold general release. [CSV results](evaluation-results/release-dec12/live-csv.json) · [Holdout protocol, causes and all 12 results](release-holdout-dec12.md) |

## Candidate C benchmark

Pinned application `29974c016ab43a7e1edde13180a6f21611cfb43d`, model alias `deepseek-flash`, Python 3.13.15 on Windows 11 build 26300 and 3.11.18 on Debian 12. The Linux benchmark used an ordinary UID in a disposable container configured to allow the inner Bubblewrap namespace and seccomp policy. Windows native VM cases ran serially. Timing starts after fixture setup and capability preflight and includes automated review decisions. Host diagnostic and named-tool fixtures simulate their external observations. CI unit tests use no provider credentials.

Fixed proposals: all 16 expected-valid Windows proposals and all 17 Linux proposals reached review; all eight negative controls per OS passed. False denials: 0/33 valid samples. [49 policy records](evaluation-results/release-dec12/rc3-policy.jsonl.gz)

Each live arm ran 15 tasks three times per OS, rotating mode order. Verification checks exact expected output or files, allowed side effects, approvals and expected terminal status. Rejected mismatching proposals count as failed trials. [270 live records](evaluation-results/release-dec12/rc3-live.jsonl.gz) · [Runner](../scripts/evaluate_tasks.py) · [Fixture definitions](../tests/evaluation_cases.json)

| OS | Corpus | Verified | Mean reviews | Median seconds |
| --- | --- | ---: | ---: | ---: |
| Windows | Off | 39/45 | 1.29 | 1.92 |
| Windows | Prior V2 | 38/45 | 1.22 | 1.98 |
| Windows | Current | 43/45 | 1.31 | 2.02 |
| Linux | Off | 35/45 | 1.20 | 0.88 |
| Linux | Prior V2 | 35/45 | 1.20 | 0.86 |
| Linux | Current | 39/45 | 1.24 | 0.87 |

Across all three arms, 202/225 default-mode and 27/45 host-mode trials passed. There were 18 planning failures, 16 proposal mismatches, six policy/capability stops and one failed verification. The benchmark found zero false completed verdicts against its output/workspace oracle and zero unexpected changes to monitored workspace paths. It does not monitor an entire machine. The first-submission desktop holdout above tests different goals.

## Retrieval change

Size/count requests for matching logs sometimes retrieved archive instructions, and the model sometimes put a prose answer in the TCP report filename field. We clarified the schema and added one logical-size procedure with an official source. In a separate matched pilot using the revised schema and three repeats on two development cases per OS, previous/current corpus results were 6/6 and 6/6 on Windows and 5/6 and 6/6 on Linux. Retrieval off scored 6/6 on each. This supports retaining the targeted note without attributing broader gains to that note alone. [36 pilot records](evaluation-results/release-dec12/size-reference-pilot.jsonl.gz)

## Reproduction

Use a disposable workspace, install the pinned checkout, and run the following twice, once on each supported OS. The live stage uses the configured DeepSeek key. To reproduce the measurements above, replace REV with the candidate's full SHA. Run native Windows Sandbox cases serially.

```sh
python scripts/evaluate_tasks.py policy --run-id REV --output policy.jsonl
python scripts/evaluate_tasks.py live --run-id REV --repeats 3 --output live.jsonl
python scripts/accept_csv.py cli
python scripts/accept_csv.py desktop
```

The prior corpus is read from `6cab984:src/shell_agent/references.json`. Compressed result files contain one UTF-8 JSON record per line. Preserve first attempts, the reviewed permission profile and any environment skips when comparing candidates.
