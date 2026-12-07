import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import psutil
from shell_agent.listeners import snapshot


class ListenerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.destination = self.folder / "report.json"

    def cli(self, answers):
        path = str(self.folder)
        return subprocess.run(
            [sys.executable, "-m", "shell_agent", "listeners", "--export", "report.json"],
            cwd=path, input=answers, capture_output=True, encoding="utf-8",
            env=dict(os.environ, LOCALAPPDATA=path, HOME=path, XDG_STATE_HOME=path,
                     PYTHONIOENCODING="utf-8"), timeout=30,
        )

    def test_real_listener_reaches_verified_report(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            result = self.cli("y\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(self.destination.read_text(encoding="utf-8"))
        self.assertTrue(any(row["address"] == "127.0.0.1" and row["port"] == port
                            for row in report["listeners"]))
        shown = json.loads(result.stdout[result.stdout.index('{\n  "observed_at"'):result.stdout.index("\nCreate a new report")])
        self.assertEqual(report, shown)
        self.assertFalse(list(self.folder.glob(".shell-agent-*")))

    def test_decline_export(self):
        result = self.cli("y\nn\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(self.destination.exists())

    def test_collision_preserves_contents(self):
        self.destination.write_bytes(b"original")
        result = self.cli("y\ny\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.destination.read_bytes(), b"original")
        self.assertFalse(list(self.folder.glob(".shell-agent-*")))

    def test_empty_snapshot_and_collection_error(self):
        with patch("shell_agent.listeners.sys.platform", "win32"):
            with patch("psutil.net_connections", return_value=[]):
                self.assertEqual(snapshot()["listeners"], [])
            with patch("psutil.net_connections", side_effect=psutil.AccessDenied()):
                with self.assertRaises(psutil.AccessDenied):
                    snapshot()
