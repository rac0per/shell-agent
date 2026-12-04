import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="shell-agent",
        description="Cross-platform shell agent for confirmed local operations.",
    )
    parser.add_argument("--version", action="version", version=version("shell-agent"))
    parser.parse_args()
    parser.print_help()


if __name__ == "__main__":
    main()
