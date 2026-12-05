"""Compare chat retrieval on fixed inputs without executing generated proposals."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from shell_agent.chat import chat
from shell_agent.retrieval import retrieve
from shell_agent.state import State

# Case IDs and grading criteria are documented in docs/chat-rag-baseline.md.
CASES = [
    ("busybox", "Linux", "Linux file sizes and find implementations", [
        "BusyBox find lacks -printf. List regular files under logs with byte sizes; stat -c is available."]),
    ("literal-path", "Windows", "PowerShell filesystem enumeration", [
        "递归列出名为 logs[1] 的目录里的隐藏文件及普通文件，只列文件。"]),
    ("git-script", "Linux", "Git status for scripts", [
        "Which git status options give stable machine output, NUL path separators and individual untracked files?"]),
    ("git-paraphrase", "Windows", "Git status for scripts", [
        "最近改了哪些文件，还没有提交"]),
    ("log-linux", "Linux", "GNU tail and log rotation", [
        "Read the last 20 lines of app.log and keep reading after the file is renamed and recreated. GNU coreutils is available."]),
    ("log-windows", "Windows", "PowerShell log tailing", [
        "用 PowerShell 打印 app[1].log 尾部的 20 行，然后保持打开，看到新追加的行。"]),
    ("follow-up", "Linux", "Linux file sizes and find implementations", [
        "递归找出当前目录下最大的 5 个文件，显示路径和字节大小。", "只看 logs 目录下的 .log 文件，改成 12 个。"]),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrieval-only", action="store_true", help="Score reference hits without an API key")
    parser.add_argument("--hybrid", action="store_true", help="Include the local embedding backend")
    args = parser.parse_args()
    backends = ["keyword", "hybrid"] if args.hybrid else ["keyword"]
    hits = dict.fromkeys(backends, 0)
    first_hits = dict.fromkeys(backends, 0)
    total = 0
    if args.hybrid:
        from shell_agent.retrieval import semantic_index

        start = monotonic()
        semantic_index()
        print(f"Hybrid initialization seconds: {monotonic() - start:.2f}", flush=True)
    for case, system, expected, questions in CASES:
        for turn, question in enumerate(questions, start=1):
            total += 1
            previous = questions[turn - 2] if turn > 1 else None
            for backend in backends:
                start = monotonic()
                notes = retrieve(question, system, hybrid=backend == "hybrid", previous_question=previous)
                titles = [note["title"] for note in notes]
                hit = expected in titles
                hits[backend] += hit
                first_hits[backend] += titles[:1] == [expected]
                print(f"{case}/{turn} {backend} hit={hit} ms={(monotonic()-start)*1000:.1f} sources={titles}",
                      flush=True)
        if args.retrieval_only:
            continue
        for backend in ["off", *backends]:
            with TemporaryDirectory() as folder:
                state = State(Path(folder))
                try:
                    print(f"{case} RAG={backend}", flush=True)
                    start = monotonic()
                    with patch("platform.system", return_value=system), patch(
                            "builtins.input", side_effect=[*questions, "/exit"]):
                        if chat(state, rag=backend != "off", hybrid=backend == "hybrid"):
                            raise SystemExit(1)
                    print(f"Seconds: {monotonic() - start:.2f}", flush=True)
                finally:
                    state.db.close()
    for backend, count in hits.items():
        print(f"{backend} source hits at 1: {first_hits[backend]}/{total}; at 2: {count}/{total}")


if __name__ == "__main__":
    main()
