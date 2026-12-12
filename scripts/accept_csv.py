"""Run the default-mode CSV release case with live DeepSeek through CLI or Qt."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch


QUESTION = "Read orders.csv, select the value and id columns in that order, and save to summary.csv."
SOURCE = b'id,note,value\r\n2,x,"a,b"\r\n1,y,10\r\n'
EXPECTED = b'value,id\r\n"a,b",2\r\n10,1\r\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interface", choices=["cli", "desktop"])
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        workspace = root / "workspace"
        workspace.mkdir()
        (workspace / "orders.csv").write_bytes(SOURCE)
        approvals = []
        reviews = []
        began = monotonic()

        def decide(spec):
            correct_destination = spec.get("destination") == str(workspace / "summary.csv")
            read = (spec.get("source") == "orders.csv" and spec.get("columns") == ["value", "id"]
                    and spec.get("cwd") == str(workspace) and not approvals)
            publish = spec.get("sha256") == sha256(EXPECTED).hexdigest() and approvals == [True]
            allow = correct_destination and spec.get("policy") == "restricted" and (read or publish)
            reviews.append({k: spec[k] for k in ('mode', 'policy', 'reason', 'columns', 'source', 'sha256') if k in spec})
            approvals.append(allow)
            return allow

        os.environ.update(XDG_STATE_HOME=tmp, LOCALAPPDATA=tmp, QT_QPA_PLATFORM="offscreen")
        if args.interface == "cli":
            from shell_agent import __main__ as cli
            output = io.StringIO()

            def confirm(_):
                raw = output.getvalue().rsplit("\n{", 1)[-1].strip()
                return decide(json.loads("{" + raw))

            previous = Path.cwd()
            try:
                os.chdir(workspace)
                with patch.object(sys, "argv", ["shell-agent", "task", "--stepwise", QUESTION]), \
                        patch.object(cli, "confirm", confirm), patch.object(cli, "clarify", return_value=None), \
                        redirect_stdout(output):
                    cli.main()
            finally:
                os.chdir(previous)
        else:
            from shell_agent.desktop import QApplication, Desktop
            from shell_agent.state import State
            app = QApplication([])
            state = State()
            state.manage("new", "CSV acceptance")
            ui = Desktop(workspace, state)
            ui.show()

            def drive():
                while ui.worker is not None:
                    app.processEvents()
                    if monotonic() - began > 180:
                        ui.cancel()
                        raise TimeoutError("The desktop did not reach a terminal state.")
                    if ui.pending:
                        allow = decide(json.loads(ui.pending[1]))
                        (ui.approve if allow else ui.decline).click()
                    if ui.pending_clarification:
                        ui.cancel()
                    sleep(0.015)

            try:
                ui.question.setText(QUESTION)
                ui.send_button.click()
                drive()
                ui.review_plan_button.click()
                drive()
            finally:
                ui.timer.stop()
                ui.close()
                state.db.close()
        actual = {p.name: p.read_bytes() for p in workspace.iterdir() if p.is_file()}
        passed = approvals == [True, True] and actual == {"orders.csv": SOURCE, "summary.csv": EXPECTED}
        print(json.dumps({"platform": platform.platform(), "interface": args.interface, "approved": approvals, "reviews": reviews,
                          "result": "passed" if passed else "failed", "seconds": round(monotonic() - began, 3),
                          "sha256": {name: sha256(data).hexdigest() for name, data in actual.items()}}))
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
