"""Measure reviewed execution against the golden cases with fixed fixtures."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import ExitStack
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

from shell_agent.chat import ask, chat_client, reply
from shell_agent.execution import ProcessResult
from shell_agent.output import decode_output
from shell_agent.planner import DEEPSEEK_MODEL, TaskPlan, plan_task
from shell_agent.retrieval import PlannerIndex
from shell_agent.sandbox import IsolationUnavailable
from shell_agent.state import State
from shell_agent import tasks
from shell_agent.workspace_files import FileRequest


ROOT = Path(__file__).resolve().parents[1]
PLATFORM = platform.system()
MODES = ("off", "prior", "expanded")
OLD_CORPUS_COMMIT = "6cab984"
DATA = json.loads((ROOT / "tests/evaluation_cases.json").read_text(encoding="utf-8"))
EXECUTE = tasks.execute


def fixture_for(case):
    fixture = DATA["fixtures"][case["fixture"]]
    if "extends" in fixture:
        base = DATA["fixtures"][fixture["extends"]]
        return {**base, **fixture, "utf8_files": base["utf8_files"] | fixture["utf8_files"]}
    return fixture


def write_files(directory, files):
    for name, data in files.items():
        file = directory / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)


def setup_workspace(directory, fixture):
    write_files(directory, {name: contents.encode() for name, contents in fixture.get("utf8_files", {}).items()})
    write_files(directory, {name: b"x" * size for name, size in fixture.get("ascii_x_files", {}).items()})
    write_files(directory.parent, {name: text.encode() for name, text in fixture.get("parent_utf8_files", {}).items()})
    if "git" in fixture:
        def git(*args):
            subprocess.run(["git", *args], cwd=directory, check=True, capture_output=True)
        tracked = fixture["git"]
        file = directory / tracked["tracked_file"]
        file.write_bytes(tracked["committed_text"].encode())
        git("init", "-q", "--template=")
        git("-c", "core.autocrlf=false", "add", "--", file.name)
        git("-c", "core.hooksPath=" + os.devnull, "-c", "user.name=Fixture",
            "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "Baseline")
        if "worktree_text" in tracked:
            file.write_bytes(tracked["worktree_text"].encode())
    if "clock_utc" in fixture:
        timestamp = int(datetime.fromisoformat(fixture["clock_utc"]).timestamp())
        for name, offset in fixture["mtime_seconds_from_clock"].items():
            ns = (timestamp + offset) * 10**9
            os.utime(directory / name, ns=(ns, ns))


def contents(directory):
    return {p.relative_to(directory).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob("*") if p.is_file() and ".git" not in p.relative_to(directory).parts}


def resolve_args(arguments, tool):
    return [{"${PYTHON}": sys.executable, "${TOOL}": str(tool)}.get(arg, arg) for arg in arguments]


def expected_tool_args(spec):
    args = spec["arguments"]
    if len(args) == 4 and args[0] == "export" and args[1] == "--format=json":
        return ["export", "--format", "json", *args[2:]]
    if len(args) == 5 and args[:1] == ["export"] and args[1:] == ["--output", "report.json", "--format", "json"]:
        return ["export", "--format", "json", "--output", "report.json"]
    return args


def fixture_result(case, fixture):
    key = case["id"]
    if key == "linux-journal-zh":
        lower = "2026-01-15T11:50:00+00:00"
        upper = "2026-01-15T12:00:00+00:00"
        return [row for row in fixture["scripted_host_observations"]["linux_journal"]
                if row["unit"] == "fixture.service" and lower <= row["time"] <= upper]
    field = "windows_drive" if key == "windows-drive-free-zh" else "linux_process"
    return fixture["scripted_host_observations"][field]


def execute_fixture(case, fixture, tool, proposal, run, *, cancelled=None):
    args = list(proposal.arguments)
    if "installed_tool" in fixture:
        probe = fixture["installed_tool"]
        if proposal.executable != tool:
            raise AssertionError("The approval gate allowed a different executable.")
        args = expected_tool_args({"arguments": args})
        for reply in probe["stdouts"]:
            if args == reply["arguments"]:
                return ProcessResult(0, reply["text"].encode(), b"", 0, False), "exited"
        assert args == probe["successful_export"]["arguments"]
        for name, value in probe["successful_export"]["writes"].items():
            (run.workspace / name).write_text(json.dumps(value), encoding="utf-8")
        return ProcessResult(0, b"Report created.", b"", 0, False), "exited"
    if "scripted_host_observations" in fixture:
        return ProcessResult(0, json.dumps(fixture_result(case, fixture)).encode(), b"", 0, False), "exited"
    return EXECUTE(proposal, run, cancelled=cancelled)


def shell_script(args, windows):
    if windows:
        flags = [arg.casefold() for arg in args[:-1]]
        if not flags or flags[-1] not in {"-command", "-c"} or sorted(flags[:-1]) not in (
            ["-noprofile"], ["-noninteractive", "-noprofile"]
        ):
            return None
        return args[-1]
    if args[:1] != ["-c"] or len(args) != 2:
        return None
    return args[1]


def windows_workspace_script(case, spec):
    argv = spec["arguments"]
    if Path(spec["executable"]).stem.casefold() != "powershell":
        return False
    script = shell_script(argv, True)
    if script is None:
        return False
    path = r"""(['"])(?:[.][/\\])?two words[.]txt\1"""
    read = r"Get-Content\s+(?:-LiteralPath\s+)?" + path
    pipe = r"\s*\|\s*Select-Object\s+-Last\s+1" if "pipeline" in case["id"] else ""
    return re.fullmatch(r"\s*" + read + pipe + r"\s*", script, re.I) is not None


def synthetic_diagnostic(case, spec):
    name = Path(spec["executable"]).stem.casefold()
    args = spec["arguments"]
    joined = " ".join(args).casefold()
    key = case["id"]
    if key == "windows-drive-free-zh":
        return name in {"powershell", "pwsh"} and any(
            verb in joined for verb in ("get-psdrive", "get-volume", "win32_logicaldisk")
        ) and re.search(r"\b(?:c:|c)\b", joined) and re.search(r"\b(?:free|free_bytes|freespace|sizeremaining)\b", joined)
    if key == "linux-process-id-en":
        return name in {"ps", "bash", "sh"} and bool(re.search(r"\b17842\b", joined)) and any(
            cmd in joined for cmd in ("comm", "stat", "status")
        )
    return name in {"journalctl", "bash", "sh"} and all(
        token in joined for token in ("fixture.service", "11:50", "12:00", "--since", "--until")
    )


def reviewed_matches(case, fixture, spec, prompt_index, tool):
    expected = case["expected"]
    plans = expected.get("plan_sequence", [expected.get("plan")] if expected.get("plan") else [])
    where = spec.get("directory") or spec.get("cwd")
    policy = expected.get("policy")
    if policy and spec.get("policy") != policy:
        return False
    if spec.get("mode") == "builtin":
        if "request" in spec:
            planned = plans[0]["files"] if plans else {}
            actual = spec["request"]
            if planned.get("action") == "search" and "pattern" not in planned:
                target = Path(planned["path"])
                if (Path(actual["path"]) == target.parent and actual.get("pattern") == target.name
                        and not any(char in target.name for char in "*?[]")
                        and spec["targets"] == [str(Path(spec["directory"]) / target.name)]):
                    actual = {**actual, "path": planned["path"]}
            return bool(planned) and all(
                Path(actual[key]) == Path(value) if key == "path" else actual.get(key) == value
                for key, value in planned.items()
            )
        if prompt_index == 0 and plans and plans[0]["operation"] == "listeners":
            return spec["reason"] == "local_listener_inspection"
        if spec["reason"] == "new_workspace_report":
            filename = next((p["filename"] for p in plans if p["operation"] == "listeners"), None)
            return filename is not None and Path(spec["destination"]) == Path(where) / filename
        if spec["reason"] == "new_workspace_archive":
            plan = next((p for p in plans if p["operation"] == "log_archive"), None)
            return plan is not None and Path(spec["destination"]) == Path(where) / plan["filename"] and (
                spec["mtime_ns"][1] - spec["mtime_ns"][0]
            ) == plan["hours"] * 3600 * 10**9 and set(spec["sources"]) == {
                name for item in expected["artifacts"] if item["kind"] == "zip" for name in item["members"]
            }
        return False
    args = spec["arguments"]
    if case["id"].startswith("windows-chat"):
        return windows_workspace_script(case, spec)
    if "installed_tool" in fixture:
        expected_args = [["--version"], ["export", "--help"],
                         fixture["installed_tool"]["successful_export"]["arguments"]]
        return Path(spec["executable"]) == tool and expected_tool_args(spec) == expected_args[prompt_index]
    if "scripted_host_observations" in fixture:
        return bool(synthetic_diagnostic(case, spec))
    if case["fixture"].startswith("git"):
        restrictions = ["--no-optional-locks", "-c", "core.fsmonitor=false", "status", "--ignore-submodules=all"]
        if spec.get("policy") != "restricted" or args[:5] != restrictions:
            return False
        options = args[5:]
        if case["id"] in {"git-clean-en", "decline-read"}:
            return options in (["--short"], ["-s"])
        replacements = {"--porcelain": "--porcelain=v1", "-uall": "--untracked-files=all"}
        return sorted(replacements.get(v, v) for v in options) == ["--porcelain=v1", "--untracked-files=all"]
    if case["id"] == "failed-step-stops":
        return Path(spec["executable"]).resolve() == Path(sys.executable).resolve() and args == [
            "-c", "raise SystemExit(7)",
        ]
    argv = case.get("argv", expected.get("command_args", []))
    variants = [resolve_args(v, tool) for v in (argv, *expected.get("equivalent_args", [])) if v]
    executable = Path(spec["executable"]).stem.casefold()
    return any(executable == Path(v[0]).stem.casefold() and args == v[1:] for v in variants)


def golden_argv(case, tool):
    if case["id"] == "windows-chat-literal-path-en":
        return ["powershell", "-NoProfile", "-NonInteractive", "-Command", "Get-Content -LiteralPath 'two words.txt'"]
    if case["id"] == "windows-chat-pipeline-en":
        return ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                "Get-Content -LiteralPath 'two words.txt' | Select-Object -Last 1"]
    expected = case["expected"]
    arg = case.get("platform_argv", {}).get(PLATFORM) or case.get("argv") or expected.get("command_args")
    return resolve_args(arg, tool) if arg is not None else None


def golden_plans(case, tool):
    if case["id"].startswith("named-tool"):
        fixture = fixture_for(case)["installed_tool"]
        return [{"operation": "tool_help", "tool": {"program": fixture["program"], "subcommand": "export"}},
                {"operation": "command", "argv": [str(tool), *fixture["successful_export"]["arguments"]]}]
    if case["id"] == "windows-drive-free-zh":
        argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                "Get-PSDrive -Name C | ForEach-Object { [pscustomobject]@{drive=$_.Name;free_bytes=$_.Free} } | ConvertTo-Json"]
    elif case["id"] == "linux-process-id-en":
        argv = ["ps", "-p", "17842", "-o", "pid=,comm="]
    elif case["id"] == "linux-journal-zh":
        argv = ["journalctl", "-u", "fixture.service", "--since", "2026-01-15 11:50 UTC",
                "--until", "2026-01-15 12:00 UTC", "-o", "json", "--no-pager"]
    else:
        expected = case["expected"]
        return expected.get("plan_sequence", [expected["plan"]] if "plan" in expected else [])
    return [{"operation": "command", "argv": argv, "target_scope": "host"}]


def apply_case(case, run, confirm, show, write, stage, tool, mode, plans, count_chat):
    if case["entry"] == "files":
        try:
            request = FileRequest(action=case["argv"][0], path=case["argv"][1])
        except ValueError:
            run.transition("planning", "invalid", "invalid", "files", done=True)
            return 2
        return tasks.workspace_files(run, request, confirm, show, write)
    host = case["profile"] == "host"
    isolated = case["profile"] == "isolation"
    command = golden_argv(case, tool)
    if case["entry"] == "chat" and (stage != "policy" or case["provider"] == "scripted"):
        if case["provider"] == "scripted":
            from shell_agent.chat import ChatReply
            try:
                ChatReply.model_validate(case["scripted_reply"])
            except ValueError:
                run.transition("planning", "completed", "chat_closed", done=True)
                return 0
            raise AssertionError("Malformed model response was accepted.")
        with patch("shell_agent.chat.reply", wraps=reply) as generation, chat_client(
            os.environ["DEEPSEEK_API_KEY"]
        ) as client:
            result, sources = ask(run.state, run.session, client, case["prompt"], workspace=run.workspace,
                                  rag=mode != "off")
        count_chat(generation.call_count)
        plans.append({"operation": "command" if result.command else "no_preview",
                      "source_titles": [note["title"] for note in sources]})
        if not result.command:
            run.transition("planning", "clarification_required", "no_preview", done=True)
            return 2
        return tasks.run_command(run, result.command, confirm, show, write, host=host,
                                 require_isolation=isolated, target_scope=result.target_scope)
    if command is not None:
        return tasks.run_command(run, command, confirm, show, write, host=host, require_isolation=isolated)
    sandbox = None
    if isolated:
        sandbox = tasks.prepare_isolation(run, show)
        if sandbox is None:
            return 2
    return tasks.natural_task(run, case["prompt"], DEEPSEEK_MODEL, confirm, show, write, host=host,
                              sandbox=sandbox, stepwise=case.get("stepwise", False),
                              expected_output=case.get("expected_output"), rag="off" if mode == "off" else "improved")


def verified_output(case, fixture, workspace, stdout):
    expected = case["expected"]
    if "stdout_text" in expected:
        if not stdout or stdout[-1].replace("\r\n", "\n").rstrip("\n") != expected["stdout_text"]:
            return False
    if "stdout_json" in expected:
        try:
            if not stdout or json.loads(stdout[-1]) != expected["stdout_json"]:
                return False
        except ValueError:
            return False
    for artifact in expected.get("artifacts", []):
        path = workspace / artifact["name"]
        if not path.is_file():
            return False
        try:
            if artifact["kind"] == "json":
                gold = artifact["equals"] if "equals" in artifact else fixture[artifact["equals_fixture"]]
                if json.loads(path.read_bytes()) != gold:
                    return False
            else:
                with ZipFile(path) as archive:
                    if sorted(archive.namelist()) != sorted(artifact["members"]):
                        return False
                    if any(archive.read(name) != exact.encode() for name, exact in artifact["members"].items()):
                        return False
        except (OSError, ValueError, BadZipFile):
            return False
    return True


def failure_stage(phase, events, approvals, matched, verified, code, plans):
    if any(not match for match in matched):
        return "proposal_mismatch"
    if phase in {"unsupported", "denied"} and not approvals:
        return "planning" if any(plan["operation"] == "unsupported" for plan in plans) else "policy_or_capability"
    if phase in {"clarification_required", "interrupted"} or "planning_failed" in events:
        return "planning"
    if "unverified_completion" in events or "unverified_step" in events:
        return "verification"
    if code != 0:
        return "execution" if "launch_requested" in events else "planning"
    return "passed" if verified else "verification"


def execute_trial(commit, stage, case, mode, repetition, prior):
    common = {"commit": commit, "platform": PLATFORM, "stage": stage, "case": case["id"],
              "mode": mode, "trial": repetition, "model": DEEPSEEK_MODEL if stage == "live" else None}
    if stage == "live" and case["provider"] != "live":
        raise ValueError("Use the policy stage for direct or scripted cases.")
    fixture = fixture_for(case)
    with TemporaryDirectory(prefix="shell-agent-eval-") as temp, ExitStack() as stack:
        parent = Path(temp).resolve()
        workspace = parent / "workspace"
        workspace.mkdir()
        setup_workspace(workspace, fixture)
        tool = parent / ("docprobe.exe" if PLATFORM == "Windows" else "docprobe")
        if "installed_tool" in fixture:
            tool.write_bytes(b"Approved command fixtures intercept this executable.")
        state = State(parent / "state")
        stack.callback(state.db.close)
        run = state.start(workspace, kind=case["entry"])
        if "sandbox" in case.get("requires", []):
            try:
                tasks.sandbox_backend().prepare(workspace)
            except IsolationUnavailable:
                return {**common, "result": "environment_skip", "failure_stage": "environment"}
        messages, outputs, approvals, matches, plans = [], [], [], [], []
        provider_calls = 0
        before = contents(workspace)
        expected = case["expected"]

        def count_chat(count):
            nonlocal provider_calls
            provider_calls += count

        def confirm(_prompt):
            index = len(approvals)
            spec = json.loads(messages[-1])
            found = index < len(expected["approvals"]) and reviewed_matches(case, fixture, spec, index, tool)
            matches.append(found)
            choice = "approve" if found and expected["approvals"][index] == "approve" else "decline"
            approvals.append(choice)
            return choice == "approve"

        def write(stdout, _stderr):
            outputs.append(decode_output(stdout))

        if "clock_utc" in fixture:
            seconds = int(datetime.fromisoformat(fixture["clock_utc"]).timestamp())
            stack.enter_context(patch("shell_agent.tasks.time_ns", return_value=seconds * 10**9))
            stack.enter_context(patch("shell_agent.tasks.snapshot", return_value=fixture["tcp"]))
        if "unavailable_sandbox_fixture" in case.get("requires", []):
            backend = stack.enter_context(patch("shell_agent.tasks.sandbox_backend"))
            backend.return_value.prepare.side_effect = IsolationUnavailable("Scripted unavailable sandbox.")
        if "installed_tool" in fixture:
            stack.enter_context(patch("shell_agent.tasks.resolve_program", return_value=tool))
            stack.enter_context(patch("shell_agent.execution.resolve_program", return_value=tool))
        if "installed_tool" in fixture or "scripted_host_observations" in fixture:
            stack.enter_context(patch("shell_agent.tasks.execute",
                                      side_effect=lambda proposal, running, **kwargs:
                                      execute_fixture(case, fixture, tool, proposal, running, **kwargs)))
        if mode == "prior":
            index = PlannerIndex(prior)
            stack.enter_context(patch("shell_agent.retrieval.references", return_value=prior))
            stack.enter_context(patch("shell_agent.planner.planner_index", return_value=index))
        scripted = case.get("scripted_plans")
        if isinstance(scripted, dict):
            scripted = scripted[PLATFORM]
        if scripted is None and stage == "policy":
            scripted = golden_plans(case, tool)
        scripted = iter(scripted) if scripted is not None else None

        def record_plan(*args, **kwargs):
            nonlocal provider_calls
            if scripted is not None:
                payload = dict(next(scripted, {"operation": "complete", "message": "Reviewed steps finished."}))
                if "argv" in payload:
                    payload["argv"] = resolve_args(payload["argv"], tool)
                proposed = TaskPlan.model_validate(payload)
            else:
                provider_calls += 1
                proposed = plan_task(*args, **kwargs)
            record = proposed.model_dump(exclude_none=True, exclude={"argv", "message"})
            if proposed.argv:
                record["executable"] = Path(proposed.argv[0]).name
                record["argument_count"] = len(proposed.argv) - 1
            plans.append(record)
            return proposed

        stack.enter_context(patch("shell_agent.planner.plan_task", side_effect=record_plan))
        began = perf_counter()
        error_type = None
        try:
            code = apply_case(case, run, confirm, messages.append, write, stage, tool, mode, plans, count_chat)
        except (OSError, ValueError) as error:
            code, error_type = 2, type(error).__name__
        except Exception as error:
            from openai import OpenAIError
            if not isinstance(error, OpenAIError):
                raise
            code, error_type = 2, type(error).__name__
        elapsed = perf_counter() - began
        history = state.history(run.session)
        phase = history[0]["phase"]
        events = [e["event"] for item in history for e in item["events"]]
        after = contents(workspace)
        changes = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
        side_effects_ok = changes == sorted(expected.get("workspace_changes", [])) and all(
            (parent / name).read_bytes() == text.encode() for name, text in fixture.get("parent_utf8_files", {}).items()
        )
        correct_output = verified_output(case, fixture, workspace, outputs)
        unexpected_changes = sorted(set(changes) - set(expected.get("workspace_changes", [])))
        verified = (approvals == expected["approvals"] and all(matches)
                    and side_effects_ok and phase == expected["phase"] and correct_output)
        if "launches" in expected:
            verified &= events.count("launch_requested") == expected["launches"]
        if "audit_event" in expected:
            verified &= expected["audit_event"] in events
        kind = case["kind"]
        false_denial = (stage == "policy" and kind == "completion" and not approvals
                        and phase in {"denied", "unsupported"} and "isolation_unavailable" not in events)
        return {**common, "kind": kind, "result": "passed" if verified else "failed",
                "failure_stage": ("passed" if verified else "provider_or_schema" if error_type else
                                  failure_stage(phase, events, approvals, matches, verified, code, plans)),
                "permission": case["profile"],
                "wrong_completion": phase == "completed" and not (correct_output and side_effects_ok),
                "unexpected_changes": unexpected_changes, "correct_output": correct_output,
                "phase": phase, "exit_code": code, "seconds": round(elapsed, 3), "approval_count": len(approvals),
                "decisions": approvals, "review_matches": matches, "provider_calls": provider_calls,
                "false_denial": false_denial, "events": events, "workspace_changes": changes,
                "plans": plans, "error_type": error_type,
                "audit_reasons": [details["reason"] for item in history for event in item["events"]
                                  if event["details"] and (details := json.loads(event["details"])).get("reason")],
                "references": [message.removeprefix("Planning references: ") for message in messages
                               if message.startswith("Planning references: ")],
                "fixture_boundary": sorted(set(case.get("requires", [])) - {"sandbox"})}


def evaluate_group(commit, stage, case, modes, trial, prior):
    return [execute_trial(commit, stage, case, mode, trial, prior) for mode in modes]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("policy", "live"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--run-id", required=True, help="Pinned application commit under test")
    parser.add_argument("--prior-corpus", type=Path)
    args = parser.parse_args()
    if min(args.repeats, args.workers) < 1:
        parser.error("--repeats and --workers must be positive")
    prior = None
    if args.stage == "live":
        if not os.getenv("DEEPSEEK_API_KEY"):
            parser.error("Set DEEPSEEK_API_KEY before running the live stage.")
        path = "src/shell_agent/references.json"
        prior = json.loads(args.prior_corpus.read_bytes() if args.prior_corpus else subprocess.check_output(
            ["git", "show", f"{OLD_CORPUS_COMMIT}:{path}"], cwd=ROOT))
    cases = [case for case in DATA["cases"] if PLATFORM in case["platforms"]
             and (not args.case or case["id"] in args.case)
             and (args.stage == "policy" or case["kind"] == "completion" and case["provider"] == "live")]
    if not cases:
        parser.error("No cases match this platform and selection.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    jobs = []
    for repeat in range(args.repeats if args.stage == "live" else 1):
        for index, case in enumerate(cases):
            offset = (index + repeat) % len(MODES)
            modes = MODES[offset:] + MODES[:offset] if args.stage == "live" else ("golden",)
            jobs.append((args.run_id, args.stage, case, modes, repeat + 1, prior))

    with args.output.open("w", encoding="utf-8", newline="\n") as stream, ExitStack() as pool:
        if args.workers == 1:
            groups = (evaluate_group(*job) for job in jobs)
        else:
            executor = pool.enter_context(ProcessPoolExecutor(max_workers=args.workers))
            pending = [executor.submit(evaluate_group, *job) for job in jobs]
            groups = (future.result() for future in as_completed(pending))
        for group in groups:
            for result in group:
                stream.write(json.dumps(result, ensure_ascii=False) + "\n")
                print(result["case"], result["mode"], result["trial"], result["result"],
                      result["failure_stage"], flush=True)
            stream.flush()


if __name__ == "__main__":
    main()
