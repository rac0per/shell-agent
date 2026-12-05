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
