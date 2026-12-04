"""Replay archived classifications and drive the V1 CLI with a recording model."""
import csv
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from types import ModuleType

archive = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(archive))
from src.command_safety import classify_command

with (archive / "data/eval/generation_eval_results.csv").open(encoding="utf-8-sig") as stream:
    for row in csv.DictReader(stream):
        if row["sandbox_check"] == "blocked":
            result = classify_command(row["extracted_command"], shell="bash")
            print(row["id"], result.reason)
print(platform.platform(), sys.version.split()[0], flush=True)


class RecordingModel:
    def generate_command(self, user_input, session_id, target_shell):
        print("MODEL REQUEST", session_id, repr(user_input))
        return json.dumps({"command": "", "explanation": "Recorded", "warning": ""})


# Keep the original CLI loop, storage, parser, and Rich prompts.
client = ModuleType("src.shell_agent_client")
client.QwenHTTP = RecordingModel
sys.modules[client.__name__] = client
from src.cli_interface import ShellAgentCLI

with TemporaryDirectory() as directory:
    os.environ["SHELL_AGENT_CHAT_STORE"] = str(Path(directory) / "chats.json")
    cli = ShellAgentCLI()
    cli.run()
