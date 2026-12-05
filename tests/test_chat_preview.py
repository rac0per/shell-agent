import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from shell_agent.chat import chat
from shell_agent.state import State


class ChatPreviewTests(unittest.TestCase):
    @patch("shell_agent.chat.os.getenv", return_value="fixture")
    @patch("shell_agent.chat.OpenAI")
    def test_proposal_is_only_displayed_and_reaches_followup(self, client, _getenv):
        with TemporaryDirectory() as folder:
            state = State(Path(folder))
            target = Path(folder) / "preview-only"
            command = f'mkdir "{target}"'
            responses = [json.dumps({"command": command, "explanation": "Create the directory."}),
                         '{"command":null,"explanation":"It would create a directory."}']
            create = client.return_value.__enter__.return_value.chat.completions.create
            create.side_effect = [SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=content))]) for content in responses]
            try:
                with patch("builtins.input", side_effect=["Create a directory", "What would that do?", "/exit"]), patch("builtins.print") as output:
                    self.assertEqual(chat(state), 0)
                self.assertIn(command, str(output.call_args_list[1].args[0]))
                history = create.call_args.kwargs["messages"]
                self.assertEqual(json.loads(history[-2]["content"])["command"], command)
                self.assertFalse(target.exists())
            finally:
                state.db.close()

    @patch("shell_agent.chat.os.getenv", return_value="fixture")
    @patch("shell_agent.chat.OpenAI")
    def test_review_stays_in_original_session_and_is_consumed(self, client, _getenv):
        with TemporaryDirectory() as folder:
            state = State(Path(folder))
            original = state.active()["id"]
            commands = ["git status --short", "git status --short | more"]
            create = client.return_value.__enter__.return_value.chat.completions.create
            create.side_effect = [SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                content=json.dumps({"command": cmd, "explanation": "Preview."})))]) for cmd in commands]
            answers = iter(["status", "/run", "n", "/run", "with a pipe", "/run", "/exit"])

            def respond(prompt):
                answer = next(answers)
                if answer == "/run" and state.active()["id"] == original:
                    state.manage("new", "Other")
                return answer

            try:
                with patch("builtins.input", side_effect=respond), patch("builtins.print"):
                    self.assertEqual(chat(state), 0)
                runs = state.history(original)
                self.assertEqual([r["phase"] for r in runs], ["completed", "declined", "unsupported"])
                self.assertEqual(state.history(state.active()["id"]), [])
                self.assertFalse(any(e["event"] == "launch_requested" for r in runs for e in r["events"]))
                self.assertEqual(create.call_count, 2)
            finally:
                state.db.close()
