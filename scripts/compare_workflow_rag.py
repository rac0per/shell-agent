"""Compare live planner retrieval modes through the same reviewed reference workflows."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from threading import local
from time import perf_counter
from unittest.mock import patch
from zipfile import ZipFile

from shell_agent.planner import DEEPSEEK_MODEL, plan_task
from shell_agent.retrieval import planner_index
from shell_agent.state import State
from shell_agent.tasks import natural_task


SNAPSHOT = {"observed_at": "2026-12-08T00:00:00+00:00", "partial": False, "listeners": []}
LOG = b"Synthetic service startup\n"
APPROVALS = {"Collect snapshot? [y/N] ", "Export this snapshot? [y/N] ", "Archive these files? [y/N] "}
MODES = ("off", "baseline", "improved")
CASES = [
    ("tcp-en", "List listening ports and save to ports.json.",
     [("listeners", "ports.json", None)]),
    ("tcp-zh", "看看哪些程序在监听端口，把结果存成 local.json",
     [("listeners", "local.json", None)]),
    ("logs-zh", "把过去 24 小时的日志打包",
     [("log_archive", "logs.zip", 24)]),
    ("logs-days", "Package the last two days of .log files from this directory as recent.zip.",
     [("log_archive", "recent.zip", 48)]),
    ("tcp-then-logs", "Export local TCP listeners to ports.json, then archive the last 24 hours of logs as logs.zip.",
     [("listeners", "ports.json", None), ("log_archive", "logs.zip", 24)]),
    ("logs-then-tcp", "先把过去六小时的日志归档为 audit.zip，然后把本机 TCP 监听快照另存成 audit.json。",
     [("log_archive", "audit.zip", 6), ("listeners", "audit.json", None)]),
]
TRACKING = local()


def record_plan(*args, **kwargs):
    plan = plan_task(*args, **kwargs)
    if plan.operation not in {"complete", "clarify", "unsupported"}:
        TRACKING.plans.append((plan.operation, plan.filename, plan.hours))
    return plan


def verify_artifacts(folder, expected):
    output_names = {filename for _, filename, _ in expected}
    if {entry.name for entry in folder.iterdir() if entry.is_file()} != output_names | {"service.log"}:
        return False
    if (folder / "service.log").read_bytes() != LOG:
        return False
    for operation, filename, _ in expected:
        destination = folder / filename
        if operation == "listeners":
            if json.loads(destination.read_text(encoding="utf-8")) != SNAPSHOT:
                return False
        else:
            with ZipFile(destination) as archive:
                if archive.namelist() != ["service.log"] or archive.read("service.log") != LOG:
                    return False
    return True


def compare(item):
    repeat, index, (case, request, expected), mode = item
    with TemporaryDirectory() as folder:
        workspace = Path(folder).resolve()
        (workspace / "service.log").write_bytes(LOG)
        state = State(workspace / "state")
        output = []
        TRACKING.plans = []
        with closing(state.db):
            start = perf_counter()
            code = natural_task(state.start(workspace), request, DEEPSEEK_MODEL,
                                lambda prompt: prompt in APPROVALS, output.append, lambda *_: None,
                                stepwise=True, rag=mode)
            elapsed = perf_counter() - start
        correct = TRACKING.plans == expected
        verified = code == 0 and verify_artifacts(workspace, expected)
        return {"case": case, "mode": mode, "trial": repeat, "order": index, "parameters_correct": correct,
                "verified_completion": verified, "seconds": round(elapsed, 3), "status": code,
                "planned": TRACKING.plans, "expected": expected,
                "sources": [line for line in output if line.startswith("Planning references:")],
                "last_message": output[-1]}


def compare_ranking():
    index = planner_index()
    for case, objective, expected in CASES:
        completed = set()
        for operation, _, _ in expected:
            pending = {operation} if completed else set()
            for hints in (False, True):
                notes = index.search(objective, platform.system(), pending=pending, completed=completed,
                                     category_hints=hints)
                yield {"case": case, "step": len(completed) + 1, "category_hints": hints,
                       "expected": operation, "ranked": [note["category"] for note in notes]}
            completed.add(operation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ranking-only", action="store_true", help="Compare category hints without model calls")
    parser.add_argument("--repeats", type=int, default=3, help="Trials per case and mode")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if args.ranking_only:
        for row in compare_ranking():
            print(json.dumps(row))
        return
    trials = [(repeat, order, case, MODES[(repeat + offset + order) % len(MODES)])
              for repeat in range(args.repeats) for offset, case in enumerate(CASES) for order in range(len(MODES))]
    with patch("shell_agent.planner.plan_task", new=record_plan), \
         patch("shell_agent.tasks.snapshot", return_value=SNAPSHOT), ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(compare, trials):
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
