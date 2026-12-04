from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shell_agent.execution import Proposal
from shell_agent.state import State
from shell_agent.tasks import run_command


class StateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = State(self.root)
        self.addCleanup(self.store.db.close)
        self.run = self.store.start(self.root)

    def test_approval_is_bound_to_controller_and_spec_and_consumed(self):
        spec = self.run.review("git_version", {"arguments": ["--version"]})
        with self.assertRaises(ValueError):
            replace(self.run, controller="other").decide(spec, True)
        with self.assertRaises(ValueError):
            self.run.decide(spec.replace("--version", "status"), True)
        self.run.decide(spec, True)
        with self.assertRaises(ValueError):
            self.run.decide(spec, True)

    def test_cancellation_pending_until_process_termination(self):
        proposal = Proposal(Path(sys.executable), ("-c", "import time; time.sleep(30)"), self.root)
        communicate = subprocess.Popen.communicate
        observed = []

        def interrupt(process, *args, **kwargs):
            if kwargs.get("timeout"):
                raise KeyboardInterrupt
            observed.append(self.store.history(self.run.session)[0]["phase"])
            result = communicate(process, *args, **kwargs)
            self.assertIsNotNone(process.returncode)
            return result

        with patch("shell_agent.tasks.propose", return_value=proposal), \
             patch.object(subprocess.Popen, "communicate", interrupt):
            code = run_command(self.run, ["git", "--version"], lambda _: True,
                               lambda _: None, lambda *_: None)
        self.assertEqual(code, 130)
        self.assertEqual(observed, ["cancelling"])
        events = self.store.history(self.run.session)[0]["events"]
        self.assertEqual([e["event"] for e in events][-2:], ["termination_requested", "cancelled"])
        self.assertIsNotNone(events[-1]["result"])
