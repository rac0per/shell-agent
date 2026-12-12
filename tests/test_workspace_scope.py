import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from shell_agent.state import State
from shell_agent.tasks import natural_task


class WorkspaceScopeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.workspace = self.parent / "my desktop sample"
        self.workspace.mkdir()
        self.folder = self.workspace / "notes"
        self.folder.mkdir()
        (self.folder / "hello.txt").write_text("hello", encoding="utf-8")
        self.outside = self.parent / "my desktop sample sibling"
        self.outside.mkdir()
        (self.outside / "private.txt").write_text("private", encoding="utf-8")
        self.state = State(self.parent / "state")
        self.addCleanup(self.state.db.close)

    def run_task(self, request, proposals, answer=None):
        self.run_record = self.state.start(self.workspace)
        self.messages = []
        self.confirm = Mock(return_value=True)
        self.clarify = Mock(return_value=answer) if answer is not None else None
        with patch("shell_agent.planner.model_content", side_effect=map(json.dumps, proposals)) as self.provider:
            return natural_task(self.run_record, request, None, self.confirm, self.messages.append, Mock(),
                                api_key="fixture", rag="off", clarify=self.clarify)

    @staticmethod
    def read(path, **extra):
        return {"operation": "files", "files": {"action": "list", "path": str(path)}, **extra}

    def test_selected_absolute_path_and_negative_mention(self):
        request = f'List files in "{self.folder}". Do not touch "{self.outside}".'
        self.assertEqual(self.run_task(request, [self.read(self.folder)]), 0, self.messages)
        self.confirm.assert_called_once()
        messages = self.provider.call_args.args[-1]
        self.assertNotIn(str(self.workspace), messages[0]["content"])
        self.assertEqual(json.loads(messages[1]["content"]), {"selected_workspace": str(self.workspace)})
        self.assertEqual(messages[-1]["content"], request)
        self.assertIn("hello.txt", "\n".join(self.messages))
        self.assertNotIn("private.txt", "\n".join(self.messages))

    def test_scope_can_be_narrowed_on_same_run(self):
        request = "Show the contents of the directory."
        self.assertEqual(self.run_task(request, [self.read(self.outside), self.read("notes")], "notes"), 0,
                         self.messages)
        self.assertIn(str(self.workspace), self.clarify.call_args.args[0])
        corrected = json.loads(self.provider.call_args.args[-1][-1]["content"])
        self.assertEqual(corrected["request"], request)
        self.assertEqual(corrected["clarifications"][-1]["answer"], "notes")
        self.confirm.assert_called_once()
        self.assertIn("hello.txt", "\n".join(self.messages))
        parent, child = self.state.history(self.run_record.session)
        self.assertEqual(child["task_id"], parent["id"])
        self.assertTrue(any(event["operation"] == "files" for event in child["events"]))

    def test_new_target_cannot_expand_to_other_location_or_command(self):
        for replacement in (self.read("."), {"operation": "command", "argv": ["git", "--version"]}):
            with self.subTest(replacement=replacement):
                self.assertEqual(self.run_task("Read my desktop.", [self.read(".", target_scope="host"), replacement],
                                               "notes"), 2)
                self.clarify.assert_called_once()
                self.confirm.assert_not_called()
                self.assertIn("confirmed workspace path", self.messages[-1])

    def test_outside_sibling_and_traversal_never_reach_approval(self):
        for proposed in (self.outside, "../my desktop sample sibling"):
            with self.subTest(proposed=proposed):
                self.assertEqual(self.run_task("List the selected folder.", [self.read(proposed)]), 2)
                self.confirm.assert_not_called()
                self.assertIn("host computer", self.messages[-1])
        self.assertEqual(self.run_task("List the selected folder.", [self.read(self.outside)], str(self.outside)), 2)
        self.confirm.assert_not_called()

    def test_linked_workspace_directory_does_not_grant_access(self):
        link = self.workspace / "linked"
        if os.name == "nt":
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.outside)], check=True,
                           capture_output=True)
        else:
            link.symlink_to(self.outside, target_is_directory=True)
        self.assertNotEqual(self.run_task("List linked.", [self.read(link)]), 0)
        self.confirm.assert_not_called()
        self.assertNotIn("private.txt", "\n".join(self.messages))

    @unittest.skipUnless(os.name == "nt", "Windows short path aliases")
    def test_short_alias_requires_clarification_before_read(self):
        import ctypes

        name = ctypes.create_unicode_buffer(32768)
        self.assertGreater(ctypes.windll.kernel32.GetShortPathNameW(str(self.folder), name, len(name)), 0)
        if Path(name.value).is_relative_to(self.workspace):
            self.skipTest("The volume did not provide an alternate workspace spelling.")
        self.assertEqual(self.run_task("List that directory.", [self.read(name.value)]), 2)
        self.confirm.assert_not_called()

    def test_guest_temp_cannot_answer_request_for_host_temp(self):
        self.assertEqual(self.run_task("统计当前用户的临时目录。", [self.read(".", target_scope="guest")]), 2)
        self.confirm.assert_not_called()
        self.assertIn("host computer", self.messages[-1])
