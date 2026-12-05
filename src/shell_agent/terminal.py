import sys


def confirm(prompt):
    try:
        return input(prompt).strip().casefold() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        return False


def write(stdout, stderr):
    sys.stdout.flush()
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
