# Chat retrieval baseline

Run `python scripts/compare_chat_rag.py` with DEEPSEEK_API_KEY set. Each case uses a fresh session and the same prompt twice with deepseek-flash. The Linux cases supply the target platform to the chat interface on the Windows test host. Grade the requested parameters and the explanation separately. These are three smoke cases with one sample per setting.

| Input | Without retrieval | With retrieval | Seconds off / on |
| --- | --- | --- | --- |
| BusyBox file sizes without find -printf | Used find -type f and batched stat -c | Same command | 4.63 / 2.53 |
| Recursive hidden and ordinary files under logs[1] | Correct literal path, file, recursion and force options | Same options, also noted access limits | 2.60 / 2.37 |
| Stable Git status with NUL paths and all untracked files | Correct options, but claimed -z suppresses rename display and answered the English question in Chinese | Correct options and explanation in English | 2.59 / 2.77 |

All six answers included the requested parameters. The Git manual describes how rename entries are represented under -z. One explanation improved and no parameter regression appeared in these samples. The timings include provider latency. This comparison measures proposals and answers, not end-to-end execution success.
