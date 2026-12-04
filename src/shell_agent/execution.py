"""Direct execution for the initial read-only Git operation."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone


@dataclass(frozen=True)
class Proposal:
    executable: Path
    arguments: tuple[str, ...]
    cwd: Path

    def details(self) -> dict:
        return {"executable": str(self.executable), "arguments": self.arguments,
                "cwd": str(self.cwd), "mode": "direct"}


def propose(command: list[str]) -> Proposal:
    if command != ["git", "--version"]:
        raise ValueError("Unsupported command. This release supports: git --version")
    name = "git.exe" if os.name == "nt" else "git"
    cwd = Path.cwd()
    for directory in os.get_exec_path():
        path = Path(directory)
        if not path.is_absolute() or path.resolve() == cwd:
            continue
        candidate = path / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return Proposal(candidate.resolve(), ("--version",), cwd)
    raise FileNotFoundError("Git was not found in an absolute PATH directory.")


def execute(proposal: Proposal) -> subprocess.CompletedProcess:
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    return subprocess.run(
        [str(proposal.executable), *proposal.arguments],
        cwd=proposal.cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, timeout=10, check=False,
    )


def record(run_id: str, event: str, **fields) -> None:
    if os.name == "nt":
        base = Path(os.environ["LOCALAPPDATA"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    folder = base / "shell-agent"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    entry = {"time": datetime.now(timezone.utc).isoformat(), "run_id": run_id,
             "event": event, **fields}
    with (folder / "audit.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")
