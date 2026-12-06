"""Run local tasks with a caller-supplied review and output interface."""
import json
from pathlib import Path
import subprocess

import psutil

from .execution import Denied, execute, propose
from .listeners import export_report, snapshot


def review(run, operation, details, prompt, confirm):
    spec = run.review(operation, details)
    return run.decide(spec, confirm(prompt))


def run_command(run, command, confirm, show, write):
    op = "git_status" if command[:2] == ["git", "status"] else "git_version"
    try:
        proposal = propose(command, run.workspace)
    except (ValueError, FileNotFoundError) as error:
        event = "denied" if isinstance(error, Denied) else "unsupported"
        run.transition("planning", event, event, done=True)
        show(str(error))
        return 2
    show(json.dumps(proposal.details(), indent=2))
    show("Expected effect: " + ("inspect repository status." if op == "git_status"
                                else "display the installed Git version."))
    if not review(run, op, proposal.details(), "Run once? [y/N] ", confirm):
        show("Cancelled.")
        return 1
    try:
        result, event = execute(proposal, run)
    except (OSError, Denied, subprocess.TimeoutExpired) as error:
        run.transition("running", "failed", "launch_failed", op, done=True)
        show(str(error))
        return 1
    phase = ("failed" if result.returncode else "completed") if event == "exited" else event
    run.transition("running" if event == "exited" else "cancelling", phase, event, op,
                   result=result.returncode, done=True,
                   output=(result.stdout + result.stderr).decode(errors="replace"),
                   context=op if phase == "completed" else None)
    write(result.stdout, result.stderr)
    return {"cancelled": 130, "timed_out": 124}.get(event, result.returncode)


def listeners(run, filename, confirm, show):
    if filename is not None and (Path(filename).name != filename or
            any(c in filename for c in "/\\:\x00") or Path(filename).suffix.lower() != ".json"):
        run.transition("planning", "invalid", "invalid", done=True)
        show("Choose a new .json filename in the current directory.")
        return 2
    show("Inspect local IPv4 and IPv6 TCP listeners and visible process names.")
    if not review(run, "listeners", {}, "Collect snapshot? [y/N] ", confirm):
        return 1
    try:
        report = snapshot()
    except (OSError, psutil.Error) as error:
        run.transition("running", "failed", "failed", "listeners", done=True)
        show(str(error))
        return 1
    output = json.dumps(report, indent=2)
    run.transition("running", "collected" if filename else "completed", "collected",
                   "listeners", done=not filename, output=output, context="listeners")
    show(output)
    if not filename:
        return 0
    destination = run.workspace / filename
    show("Create a new report at " + json.dumps(str(destination)))
    if not review(run, "export", {"destination": str(destination)}, "Export this snapshot? [y/N] ", confirm):
        return 1
    try:
        export_report(report, destination)
    except (OSError, ValueError) as error:
        run.transition("running", "failed", "failed", "export", done=True)
        show(str(error))
        return 1
    run.transition("running", "completed", "exported", "export", done=True)
    show("Report exported.")
    return 0


def natural_task(run, request, model, confirm, show, write):
    from openai import OpenAIError
    from .planner import plan_task

    try:
        plan = plan_task(request, model, previous=run.context(), session=run.session)
    except (OpenAIError, ValueError) as error:
        run.transition("planning", "failed", "planning_failed", done=True)
        show(f"Planning failed ({type(error).__name__}). Check the API key, model, and response.")
        return 2
    if plan.operation == "clarify":
        run.transition("planning", "clarification_required", "clarification_required", done=True)
        show(plan.message)
        return 2
    if plan.operation == "complete":
        run.transition("planning", "failed", "unverified_completion", done=True)
        show("Cannot verify task completion without observed step results.")
        return 2
    if plan.operation == "unsupported":
        run.transition("planning", "unsupported", "unsupported", done=True)
        show("Supported tasks: show Git version, inspect Git status or list local TCP listeners.")
        return 2
    if plan.operation == "listeners":
        return listeners(run, plan.filename, confirm, show)
    return run_command(run, ["git", "status" if plan.operation == "git_status" else "--version"],
                       confirm, show, write)
