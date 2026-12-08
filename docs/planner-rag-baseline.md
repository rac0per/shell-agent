# Reference workflow planning comparison

On 2026-12-08, a Windows checkout ran live `deepseek-flash` on eight English and Chinese TCP and log archive requests. The cases reuse requests from the [planner tests](../tests/test_planner.py) and [log archive tests](../tests/test_log_archive.py) and add variations for terminal-only output, an explicit required export, a duration in days, and an alternate duration and ZIP name.

Each request ran three times with retrieval off and three times with the matching workflow guide available through keyword retrieval. The same planner prompt and parameters were used in both arms. Each pair alternated which arm ran first. The script scored the first stepwise proposal against the expected tool, filename, hours, isolation flag, and inferred completion criteria. The explicit expected-report case checked the proposed output filename because the caller already supplies the completion criterion. The proposals were scored without executing them.

| Metric | Retrieval off | Workflow guides |
| --- | ---: | ---: |
| Correct tool | 24/24 | 24/24 |
| Correct parameters | 24/24 | 24/24 |
| Fully correct first proposal | 19/24 | 23/24 |
| Median planner call time | 2.23 s | 2.39 s |

| Case | Retrieval off | Workflow guides |
| --- | ---: | ---: |
| TCP export in English | 3/3 | 3/3 |
| TCP export in Chinese | 1/3 | 3/3 |
| TCP terminal-only | 3/3 | 3/3 |
| TCP explicit required report | 3/3 | 3/3 |
| Log archive in Chinese | 1/3 | 3/3 |
| Log archive in English | 3/3 | 2/3 |
| Log archive with a two-day window | 3/3 | 3/3 |
| Log archive with a custom window and filename | 2/3 | 3/3 |

All six incorrect proposals omitted the inferred criteria. An English archive request dropped one trial with retrieval enabled. The improvement on this sample was in criteria completeness. The latency figures include remote model response time and represent these 48 calls.

To repeat these historical scores, use the script from commit `4b71eb3`. Set `DEEPSEEK_API_KEY` and run `python scripts/compare_planner_rag.py` from an installed checkout. It prints one JSON record per proposal, including the case, arm, plan, scores, and elapsed time.

The current contract allows these single reference steps to omit model-inferred criteria. The executor verifies the specific result from the current step. Without an explicit task-level criterion, the planner receives that evidence and decides whether more steps are needed before summarizing. The current script grades first proposals under this revised contract. Its scores should be interpreted alongside the tool and parameter scores from the historical comparison.

A follow-up on the same eight cases and three trials per arm scored 24/24 in both arms under the revised contract. Both arms also scored 24/24 for tool and parameter selection. This set showed no added planning accuracy from the workflow notes under the revised contract.
