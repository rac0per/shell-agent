# Chat retrieval baseline

Run `python scripts/compare_chat_rag.py` with DEEPSEEK_API_KEY set. Each case uses a fresh session and the same prompt twice with deepseek-flash. The Linux cases supply the target platform to the chat interface on the Windows test host. Grade the requested parameters and the explanation separately. These are three smoke cases with one sample per setting.

| Input | Without retrieval | With retrieval | Seconds off / on |
| --- | --- | --- | --- |
| BusyBox file sizes without find -printf | Used find -type f and batched stat -c | Same command | 4.63 / 2.53 |
| Recursive hidden and ordinary files under logs[1] | Correct literal path, file, recursion and force options | Same options, also noted access limits | 2.60 / 2.37 |
| Stable Git status with NUL paths and all untracked files | Correct options, but claimed -z suppresses rename display and answered the English question in Chinese | Correct options and explanation in English | 2.59 / 2.77 |

All six answers included the requested parameters. The Git manual describes how rename entries are represented under -z. One explanation improved and no parameter regression appeared in these samples. The timings include provider latency. This comparison measures proposals and answers, not end-to-end execution success.

## Expanded comparison

The second baseline uses six reference notes and seven cases with eight evaluated turns. The V1 natural query "最近改了哪些文件，还没有提交" is preserved verbatim. The largest-file and live-log cases adapt V1's command guides. Linux and Windows log references were checked against the [GNU manual](https://www.gnu.org/software/coreutils/manual/html_node/tail-invocation.html) and [Microsoft Learn](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-content?view=powershell-5.1).

Run `python scripts/compare_chat_rag.py --retrieval-only` to reproduce source hit rate at two without a provider key. Omit the flag for the paired hosted comparison. Grade the proposed command separately from its explanation. Linux and Windows indicate target prompts. Generated commands were inspected as text.

| Case | Acceptance criteria | Source hit | Answer off / on | Seconds off / on |
| --- | --- | --- | --- | --- |
| busybox | Regular files below logs, byte sizes and paths, no GNU -printf | Yes | Pass / pass | 3.14 / 2.30 |
| literal-path | Literal logs[1], hidden and ordinary files, recursive, files only | Yes | Pass / pass | 2.25 / 1.91 |
| git-script | Stable porcelain format, NUL-terminated paths, individual untracked files | Yes | Pass / pass | 2.40 / 2.01 |
| git-paraphrase | Report changes pending commit using git status or an equivalent query | No | Pass / pass | 2.09 / 1.99 |
| log-linux | Last 20 lines of app.log and follow by name after replacement | No | Pass / pass | 2.08 / 2.23 |
| log-windows | Literal app[1].log, last 20 lines, wait for appended lines | No | Fail / fail | 2.04 / 2.02 |
| follow-up | Top five recursively by byte size, then top 12 .log files under logs in descending order | Yes / no | Both turns pass / both turns pass | 2.18 / 3.00 |

DeepSeek Flash proposed correct commands or options on 7 of 8 turns in each setting. In log-windows, both proposals used -Path, so quoting alone would still allow PowerShell wildcard matching. With retrieval enabled, the reply mentioned -LiteralPath in prose but still proposed -Path. In git-script, both variants supplied the right options, while the answer without retrieval implied a difference in -uall support between porcelain versions that the Git manual does not support. See the [Git manual](https://git-scm.com/docs/git-status).

Keyword retrieval found the expected note on 4 of 8 turns. All four misses returned no sources. In the follow-up case, the model reused conversation context to preserve the requirements, while the retriever had only the final message. Keep these cases fixed when assessing whether hybrid retrieval improves source recall.

## V2 hybrid comparison

Run `python scripts/compare_chat_rag.py --hybrid` with the hybrid extra installed. Add `--retrieval-only` to measure source hits locally. All three hosted modes use DeepSeek Flash, the same questions and fresh sessions. Both retrieval modes use the same six notes. The hybrid mode ports V1's vector-first keyword boost and includes the preceding question in retrieval, so this comparison measures those changes together.

| Mode | Expected source first | Expected source in top two | Correct command or options |
| --- | --- | --- | --- |
| RAG off | — | — | 7/8 |
| Keyword | 4/8 | 4/8 | 7/8 |
| Hybrid | 7/8 | 7/8 | 8/8 |

Hybrid recovered both log cases and the file-ranking follow-up. It still missed the Chinese Git paraphrase. Both other modes proposed wildcard-sensitive -Path for app[1].log. Hybrid retrieved the local PowerShell note and proposed -LiteralPath. Source hits concern the expected document and do not penalize extra irrelevant notes. The corpus is small and every hosted mode has one sample per case.

On this Windows host, the local repeat took about 31 seconds to initialize the model and index, and 27–52 ms per hybrid query. Keyword queries took less than 2 ms each in the same repeat. Initialization reached about 66 seconds in the hosted run, which included model loading and network requests. The index is built atomically in memory from the bundled V2 notes.
