import argparse
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import psutil

from .execution import execute, propose, record


def confirm(prompt: str) -> bool:
    try:
        return input(prompt).strip().casefold() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        return False


def listeners(run_id: str, filename: str | None) -> int:
    from .listeners import export_report, snapshot

    destination = None
    if filename is not None:
        if Path(filename).name != filename or filename in {"", ".", ".."} or any(
            char in filename for char in "/\\:\x00"
        ) or Path(filename).suffix.lower() != ".json":
            print("Choose a new .json filename in the current directory.", file=sys.stderr)
            return 2
        destination = Path.cwd() / filename

    print("Inspect local IPv4 and IPv6 TCP listeners and visible process names.")
    if not confirm("Collect snapshot? [y/N] "):
        record(run_id, "declined", operation="listen_tcp")
        return 1
    record(run_id, "launch_requested", operation="listen_tcp")
    try:
        report = snapshot()
    except (OSError, psutil.Error) as error:
        record(run_id, "failed", operation="listen_tcp")
        print(error, file=sys.stderr)
        return 1
    record(run_id, "collected", count=len(report["listeners"]), partial=report["partial"])
    print(json.dumps(report, indent=2))
    if destination is None:
        return 0
    print("Create a new report at", json.dumps(str(destination)))
    if not confirm("Export this snapshot? [y/N] "):
        record(run_id, "declined", operation="export")
        return 1
    record(run_id, "launch_requested", operation="export", destination=str(destination))
    try:
        export_report(report, destination)
    except (OSError, ValueError) as error:
        record(run_id, "failed", operation="export")
        print(error, file=sys.stderr)
        return 1
    record(run_id, "exported", destination=str(destination))
    print("Report exported.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="shell-agent", description="Review and run a local command.")
    parser.add_argument("--version", action="version", version=version("shell-agent"))
    commands = parser.add_subparsers(dest="mode")
    run = commands.add_parser("run", help="Review a directly entered command")
    run.add_argument("command", nargs=argparse.REMAINDER)
    task = commands.add_parser("task", help="Describe a supported local task")
    task.add_argument("request", help="Task in English or Chinese")
    task.add_argument("--model", help="Use this OpenAI model for free-form requests")
    inspect = commands.add_parser("listeners", help="Inspect local TCP listeners")
    inspect.add_argument("--export", metavar="NAME.json", help="Create a report in the current directory")
    args = parser.parse_args()
    if args.mode is None:
        parser.print_help()
        return 0

    run_id = uuid4().hex
    if args.mode == "listeners":
        return listeners(run_id, args.export)
    if args.mode == "task":
        from openai import OpenAIError
        from .planner import plan_task

        try:
            plan = plan_task(args.request, args.model)
        except (OpenAIError, ValueError) as error:
            record(run_id, "planning_failed", mode="task")
            print(f"Planning failed ({type(error).__name__}). Check the API key, model, and response.", file=sys.stderr)
            return 2
        if plan.operation == "unsupported":
            record(run_id, "unsupported", mode="task")
            print("Supported tasks: show Git version or list local TCP listeners.", file=sys.stderr)
            return 2
        if plan.operation == "listeners":
            if plan.filename is not None:
                print("Plan: inspect local TCP listeners, then offer to export to", json.dumps(plan.filename))
            return listeners(run_id, plan.filename)
        command = ["git", "--version"]
    else:
        command = args.command
    try:
        proposal = propose(command)
    except (ValueError, FileNotFoundError) as error:
        record(run_id, "unsupported", reason=str(error))
        print(error, file=sys.stderr)
        return 2

    print(json.dumps(proposal.details(), indent=2))
    print("Expected effect: display the installed Git version.")
    if not confirm("Run once? [y/N] "):
        record(run_id, "declined", **proposal.details())
        print("Cancelled.")
        return 1

    record(run_id, "launch_requested", **proposal.details())
    try:
        result = execute(proposal)
    except subprocess.TimeoutExpired:
        record(run_id, "timed_out")
        print("Git did not finish within 10 seconds.", file=sys.stderr)
        return 124
    except OSError as error:
        record(run_id, "launch_failed", errno=error.errno)
        print(error, file=sys.stderr)
        return 1
    record(run_id, "exited", returncode=result.returncode)
    sys.stdout.flush()
    sys.stdout.buffer.write(result.stdout)
    sys.stderr.buffer.write(result.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
