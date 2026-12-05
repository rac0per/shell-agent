"""Resolve and execute the supported Git operations without a shell."""
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess


class Denied(ValueError):
    pass


@dataclass(frozen=True)
class Proposal:
    executable: Path
    arguments: tuple[str, ...]
    cwd: Path

    def details(self):
        return {"executable": str(self.executable), "arguments": self.arguments,
                "cwd": str(self.cwd), "mode": "direct"}


def propose(command, cwd):
    if command[:2] == ["git", "clean"]:
        raise Denied("Denied: deleting untracked files is outside the approved operations.")
    if command == ["git", "--version"]:
        args = ("--version",)
    elif command[:2] == ["git", "status"] and all(arg in {
        "--short", "-s", "--branch", "-b", "--porcelain", "--porcelain=v1",
        "--untracked-files=no", "--untracked-files=normal", "--untracked-files=all"
    } for arg in command[2:]):
        args = ("--no-optional-locks", "-c", "core.fsmonitor=false", "status", "--ignore-submodules=all", *command[2:])
    else:
        raise ValueError("Unsupported command. Available commands: git --version, git status.")
    name = "git.exe" if os.name == "nt" else "git"
    for directory in os.get_exec_path():
        path = Path(directory)
        if not path.is_absolute() or path.resolve() == cwd:
            continue
        candidate = path / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return Proposal(candidate.resolve(), args, cwd)
    raise FileNotFoundError("Git was not found in an absolute PATH directory.")


def execute(proposal, run):
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="",
               GIT_TERMINAL_PROMPT="0")
    if "status" in proposal.arguments:
        config = subprocess.run([proposal.executable, "config", "--get-regexp", r"^filter\..*\.(clean|process)$"],
                                cwd=proposal.cwd, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=10)
        if config.returncode != 1:
            raise Denied("Cannot inspect status with external Git filters or unreadable configuration.")
    with subprocess.Popen([proposal.executable, *proposal.arguments], cwd=proposal.cwd, env=env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            stdout, stderr = process.communicate(timeout=10)
        except (KeyboardInterrupt, subprocess.TimeoutExpired) as error:
            run.transition("running", "cancelling", "termination_requested")
            process.kill()
            stdout, stderr = process.communicate()
            timed_out = isinstance(error, subprocess.TimeoutExpired)
            phase = "timed_out" if timed_out else "cancelled"
            return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr), phase
        return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr), "exited"
