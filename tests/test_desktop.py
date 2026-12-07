import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import patch

from shell_agent.state import State


class DesktopTests(unittest.TestCase):
    def test_review_edit_and_cancel_across_sessions(self):
        try:
            from shell_agent.desktop import Desktop, tk
        except ModuleNotFoundError as error:
            if error.name not in {"tkinter", "_tkinter"}:
                raise
            self.skipTest(str(error))
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()

        with TemporaryDirectory() as name, patch.dict(os.environ, {"LOCALAPPDATA": name, "XDG_STATE_HOME": name}):
            folder = Path(name).resolve()
            state = State()
            original = state.active()["id"]
            other = state.manage("new", "Other")
            state.manage("use", original)
            ui = Desktop(root, folder, state)

            def until(predicate):
                deadline = monotonic() + 10
                while monotonic() < deadline:
                    root.update()
                    if predicate():
                        return
                    sleep(0.01)
                self.fail("Desktop state did not advance.")

            def review(script):
                ui.program.set(sys.executable)
                ui.arguments.set(json.dumps(["-c", script]))
                ui.host.set(True)
                ui.submit_button.invoke()
                until(lambda: ui.pending)
                self.assertIn(script, ui.output.get("1.0", "end"))

            try:
                review("from pathlib import Path; Path('unexpected').touch()")
                ui.arguments.set(json.dumps(["--version"]))
                until(lambda: ui.worker is None)
                self.assertFalse((folder / "unexpected").exists())
                self.assertEqual(state.history(original)[0]["phase"], "cancelled")

                review("print(42)")
                ui.approve.invoke()
                until(lambda: ui.worker is None)
                self.assertIn("42", ui.live[ui.run_id])

                review("from pathlib import Path; import time; Path('ready').touch(); time.sleep(15)")
                ui.approve.invoke()
                until(lambda: (folder / "ready").exists())
                ui.session_list.selection_clear(0, "end")
                ui.session_list.selection_set(1)
                ui.select_session(None)
                self.assertEqual(ui.session, other)
                self.assertEqual(ui.timeline.get_children(), ())
                ui.cancel_button.invoke()
                until(lambda: ui.worker is None)
                self.assertEqual(state.history(original)[-1]["phase"], "cancelled")
                self.assertEqual(state.history(other), [])
            finally:
                if ui.worker is not None:
                    ui.cancel()
                    until(lambda: ui.worker is None)
                root.destroy()
                state.db.close()
