import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

from .state import State
from .tasks import listeners, natural_task, run_command


def confirm(prompt):
    try:
        return input(prompt).strip().casefold() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        return False


def write(stdout, stderr):
    sys.stdout.flush()
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)


def main():
    parser = argparse.ArgumentParser(prog="shell-agent", description="Review and run a local command.")
    parser.add_argument("--version", action="version", version=version("shell-agent"))
    commands = parser.add_subparsers(dest="mode")
    conversation = commands.add_parser("chat", help="Ask questions and follow up in the current session")
    conversation.add_argument("--no-rag", action="store_true", help="Disable reference retrieval")
    direct = commands.add_parser("run", help="Review a directly entered command")
    direct.add_argument("command", nargs=argparse.REMAINDER)
    task = commands.add_parser("task", help="Describe a supported local task")
    task.add_argument("request", help="Task in English or Chinese")
    task.add_argument("--model", help="Override the hosted planning model")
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
    state = State()
    try:
        if args.mode == "chat":
            from .chat import chat
            return chat(state, rag=not args.no_rag)
        if args.mode == "session":
            if args.action == "list":
                print(json.dumps([dict(row) for row in state.sessions()], indent=2))
            elif args.action == "history":
                print(json.dumps(state.history(state.active()["id"]), indent=2))
            else:
                print(state.manage(args.action, getattr(args, "title", None) or getattr(args, "id", None)))
            return 0
        run = state.start(Path.cwd())
        print(f"Session {run.session} | Run {run.id} | Workspace {run.workspace}", flush=True)
        if args.mode == "listeners":
            return listeners(run, args.export, confirm, print)
        if args.mode == "task":
            return natural_task(run, args.request, args.model, confirm, print, write)
        return run_command(run, args.command, confirm, print, write)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    finally:
        state.db.close()


if __name__ == "__main__":
    raise SystemExit(main())
