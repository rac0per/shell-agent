"""Entry point for the standalone desktop bundle."""
import argparse
from pathlib import Path

from shell_agent.desktop import main


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="ShellAgent")
    parser.add_argument("--workspace", type=Path, help="Open this directory without the workspace picker")
    args = parser.parse_args()
    if args.workspace is not None and not args.workspace.is_dir():
        parser.error("--workspace must be an existing directory")
    raise SystemExit(main(workspace=args.workspace, choose_workspace=True))
