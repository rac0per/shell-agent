# Reference workflow retrieval comparison

## Retrieval and index behavior

The planner searches the user's overall goal on each planning turn. Pending built-in operations and requested reports raise the rank of their procedure. Finished operations lose rank while remaining eligible. These signals come from the current run's typed criteria and verified results. Raw command output and conversation history are excluded from the search query.

The planner receives each selected **Planning reference** section in full. The CLI and desktop display its source under `Planning references`. These sections stay with the model request. The in-memory planner index validates its replacement corpus and compiles its matchers before swapping the active entries. The regression test rejects a candidate after a valid first entry and confirms that both active procedures are still searchable. It then activates a valid replacement.

The ranking probe used all eight expected steps from the six end-to-end cases. The expected procedure was first for 6/8 steps with keyword ranking and 7/8 when category hints were enabled. The ranking improved specifically on the archive step after TCP export. Both methods kept the correct procedure among the two returned notes for 8/8 steps. The first step of the archive-first compound case still ranked the listener procedure first. Categories are therefore ranking hints and do not filter candidates.

## Live end-to-end comparison

On 2026-12-08, Windows ran `deepseek-flash` using the same base planner prompt, reviewed executor, model configuration, fixtures, and output checks in all three arms. The baseline arm uses goal-only retrieval with the previous short notes. The section-based arm uses the task goal and pending operations with complete procedure sections. Each of the six English and Chinese cases ran three times per arm with rotated order.

The TCP collector used a fixed synthetic empty snapshot for comparability. The normal executor processed approvals and wrote JSON and ZIP artifacts in temporary workspaces. The grader checked that the actual tool sequence, filenames and lookback hours matched the request. Completion required a successful exit and the full expected artifact set, with exact fixture contents and intact source logs.

| Metric | RAG off | Previous RAG | Section-based RAG |
| --- | ---: | ---: | ---: |
| Correct operations and parameters per task | 16/18 | 18/18 | 18/18 |
| Verified task completion | 16/18 | 18/18 | 18/18 |
| Median end-to-end time | 2.71 s | 2.82 s | 2.82 s |
| Difference in median from RAG off | — | +0.11 s | +0.12 s |
| Median paired time difference from RAG off | — | +0.01 s | −0.12 s |

Both failures with RAG off returned success after the first operation of a two-step request. The artifact check caught the missing second file. The final trial set showed a ranking improvement with section-based retrieval and equal task accuracy for the two retrieval arms. Timing includes model calls and artifact generation. Runs may make different numbers of model calls.

A follow-up added a local completion gate for multiple requested built-in artifacts. A scripted regression reproduced the early-success bug and verifies that a narrowed criterion cannot end the task after one file. A live follow-up with one repeat per case verified all 18 tasks, including both two-step orders in all three modes.

An exploratory 54-run comparison injected the entire operator guide and produced two failures with section-based retrieval. One first proposal was invalid and one asked to clarify an already explicit sequence. The final variant uses dedicated planning sections and an explicit instruction, shared across all arms, to advance clear multi-operation requests one step at a time. The final table uses the re-run with that configuration.

## Reproduce

Run `python scripts/compare_workflow_rag.py --ranking-only` for the ranking probe. With `DEEPSEEK_API_KEY` set, run `python scripts/compare_workflow_rag.py` for the three-arm comparison. It prints one JSON record per run with the mode, case, plan, verification result, elapsed time and reported sources.
