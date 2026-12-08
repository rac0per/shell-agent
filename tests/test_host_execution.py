import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import psutil

from deepseek_fixture import deepseek_http_fixture
from shell_agent.execution import PolicyError, OUTPUT_LIMIT, execute, propose
from shell_agent.planner import TaskPlan
from shell_agent.tasks import natural_task


class HostExecutionTests(unittest.TestCase):
    def cli(self, folder, *args, answer="y"):
        env = {**os.environ, "LOCALAPPDATA": str(folder), "XDG_STATE_HOME": str(folder),
               "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, "-m", "shell_agent", "run", "--host", *args],
                              cwd=folder, env=env, input=answer + "\n", capture_output=True,
                              encoding="utf-8", timeout=20)

    def test_literal_arguments_and_nonzero_status(self):
        with TemporaryDirectory() as name:
            folder = Path(name).resolve()
            args = ["two words", "\u96ea", 'a"b', ""]
            result = self.cli(folder, sys.executable, "-c",
                              "import json,os,sys;print(json.dumps([sys.argv[1:],os.getcwd()]));sys.exit(7)", *args)
            self.assertEqual(result.returncode, 7, result.stderr)
            self.assertIn(json.dumps([args, str(folder)]), result.stdout)
            self.assertIn("Host access", result.stdout)

    def test_script_review_and_decline(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            if os.name == "nt":
                argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "[System.IO.File]::WriteAllText("
                        "[System.IO.Path]::Combine([System.Environment]::CurrentDirectory, 'approved.txt'),"
                        "[string](6 * 7))"]
            else:
                argv = ["bash", "-c", "printf '%s' $((6 * 7)) > approved.txt"]
            result = self.cli(folder, *argv, answer="n")
            self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
            self.assertFalse((folder / "approved.txt").exists())
            result = self.cli(folder, *argv)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn('"mode": "shell"', result.stdout)
            self.assertEqual((folder / "approved.txt").read_text().strip(), "42")

    def test_host_natural_task_uses_reviewed_arguments(self):
        argv = [sys.executable, "-c", "print(13 * 17)"]
        with TemporaryDirectory() as name, deepseek_http_fixture(
            lambda _: {"operation": "command", "argv": argv}
        ) as (provider, calls):
            env = {**os.environ, **provider, "LOCALAPPDATA": name, "XDG_STATE_HOME": name}
            cmd = [sys.executable, "-m", "shell_agent", "task", "--host", "Multiply thirteen by seventeen"]
            result = subprocess.run(cmd, input="y\n", text=True, cwd=name, env=env,
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("221", result.stdout)
            self.assertIn("Host access", result.stdout)
            self.assertEqual(len(calls), 1)
            unavailable = (
                "from unittest.mock import patch; from shell_agent.__main__ import main;"
                "from shell_agent.sandbox import IsolationUnavailable;"
                "patch('shell_agent.tasks.sandbox_backend').start().return_value.prepare.side_effect=IsolationUnavailable('fixture');"
                "raise SystemExit(main())"
            )
            result = subprocess.run([sys.executable, "-c", unavailable, "task", "--require-isolation", cmd[-1]],
                                    text=True, cwd=name, env=env, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            self.assertIn("isolation is unavailable", result.stderr)
            self.assertEqual(len(calls), 1)

    def test_missing_program_and_restricted_plan(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            result = self.cli(folder, "absent-program-shell-agent")
            self.assertEqual(result.returncode, 2)
            self.assertIn("not found", result.stdout)
            self.assertNotIn("Run once?", result.stdout)
            if os.name == "nt":
                script = folder / "invalid.cmd"
                script.write_text("@echo unexpected")
                with self.assertRaisesRegex(PolicyError, "batch"):
                    propose([str(script)], folder, host=True)
            run, confirm = Mock(), Mock()
            plan = TaskPlan(operation="command", argv=["tool"], requires_isolation=True)
            with patch("shell_agent.planner.plan_task", return_value=plan):
                self.assertEqual(natural_task(run, "restrict networking", None, confirm, Mock(), Mock(), host=True), 2)
            confirm.assert_not_called()

    def test_bounded_output_preserves_status_and_unicode(self):
        with TemporaryDirectory() as name:
            script = ("import sys; data=('\\u96ea'*40000).encode(); "
                      "sys.stdout.buffer.write(data);sys.stderr.buffer.write(data);sys.exit(9)")
            proposal = propose([sys.executable, "-c", script], Path(name), host=True)
            result, event = execute(proposal, Mock())
            self.assertEqual((result.returncode, event), (9, "exited"))
            self.assertEqual(len(result.stdout), OUTPUT_LIMIT)
            self.assertEqual(result.stderr, result.stdout)
            self.assertTrue(result.stdout.startswith("\u96ea".encode()))
            self.assertTrue(result.truncated)
            self.assertGreater(result.elapsed, 0)

    def test_timeout_stops_attached_child(self):
        with TemporaryDirectory() as name:
            script = ("import subprocess,sys,time; child=subprocess.Popen([sys.executable,'-c',"
                      "'import time;time.sleep(30)']);print(child.pid,flush=True);time.sleep(30)")
            proposal = propose([sys.executable, "-c", script], Path(name), host=True)
            with patch("shell_agent.execution.TIMEOUT", 2):
                result, event = execute(proposal, Mock())
            self.assertEqual(event, "timed_out")
            pid = int(result.stdout.strip())
            try:
                self.assertEqual(psutil.Process(pid).status(), psutil.STATUS_ZOMBIE)
            except psutil.NoSuchProcess:
                pass
