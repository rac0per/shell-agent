import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class CliTests(unittest.TestCase):
    def invoke(self, args, answer):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = dict(os.environ, LOCALAPPDATA=temp.name, XDG_STATE_HOME=temp.name, HOME=temp.name,
                   PYTHONIOENCODING="utf-8", DEEPSEEK_API_KEY="")
        result = subprocess.run([sys.executable, "-m", "shell_agent", *args], input=answer,
                                capture_output=True, encoding="utf-8", cwd=temp.name, env=env,
                                timeout=20)
        log, = Path(temp.name).rglob("audit.jsonl")
        return result, [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    def test_direct_and_scripted_paths(self):
        for args in (["run", "git", "--version"], ["task", "show git version"], ["task", "查看 Git 版本"]):
            with self.subTest(args=args):
                result, events = self.invoke(args, "y\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("git version ", result.stdout)
                self.assertEqual([e["event"] for e in events], ["launch_requested", "exited"])
                self.assertEqual(events[0]["run_id"], events[1]["run_id"])
                self.assertEqual(events[0]["arguments"], ["--version"])
                self.assertEqual(events[1]["returncode"], 0)

    def test_decline_and_end_of_input(self):
        for answer in ("n\n", ""):
            result, events = self.invoke(["run", "git", "--version"], answer)
            self.assertEqual(result.returncode, 1)
            self.assertEqual([e["event"] for e in events], ["declined"])

    def test_extra_argument_is_unsupported(self):
        result, events = self.invoke(["run", "git", "--version", "extra"], "y\n")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Run once?", result.stdout)
        self.assertEqual([e["event"] for e in events], ["unsupported"])
