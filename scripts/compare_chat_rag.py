"""Compare hosted chat proposals on identical inputs, without executing any proposal."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from shell_agent.chat import chat
from shell_agent.state import State

CASES = [
    ("Linux", "BusyBox find lacks -printf. List regular files under logs with byte sizes; stat -c is available."),
    ("Windows", "递归列出名为 logs[1] 的目录里的隐藏文件也包含普通文件，只列文件。"),
    ("Linux", "Which git status options give stable machine output, NUL path separators and individual untracked files?"),
]

if __name__ == "__main__":
    for system, question in CASES:
        for enabled in (False, True):
            with TemporaryDirectory() as folder:
                state = State(Path(folder))
                try:
                    print(system, "RAG", enabled, question, flush=True)
                    start = monotonic()
                    with patch("platform.system", return_value=system), patch(
                            "builtins.input", side_effect=[question, "/exit"]):
                        if chat(state, rag=enabled):
                            raise SystemExit(1)
                    print(f"Seconds: {monotonic()-start:.2f}", flush=True)
                finally:
                    state.db.close()
