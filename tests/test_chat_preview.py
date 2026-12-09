import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from shell_agent.chat import ask, chat
from shell_agent.command_input import format_command
from shell_agent.sandbox import IsolationUnavailable
from shell_agent.state import State


class ChatPreviewTests(unittest.TestCase):
    @patch("shell_agent.chat.os.getenv", return_value="fixture")
    @patch("shell_agent.chat.OpenAI")
    def test_proposal_is_only_displayed_and_reaches_followup(self, client, _getenv):
        with TemporaryDirectory() as folder:
            state = State(Path(folder))
            target = Path(folder) / "preview-only"
            command = ["mkdir", str(target)]
            responses = [json.dumps({"command": command, "explanation": "Create the directory."}),
                         '{"command":null,"explanation":"It would create a directory."}']
            create = client.return_value.__enter__.return_value.chat.completions.create
            create.side_effect = [SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=content))]) for content in responses]
            try:
                with patch("builtins.input", side_effect=["Create a directory", "What would that do?", "/exit"]), patch("builtins.print") as output:
                    self.assertEqual(chat(state), 0)
                self.assertIn(format_command(command), str(output.call_args_list[1].args[0]))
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
            original = state.manage("new", "Original")
            commands = [["git", "status", "--short"], ["powershell", "-Command", "Get-Location | Out-String"]]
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
                with patch("builtins.input", side_effect=respond), patch("builtins.print"), patch(
                    "shell_agent.tasks.sandbox_backend"
                ) as backend:
                    backend.return_value.prepare.side_effect = IsolationUnavailable("fixture")
                    self.assertEqual(chat(state), 0)
                runs = state.history(original)
                self.assertEqual([r["phase"] for r in runs], ["completed", "declined", "unsupported"])
                self.assertEqual(state.history(state.active()["id"]), [])
                self.assertFalse(any(e["event"] == "launch_requested" for r in runs for e in r["events"]))
                self.assertEqual(create.call_count, 2)
            finally:
                state.db.close()

    @patch("shell_agent.chat.os.getenv", return_value="fixture")
    @patch("shell_agent.chat.OpenAI")
    def test_pipeline_is_reviewed_as_exact_isolated_arguments(self, client, _getenv):
        from shell_agent.tasks import run_command

        arguments = ["powershell", "-Command", "Get-Location | Out-String", "path with spaces", ""]
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = temp.name
        state = State(Path(folder))
        self.addCleanup(state.db.close)
        sandbox = SimpleNamespace(resolve=lambda name: Path(name), guest_workspace="/workspace",
                                  workspace_identity=(1, 2), effects="read-only workspace; network disabled")
        create = client.return_value.__enter__.return_value.chat.completions.create
        create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content=json.dumps({"command": arguments, "explanation": "Inspect the working directory."})
        ))])
        with patch("shell_agent.tasks.sandbox_backend") as backend, patch("builtins.print") as output:
            backend.return_value.prepare.return_value = sandbox
            with patch("builtins.input", side_effect=["Show the directory", "/run", "n", "/exit"]):
                self.assertEqual(chat(state), 0)
            chat_spec = next(json.loads(call.args[0]) for call in output.call_args_list
                             if call.args and str(call.args[0]).startswith("{"))
            direct = []
            run = state.start(Path.cwd())
            self.assertEqual(run_command(run, arguments, lambda _: False, direct.append, lambda *_: None), 1)
            self.assertEqual(chat_spec, json.loads(direct[0]))
        self.assertEqual(chat_spec["arguments"], arguments[1:])
        self.assertEqual(chat_spec["policy"], "isolated")
        self.assertFalse(any(e["event"] == "launch_requested"
                             for row in state.history(run.session) for e in row["events"]))

    def test_windows_pipeline_repairs_the_exact_named_path_before_review(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            workspace = root / "project"
            workspace.mkdir()
            (workspace / "two words.txt").write_text("right file", encoding="utf-8")
            (workspace / "words.txt").write_text("other file", encoding="utf-8")
            state = State(root / "state")
            try:
                sid = state.manage("new", "Pipeline")
                with patch("shell_agent.chat.platform.system", return_value="Windows"), patch(
                    "shell_agent.chat.OpenAI"
                ) as model:
                    client = model.return_value
                    create = client.chat.completions.create
                    good = "Get-Content -LiteralPath '.\\two words.txt' | Select-Object -Last 1"
                    wrong = "Get-Content -LiteralPath 'words.txt' | Select-Object -Last 1"
                    argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
                    create.side_effect = [SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                        content=json.dumps({"command": argv + [script], "explanation": "Read one line."})
                    ))]) for script in (wrong, good)]
                    result, _ = ask(state, sid, client, "Read two words.txt through a PowerShell pipeline.",
                                    workspace=workspace, rag=False)
                    self.assertEqual(result.command, argv + [good])
                    self.assertEqual(create.call_count, 2)
                    payload = json.loads(create.call_args.kwargs["messages"][-1]["content"])
                    self.assertEqual(payload["exact_workspace_paths"], ["two words.txt"])
                    self.assertIn("correction", payload)
                    self.assertEqual(len(state.chat_turns(sid)), 1)
            finally:
                state.db.close()

    @patch("shell_agent.chat.os.getenv", return_value="fixture")
    @patch("shell_agent.chat.OpenAI")
    def test_chat_recovers_from_malformed_reply_and_displays_configured_model(self, client, _getenv):
        with TemporaryDirectory() as folder:
            state = State(Path(folder))
            create = client.return_value.__enter__.return_value.chat.completions.create
            contents = [
                '{"command":["git","--version"],"explanation":"Preview."}',
                '{"command":"git --version","explanation":"Invalid"}',
                '{"command":null,"explanation":"DeepSeek Flash."}',
            ]
            create.side_effect = [SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=content))]) for content in contents]
            try:
                with patch("builtins.input", side_effect=[
                    "Version", "?", "/run", "/model", "Which model?", "/exit",
                ]), patch("builtins.print") as output:
                    self.assertEqual(chat(state), 0)
                printed = [call.args[0] for call in output.call_args_list if call.args]
                self.assertTrue(any("invalid reply" in line for line in printed))
                self.assertIn("No pending command preview.", printed)
                self.assertIn("Configured model: deepseek-flash (DeepSeek)", printed)
                self.assertIn("DeepSeek Flash.", printed)
                self.assertEqual(create.call_count, 3)
                self.assertEqual(create.call_args.kwargs["model"], "deepseek-flash")
                messages = create.call_args.kwargs["messages"]
                self.assertIn("DeepSeek deepseek-flash", messages[0]["content"])
                self.assertNotIn("?", [message["content"] for message in messages])
                self.assertEqual(len(state.history(state.active()["id"])), 1)
            finally:
                state.db.close()
