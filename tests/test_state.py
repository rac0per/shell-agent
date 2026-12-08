from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shell_agent.execution import Proposal, execute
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

    def test_automatic_title_keeps_the_first_message_and_is_assigned_once(self):
        session = self.store.manage("new")
        self.assertEqual(self.store.active()["title"], "New session")
        self.assertEqual(self.store.title_source(session, "First question"), "First question")
        self.assertEqual(self.store.title_source(session, "Retry"), "First question")
        self.store.save_chat_turn(session, "Retry", "answer", "First topic")
        self.assertIsNone(self.store.title_source(session, "Follow-up"))
        self.store.save_chat_turn(session, "Follow-up", "answer", "Different topic")
        self.assertEqual(self.store.active()["title"], "First topic")
        self.assertIsNone(self.store.title_source(self.run.session, "Named session question"))

    def test_approval_is_bound_to_controller_and_spec_and_consumed(self):
        spec = self.run.review("git_version", {"arguments": ["--version"]})
        with self.assertRaises(ValueError):
            replace(self.run, controller="other").decide(spec, True)
        with self.assertRaises(ValueError):
            self.run.decide(spec.replace("--version", "status"), True)
        self.run.decide(spec, True)
        with self.assertRaises(ValueError):
            self.run.decide(spec, True)

    def test_identical_commands_in_two_sessions_require_their_own_approval(self):
        other_session = self.store.manage("new", "Other")
        other = self.store.start(self.root, session_id=other_session)
        details = {"arguments": ["--version"]}
        first = self.run.review("git_version", details)
        second = other.review("git_version", details)
        with self.assertRaises(ValueError):
            other.decide(first, True)
        with self.assertRaises(ValueError):
            replace(self.run, session=other_session).decide(first, True)
        for session in (other_session, self.run.session):
            events = self.store.history(session)[0]["events"]
            self.assertNotIn("launch_requested", [event["event"] for event in events])
        other.decide(second, True)
        self.run.decide(first, True)

    def test_edit_then_revert_still_needs_fresh_approval(self):
        original = self.run.review("git_status", {"arguments": ["status"]})
        edited = self.run.review("git_status", {"arguments": ["status", "--short"]})
        latest = self.run.review("git_status", {"arguments": ["status"]})
        for stale in (original, edited):
            with self.assertRaises(ValueError):
                self.run.decide(stale, True)
        self.run.decide(latest, True)
        with self.assertRaises(ValueError):
            self.run.decide(latest, True)
        events = self.store.history(self.run.session)[0]["events"]
        self.assertEqual(sum(e["event"] == "launch_requested" for e in events), 1)

    def test_reviewed_process_receives_exact_arguments_cwd_and_closed_stdin(self):
        script = ("import json, os, sys; "
                  "print(json.dumps([sys.argv[1:], os.getcwd(), sys.stdin.read(), "
                  "os.getenv('DEEPSEEK_API_KEY')])); sys.exit(7)")
        args = ("two words", "Unicode-\u96ea", 'embedded"quote', "")
        proposal = Proposal(Path(sys.executable), ("-c", script, *args), self.root)
        self.run.decide(self.run.review("command", proposal.details()), True)
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fixture-only"}):
            result, event = execute(proposal, self.run)
        self.assertEqual((event, result.returncode), ("exited", 7))
        received, cwd, stdin, key = json.loads(result.stdout)
        self.assertEqual(received, list(args))
        self.assertTrue(Path(cwd).samefile(self.root))
        self.assertEqual((stdin, key), ("", None))

    def test_cancellation_pending_until_process_termination(self):
        proposal = Proposal(Path(sys.executable), ("-c", "import time; time.sleep(30)"), self.root)
        from shell_agent.execution import terminate
        observed = []

        def observe_termination(process):
            observed.append(self.store.history(self.run.session)[0]["phase"])
            terminate(process)
            self.assertIsNotNone(process.returncode)

        with patch("shell_agent.tasks.propose", return_value=proposal), \
             patch("shell_agent.execution.drain", side_effect=KeyboardInterrupt), \
             patch("shell_agent.execution.terminate", observe_termination):
            code = run_command(self.run, ["git", "--version"], lambda _: True,
                               lambda _: None, lambda *_: None)
        self.assertEqual(code, 130)
        self.assertEqual(observed, ["cancelling"])
        events = self.store.history(self.run.session)[0]["events"]
        self.assertEqual([e["event"] for e in events][-2:], ["termination_requested", "cancelled"])
        self.assertIsNotNone(events[-1]["result"])
