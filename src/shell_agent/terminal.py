import sys


def confirm(prompt):
    try:
        return input(prompt).strip().casefold() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        return None


def clarify(question):
    print(question, flush=True)
    try:
        while True:
            answer = input("Answer to continue (/cancel stops the task): ").strip()
            if answer.casefold() == "/cancel":
                return None
            if answer:
                return answer
    except (EOFError, KeyboardInterrupt):
        return None


def write(stdout, stderr):
    sys.stdout.flush()
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
