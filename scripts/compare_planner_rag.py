"""Compare live DeepSeek proposals on TCP and log archive cases without executing them."""

from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter

from openai import OpenAIError
from pydantic import ValidationError

from shell_agent.planner import DEEPSEEK_MODEL, plan_task


# Expected values are operation, filename, hours, and inferred report criterion.
CASES = [
    ("tcp-en", "List listening ports and save to ports.json",
     ("listeners", "ports.json", None, "ports.json"), None),
    ("tcp-zh", "看看哪些程序在监听端口，把结果存成 ports.json",
     ("listeners", "ports.json", None, "ports.json"), None),
    ("tcp-display", "Show all local TCP listeners in the terminal.",
     ("listeners", None, None, None), None),
    ("tcp-required", "Collect a snapshot of the local TCP listeners.",
     ("listeners", "required.json", None, None), "required.json"),
    ("logs-zh", "把过去 24 小时的日志打包",
     ("log_archive", "logs.zip", 24, None), None),
    ("logs-en", "Archive the last 24 hours of logs as logs.zip",
     ("log_archive", "logs.zip", 24, None), None),
    ("logs-2-days", "Package the last two days of .log files from this directory as recent.zip.",
     ("log_archive", "recent.zip", 48, None), None),
    ("logs-custom", "把当前目录过去 6 小时修改过的日志打包成 audit.zip",
     ("log_archive", "audit.zip", 6, None), None),
]


def compare(item):
    trial, (case, request, expected, expected_report) = item
    rows = []
    for enabled in (False, True) if trial % 2 else (True, False):
        start = perf_counter()
        try:
            plan = plan_task(request, DEEPSEEK_MODEL, observed=[], expected_report=expected_report,
                             use_references=enabled)
        except (OpenAIError, ValidationError, ValueError) as error:
            plan_data = None
            operation_correct = parameters_correct = criteria_correct = False
            error_type = type(error).__name__
        else:
            plan_data = plan.model_dump(exclude_none=True)
            operation, filename, hours, report = expected
            operation_correct = plan.operation == operation
            parameters_correct = (plan.filename, plan.hours, plan.requires_isolation) == (filename, hours, False)
            # These cases each have one reference step, so the executor can verify it directly.
            criteria_correct = expected_report is not None or plan.criteria is None or (
                plan.criteria.operations == [operation] and plan.criteria.report == report
            )
            error_type = None
        rows.append({"case": case, "trial": trial, "rag": enabled, "operation_correct": operation_correct,
                     "parameters_correct": parameters_correct, "criteria_correct": criteria_correct,
                     "correct": operation_correct and parameters_correct and criteria_correct,
                     "seconds": round(perf_counter() - start, 3), "plan": plan_data, "error": error_type})
    return rows


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        for pair in pool.map(compare, [(trial, case) for trial in range(1, 4) for case in CASES]):
            for row in pair:
                print(json.dumps(row), flush=True)
