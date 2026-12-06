"""Resolve and execute the supported Git operations without a shell."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess


class Denied(ValueError):
    pass


@dataclass(frozen=True)
class Proposal:
    executable: Path | str
    arguments: tuple[str, ...]
    cwd: Path

    def details(self):
        return {"executable": str(self.executable), "arguments": self.arguments,
                "cwd": str(self.cwd), "mode": "direct"}


def propose(command, cwd):
    if not command:
        raise ValueError("Enter an executable and its arguments.")
    requested = Proposal(command[0], tuple(command[1:]), cwd)
    args = requested.arguments
    if requested.executable == "git" and args[:1] == ("clean",):
        raise Denied("Denied: deleting untracked files is outside the approved operations.")
    if requested.executable == "git" and args[:1] == ("status",) and all(arg in {
        "--short", "-s", "--branch", "-b", "--porcelain", "--porcelain=v1",
        "--untracked-files=no", "--untracked-files=normal", "--untracked-files=all"
    } for arg in args[1:]):
        args = ("--no-optional-locks", "-c", "core.fsmonitor=false", "status", "--ignore-submodules=all", *args[1:])
    elif requested.executable != "git" or args != ("--version",):
        raise ValueError("Requested command: " + json.dumps(requested.details()) +
                         "\nUnsupported by local execution policy. No process started.")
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
