"""Measure a reviewed Windows Sandbox text export from the installed package."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from shell_agent.planner import DEEPSEEK_MODEL, plan_task
from shell_agent.state import State
from shell_agent.tasks import run_command
from shell_agent.windows_sandbox import GUEST_EXPORT, POWERSHELL


def measure(with_planner):
    if sys.platform != "win32":
        raise SystemExit("This measurement requires Windows Sandbox.")
    result = {"os": platform.platform(), "python": platform.python_version(), "events": []}
    if with_planner:
        started = perf_counter()
        proposal = plan_task("Show the installed Git version.", DEEPSEEK_MODEL)
        result["separate_planner_probe"] = {
            "model": DEEPSEEK_MODEL, "seconds": round(perf_counter() - started, 3),
            "operation": proposal.operation,
        }
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        folder = root / "workspace"
        folder.mkdir()
        target = folder / "report.txt"
        command = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                   f"[IO.File]::WriteAllText('{GUEST_EXPORT / target.name}', 'timing')"]
        state = State(root / "state")
        try:
            run = state.start(folder)
            start = perf_counter()
            details = {}
            messages = []

            def stamp(event):
                result["events"].append({"event": event, "elapsed_seconds": round(perf_counter() - start, 4)})

            def show(message):
                nonlocal details
                messages.append(message)
                if message.startswith("{"):
                    details = json.loads(message)
                elif message.startswith("Starting a fresh"):
                    stamp("vm_start")
                elif message.startswith("Sandbox ready"):
                    stamp("runner_start")
                elif message.startswith("Command runner returned"):
                    stamp("shutdown_start")
                elif message.startswith("Exit 0"):
                    stamp("vm_stopped_result_read")

            def confirm(prompt):
                if prompt.startswith("Run once?"):
                    stamp("execution_review_open")
                    valid = (details.get("executable") == str(POWERSHELL)
                             and details.get("arguments") == command[1:]
                             and details.get("policy") == "isolated"
                             and details.get("destination") == str(target))
                    stamp("execution_review_decided")
                else:
                    stamp("publication_review_open")
                    valid = (details.get("destination") == str(target)
                             and details.get("sha256") == sha256(b"timing").hexdigest()
                             and details.get("size") == 6)
                    stamp("publication_review_decided")
                return valid

            code = run_command(run, command, confirm, show, lambda *_: None, export_name=target.name)
            stamp("workflow_returned")
            result.update(exit_code=code, verified=code == 0 and target.read_bytes() == b"timing"
                          and list(folder.iterdir()) == [target])
            if code:
                result["last_message"] = messages[-1]
        finally:
            state.db.close()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-planner", action="store_true", help="Time a separate live read-only planning turn")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = measure(args.live_planner)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data))
    raise SystemExit(0 if data["verified"] else 1)
