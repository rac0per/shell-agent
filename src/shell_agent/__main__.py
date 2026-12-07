import argparse
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

from .state import State
from .tasks import listeners, natural_task, report_filename_valid, run_command
from .terminal import confirm, write


def main():
    parser = argparse.ArgumentParser(prog="shell-agent", description="Review and run a local command.")
    parser.add_argument("--version", action="version", version=version("shell-agent"))
    commands = parser.add_subparsers(dest="mode")
    commands.add_parser("desktop", help="Open the desktop command review interface")
    conversation = commands.add_parser("chat", help="Ask questions and follow up in the current session")
    retrieval = conversation.add_mutually_exclusive_group()
    retrieval.add_argument("--hybrid", action="store_true", help="Use local embeddings and keyword ranking")
    retrieval.add_argument("--no-rag", action="store_true", help="Disable reference retrieval")
    direct = commands.add_parser("run", help="Review a directly entered command")
    direct.add_argument("command", nargs=argparse.REMAINDER)
    task = commands.add_parser("task", help="Describe a supported local task")
    for entry in (direct, task):
        permissions = entry.add_mutually_exclusive_group()
        permissions.add_argument("--require-isolation", action="store_true",
                                 help="Require enforced file and network restrictions")
        permissions.add_argument("--host", action="store_true",
                                 help="Review commands with current-account file and network access")
    task.add_argument("request", help="Task in English or Chinese")
    task.add_argument("--stepwise", action="store_true", help="Plan from reviewed local step results")
    task.add_argument("--expect-output", metavar="TEXT", help="Require text in verified step output")
    task.add_argument("--expect-report", metavar="NAME.json", help="Require a verified listener report")
    task.add_argument("--model", help="Override the DeepSeek planning model")
    inspect = commands.add_parser("listeners", help="Inspect local TCP listeners")
    inspect.add_argument("--export", metavar="NAME.json")
    sessions = commands.add_parser("session", help="Manage sessions and inspect run history")
    actions = sessions.add_subparsers(dest="action", required=True)
    for action in ("list", "history", "new", "use", "clear", "delete"):
        cmd = actions.add_parser(action)
        if action == "new":
            cmd.add_argument("title")
        elif action in ("use", "delete"):
            cmd.add_argument("id")
    args = parser.parse_args()
    if args.mode is None:
        parser.print_help()
        return 0
    if args.mode == "task" and args.expect_report is not None:
        if not args.stepwise or not report_filename_valid(args.expect_report):
            task.error("--expect-report requires --stepwise and a local .json filename")
    if args.mode == "task" and args.expect_output is not None:
        if not args.stepwise or not args.expect_output.strip():
            task.error("--expect-output requires --stepwise and non-blank text")
    if args.mode == "desktop":
        try:
            from .desktop import main as desktop_main
        except ModuleNotFoundError as error:
            if error.name not in {"tkinter", "_tkinter"}:
                raise
            print("Desktop needs Python Tcl/Tk support. Install the Tkinter package for your Python distribution.",
                  file=sys.stderr)
            return 2
        return desktop_main()
    state = State()
    try:
        if args.mode == "chat":
            from .chat import chat
            return chat(state, rag=not args.no_rag, hybrid=args.hybrid)
        if args.mode == "session":
            if args.action == "list":
                print(json.dumps([dict(row) for row in state.sessions()], indent=2))
            elif args.action == "history":
                print(json.dumps(state.history(state.active()["id"]), indent=2))
            else:
                print(state.manage(args.action, getattr(args, "title", None) or getattr(args, "id", None)))
            return 0
        run = state.start(Path.cwd())
        print(f"Session {run.session} | Run {run.id} | Workspace {run.workspace} | "
              f"Platform {platform.system()}", flush=True)
        if args.mode in {"run", "task"} and args.require_isolation:
            run.transition("planning", "unsupported", "isolation_unavailable", done=True)
            print("Required file or network isolation is unavailable. No process started.", file=sys.stderr)
            return 2
        if args.mode == "listeners":
            return listeners(run, args.export, confirm, print)
        if args.mode == "task":
            return natural_task(run, args.request, args.model, confirm, print, write,
                                stepwise=args.stepwise, expected_report=args.expect_report,
                                expected_output=args.expect_output, host=args.host)
        return run_command(run, args.command, confirm, print, write, host=args.host)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    finally:
        state.db.close()


if __name__ == "__main__":
    raise SystemExit(main())
