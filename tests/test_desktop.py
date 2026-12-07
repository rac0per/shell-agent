import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from shell_agent.state import State


class DesktopTests(unittest.TestCase):
    def test_chat_and_command_review_across_sessions(self):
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

                with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fixture"}), patch("shell_agent.chat.OpenAI") as client:
                    create = client.return_value.__enter__.return_value.chat.completions.create
                    responses = [
                        {"command": None, "explanation": "Git tracks changes."},
                        {"command": "git --version", "explanation": "Display the Git version."},
                    ]
                    create.side_effect = [
                        SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(reply)))])
                        for reply in responses
                    ]
                    ui.tabs.select(0)
                    for question in ("What does Git do?", "How do I check its version?"):
                        ui.question.set(question)
                        ui.send_button.invoke()
                        until(lambda: ui.worker is None)
                    messages = create.call_args.kwargs["messages"]
                    self.assertEqual(messages[-3]["content"], "What does Git do?")
                    self.assertIn("Git tracks changes.", ui.chat_output.get("1.0", "end"))
                    self.assertIn("git --version", ui.chat_output.get("1.0", "end"))
                    self.assertEqual(len(state.chat_turns(other)), 2)
                    self.assertEqual(state.chat_turns(original), [])
                    self.assertFalse(any(event["event"] == "launch_requested"
                                         for run in state.history(other) for event in run["events"]))
                    ui.review_chat_button.invoke()
                    until(lambda: ui.pending)
                    self.assertIn('"--version"', ui.output.get("1.0", "end"))
                    self.assertIn('"policy": "restricted"', ui.output.get("1.0", "end"))
                    ui.approve.invoke()
                    until(lambda: ui.worker is None)
                    self.assertIn("git version", ui.live[ui.run_id])
            finally:
                if ui.worker is not None:
                    ui.cancel()
                    until(lambda: ui.worker is None)
                root.destroy()
                state.db.close()
