import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shell_agent.output_files import FileVerification, OutputFile, declared_files
from shell_agent.planner import TaskPlan
from shell_agent.state import State
from shell_agent.tasks import natural_task
from shell_agent.tool_help import ToolRequest


class OutputFileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.folder = root / "workspace"
        self.folder.mkdir()
        self.state = State(root / "state")
        self.addCleanup(self.state.db.close)
        self.exe = str(Path(sys.executable).resolve())

    def task(self, request, plans, **options):
        run = self.state.start(self.folder)
        messages = []
        with patch("shell_agent.planner.plan_task", side_effect=plans):
            code = natural_task(run, request, None, lambda _: True, messages.append, lambda *_: None,
                                host=True, **options)
        return code, self.state.run_phases(run.id)[run.id], "\n".join(messages)

    def command(self, script, *rules):
        return TaskPlan(operation="command", argv=[self.exe, "-c", script], output_files=list(rules))

    def test_file_only_plan_accepts_empty_operation_checks_and_verifies_output(self):
        payload = {"operation": "command", "argv": [self.exe, "-c", "print('done')"],
                   "criteria": {"operations": [], "report": None}, "output_files": [{"path": "summary.csv"}]}
        finish = TaskPlan(operation="complete", message="Done.")
        for script, expected in [("print('done')", (2, "failed")),
                                 ("from pathlib import Path; Path('summary.csv').write_text('a,b')",
                                  (0, "files_produced"))]:
            payload["argv"][-1] = script
            plan = TaskPlan.model_validate_json(json.dumps(payload))
            self.assertIsNone(plan.criteria)
            self.assertEqual(self.task("Write a summary to summary.csv.", [plan, finish], stepwise=True)[:2],
                             expected)
        for invalid in ({"argv": []}, {"criteria": {"operations": ["invented"], "report": None}}):
            with self.assertRaises(ValueError):
                TaskPlan.model_validate({**payload, **invalid})

    def test_named_tool_checks_the_requested_file_even_when_planner_omits_it(self):
        request = f'Use "{self.exe}" to write its version into version.txt in this workspace.'
        inspect = TaskPlan(operation="tool_help", tool=ToolRequest(program=self.exe))
        print_only = TaskPlan(operation="command", argv=[self.exe, "-V"])
        code, phase, output = self.task(request, [inspect, print_only])
        self.assertEqual((code, phase), (2, "failed"))
        self.assertIn("version.txt: the requested output file is missing", output)
        for contents, expected in [("'unrelated'", (2, "failed")), ("'Python '+platform.python_version()", (0, "completed"))]:
            plan = self.command(f"import platform; from pathlib import Path; Path('version.txt').write_text({contents})")
            code, phase, output = self.task(request, [inspect, plan])
            self.assertEqual((code, phase), expected, output)

    def test_only_current_run_files_count_and_expected_stdout_does_not_replace_file_content(self):
        path = self.folder / "note.txt"
        path.write_text("ready")
        rule = OutputFile(path="note.txt", contains="ready")
        request = "Write the word ready to note.txt."
        plan = self.command("print('ready')", rule)
        self.assertIn("already present", self.task(request, [plan])[2])
        plan = self.command("from pathlib import Path; Path('note.txt').write_text('wrong'); print('ready')", rule)
        code, phase, output = self.task(request, [plan], expected_output="ready")
        self.assertEqual((code, phase), (2, "failed"))
        self.assertIn("expected text is missing from the file", output)

    def test_explicit_destinations_survive_an_incomplete_plan(self):
        for request in ("Create a.txt and b.md from input.log.", "创建工作区的a.txt和b.md。"):
            with self.subTest(request=request):
                self.assertEqual([rule.path for rule in declared_files(request, [OutputFile(path="a.txt")])],
                                 ["a.txt", "b.md"])

    def test_counted_output_lists_are_frozen_before_writing(self):
        for request in ("Create two files: alpha.txt and beta.txt.",
                        "创建两个文件：alpha.txt 和 beta.txt。"):
            for scenario in ("missing", "stale", "both"):
                with self.subTest(request=request, scenario=scenario):
                    alpha, beta = self.folder / "alpha.txt", self.folder / "beta.txt"
                    alpha.unlink(missing_ok=True)
                    beta.unlink(missing_ok=True)
                    if scenario == "stale":
                        beta.write_text("previous result")
                    script = "from pathlib import Path; Path('alpha.txt').write_text('first')"
                    if scenario == "both":
                        script += "; Path('beta.txt').write_text('second')"
                    plan = self.command(script, OutputFile(path="alpha.txt"))
                    code, phase, output = self.task(request, [plan])
                    self.assertEqual((code, phase), (0, "files_produced") if scenario == "both"
                                     else (2, "failed"), output)
                    self.assertIn("beta.txt", output)
                    self.assertLess(output.index("beta.txt"), output.index("Step 1"))

    def test_ambiguous_count_requests_names_before_any_write(self):
        plan = self.command("from pathlib import Path; Path('alpha.txt').write_text('first')",
                            OutputFile(path="alpha.txt"))
        request = "Create two files: alpha.txt and the other one."
        code, phase, output = self.task(request, [plan])
        self.assertEqual((code, phase), (2, "clarification_required"), output)
        self.assertFalse((self.folder / "alpha.txt").exists())
        code, phase, output = self.task(request, [plan, plan], clarify=lambda _: "alpha.txt, beta.txt")
        self.assertEqual((code, phase), (2, "failed"), output)
        self.assertIn("beta.txt: the requested output file is missing", output)

    def test_multistep_freezes_multiple_outputs_and_checks_structured_content(self):
        request = 'Write ready to notes/result.md and create data.json containing the key "ok".'
        rules = [OutputFile(path="notes/result.md", equals="ready"), OutputFile(path="data.json", contains='"ok"')]
        first = self.command("from pathlib import Path; Path('notes').mkdir(); Path('notes/result.md').write_text('ready')", *rules)
        finish = TaskPlan(operation="complete", message="Finished.")
        code, phase, output = self.task(request, [first, finish], stepwise=True)
        self.assertEqual((code, phase), (2, "failed"))
        self.assertIn("data.json: the requested output file is missing", output)
        first = self.command("from pathlib import Path; Path('notes/result.md').write_text('ready')", *rules)
        for value, expected in [("no json", (2, "failed")), (json.dumps({"ok": True}), (0, "completed"))]:
            second = self.command(f"from pathlib import Path; Path('data.json').write_text({value!r})")
            code, phase, output = self.task(request, [first, second, finish], stepwise=True)
            self.assertEqual((code, phase), expected, output)

    def test_file_checks_after_tool_clarification(self):
        inspect = TaskPlan(operation="tool_help", tool=ToolRequest(program=self.exe))
        ask = TaskPlan(operation="clarify", message="Which filename?")
        print_only = TaskPlan(operation="command", argv=[self.exe, "-V"], output_files=[OutputFile(path="v.txt")])
        code, phase, output = self.task(f'Use "{self.exe}" to save its version.', [inspect, ask, print_only],
                                        clarify=lambda _: "v.txt")
        self.assertEqual((code, phase), (2, "failed"))
        self.assertIn("v.txt", output)

    def test_another_tool_uses_the_same_content_check(self):
        rule = OutputFile(path="settings.ini", contains="label = ready")
        plan = TaskPlan(operation="command", argv=["git", "config", "--file", "settings.ini", "demo.label", "ready"],
                        output_files=[rule])
        code, phase, output = self.task("Write the setting to settings.ini. It must contain label = ready.", [plan])
        self.assertEqual((code, phase), (0, "completed"), output)
        self.assertIn("label = ready", (self.folder / rule.path).read_text())

    def test_content_without_a_declared_comparison_is_not_marked_complete(self):
        plan = self.command("from pathlib import Path; Path('note.txt').write_text('wrong')")
        code, phase, _ = self.task("Write the word ready to note.txt.", [plan])
        self.assertEqual((code, phase), (0, "files_produced"))

    def test_rejects_unsafe_files_and_accepts_intentionally_empty_text(self):
        for name in ("../outside", "/host/file", "C:/host/file", r"..\outside", "x:stream"):
            with self.assertRaises(ValueError):
                OutputFile(path=name)
        rule = OutputFile(path="empty.txt", equals="")
        check = FileVerification(self.folder, [rule])
        (self.folder / rule.path).touch()
        self.assertEqual(check.problems(), [])
        outside = self.folder.parent / "outside"
        outside.write_text("private")
        os.link(outside, self.folder / "linked.txt")
        with self.assertRaisesRegex(ValueError, "without links"):
            FileVerification(self.folder, [OutputFile(path="linked.txt")])
