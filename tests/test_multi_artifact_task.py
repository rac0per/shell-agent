import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from shell_agent.artifacts import requested_artifacts
from shell_agent.planner import CompletionCriteria, TaskPlan
from shell_agent.state import State
from shell_agent.tasks import natural_task


SNAPSHOT = {"observed_at": "2026-12-08T00:00:00+00:00", "partial": False, "listeners": []}
REQUEST = "Export the TCP listeners to ports.json, then archive the last 24 hours of logs as logs.zip."
PARAPHRASE = "I need a TCP listener report at ports.json plus a log archive at logs.zip for the past 24 hours."


class MultiArtifactTaskTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.state = State(self.folder / "state")
        self.addCleanup(self.state.db.close)
        self.report = self.folder / "ports.json"
        self.archive = self.folder / "logs.zip"
        self.log = self.folder / "service.log"
        self.log.write_bytes(b"service start\n")

    def task(self, plans, *, request=REQUEST, stepwise=True, confirm=None):
        messages = []
        with patch("shell_agent.planner.plan_task", side_effect=plans) as planner, \
             patch("shell_agent.tasks.snapshot", return_value=SNAPSHOT):
            code = natural_task(self.state.start(self.folder), request, None, confirm or (lambda _: True),
                                messages.append, lambda *_: None, stepwise=stepwise)
        return code, messages, planner

    def test_does_not_finish_after_only_the_first_artifact(self):
        first = TaskPlan(operation="listeners", filename=self.report.name,
                         criteria=CompletionCriteria(operations=["listeners"], report=self.report.name))
        second = TaskPlan(operation="log_archive", filename=self.archive.name, hours=24)
        code, output, planner = self.task([first, second])
        self.assertEqual(code, 0, output)
        self.assertEqual(planner.call_count, 2)
        self.assertEqual(planner.call_args.kwargs["required_artifacts"],
                         [("export", self.report.name), ("log_archive", self.archive.name)])
        self.assertEqual(json.loads(self.report.read_text(encoding="utf-8")), SNAPSHOT)
        with ZipFile(self.archive) as archive:
            self.assertEqual(archive.namelist(), [self.log.name])
            self.assertEqual(archive.read(self.log.name), self.log.read_bytes())

    def test_premature_completion_rejects_a_preexisting_zip(self):
        self.archive.write_bytes(b"older archive")
        first = TaskPlan(operation="listeners", filename=self.report.name)
        complete = TaskPlan(operation="complete", message="Both outputs are ready.")
        code, output, _ = self.task([first, complete])
        self.assertEqual(code, 2, output)
        self.assertIn("Required artifacts not verified: logs.zip", output)
        self.assertEqual(self.archive.read_bytes(), b"older archive")
        self.assertFalse(any(line.startswith("Planner summary:") for line in output))

    def test_paraphrase_does_not_let_a_narrow_criterion_end_the_run(self):
        first = TaskPlan(operation="listeners", filename=self.report.name,
                         criteria=CompletionCriteria(operations=["listeners"], report=self.report.name))
        second = TaskPlan(operation="log_archive", filename=self.archive.name, hours=24)
        code, output, planner = self.task([first, second], request=PARAPHRASE, stepwise=False)
        self.assertEqual(code, 0, output)
        self.assertEqual(planner.call_count, 2)
        self.assertEqual(json.loads(self.report.read_text(encoding="utf-8")), SNAPSHOT)
        with ZipFile(self.archive) as archive:
            self.assertEqual(archive.read(self.log.name), self.log.read_bytes())

    def test_paraphrase_rejects_a_model_completion_with_one_file_missing(self):
        first = TaskPlan(operation="listeners", filename=self.report.name,
                         criteria=CompletionCriteria(operations=["listeners"], report=self.report.name))
        complete = TaskPlan(operation="complete", message="Both files are ready.")
        code, output, _ = self.task([first, complete], request=PARAPHRASE)
        self.assertEqual(code, 2, output)
        self.assertIn("Required artifacts not verified: logs.zip", output)
        self.assertTrue(self.report.is_file())
        self.assertFalse(self.archive.exists())

    def test_wrong_zip_name_cannot_satisfy_the_request(self):
        first = TaskPlan(operation="listeners", filename=self.report.name,
                         criteria=CompletionCriteria(operations=["listeners", "log_archive"],
                                                     report=self.report.name))
        second = TaskPlan(operation="log_archive", filename="other.zip", hours=24)
        complete = TaskPlan(operation="complete", message="Both outputs are ready.")
        code, output, _ = self.task([first, second, complete])
        self.assertEqual(code, 2, output)
        self.assertIn("Required artifacts not verified: logs.zip", output)
        self.assertFalse(self.archive.exists())

    def test_unnamed_chinese_pair_runs_stepwise_without_explicit_flag(self):
        first = TaskPlan(operation="log_archive", filename=self.archive.name, hours=24,
                         criteria=CompletionCriteria(operations=["log_archive"], report=None))
        second = TaskPlan(operation="listeners", filename=self.report.name)
        code, output, planner = self.task([first, second], request="同时生成TCP报告和过去24小时的日志ZIP",
                                          stepwise=False)
        self.assertEqual(code, 0, output)
        self.assertTrue(self.archive.is_file())
        self.assertTrue(self.report.is_file())
        self.assertEqual(planner.call_count, 2)

    def test_removed_first_file_prevents_success(self):
        first = TaskPlan(operation="listeners", filename=self.report.name,
                         criteria=CompletionCriteria(operations=["listeners"], report=self.report.name))
        second = TaskPlan(operation="log_archive", filename=self.archive.name, hours=24)
        complete = TaskPlan(operation="complete", message="Both outputs are ready.")

        def confirm(prompt):
            if prompt.startswith("Archive"):
                self.report.unlink()
            return True

        code, output, _ = self.task([first, second, complete], confirm=confirm)
        self.assertEqual(code, 2, output)
        self.assertTrue(self.archive.is_file())
        self.assertIn("Required artifacts not verified: ports.json", output)

    def test_changed_bytes_in_an_existing_report_fail_final_verification(self):
        first = TaskPlan(operation="listeners", filename=self.report.name)
        second = TaskPlan(operation="log_archive", filename=self.archive.name, hours=24)
        complete = TaskPlan(operation="complete", message="Both files ready.")

        def confirm(prompt):
            if prompt.startswith("Archive"):
                self.report.write_text("changed during the run")
            return True

        code, output, _ = self.task([first, second, complete], confirm=confirm)
        self.assertEqual(code, 2, output)
        self.assertIn("Required artifacts not verified: ports.json", output)

    def test_explicit_expected_report_requires_original_publication(self):
        def plan(*args, observed, **kwargs):
            if not observed:
                return TaskPlan(operation="listeners", filename=self.report.name)
            original = self.report.read_bytes()
            self.report.rename(self.folder / "saved.json")
            self.report.write_bytes(original)
            return TaskPlan(operation="complete", message="Done.")

        run = self.state.start(self.folder)
        with patch("shell_agent.planner.plan_task", side_effect=plan), patch("shell_agent.tasks.snapshot", return_value=SNAPSHOT):
            code = natural_task(run, "Export a TCP report", None, lambda _: True, lambda _: None, lambda *_: None,
                                stepwise=True, expected_report=self.report.name)
        self.assertEqual(code, 2)
        self.assertEqual(self.state.run_phases(run.id)[run.id], "failed")

    def test_recognizes_output_names_without_treating_input_names_as_outputs(self):
        cases = (
            ('Export TCP listeners to "ports and services.json" and archive logs from old.zip as "fresh logs.zip".',
             [("export", "ports and services.json"), ("log_archive", "fresh logs.zip")]),
            ("先把过去六小时的日志归档为 audit.zip，然后把本机 TCP 监听快照另存成 audit.json。",
             [("log_archive", "audit.zip"), ("export", "audit.json")]),
            ("Read old.zip and generate a TCP report to ports.json.", []),
            ("Export TCP listeners to ports.json and don't archive logs as logs.zip.", []),
            ("Export TCP listeners as east.json and west.json.",
             [("export", "east.json"), ("export", "west.json")]),
            (PARAPHRASE, [("export", "ports.json"), ("log_archive", "logs.zip")]),
            ("At the end I need the TCP snapshot in ports.json and the last 24 hours of logs in logs.zip.",
             [("export", "ports.json"), ("log_archive", "logs.zip")]),
            ("需要一份 TCP 监听报告，文件叫 ports.json，外加一份最近 24 小时的日志压缩包 logs.zip。",
             [("export", "ports.json"), ("log_archive", "logs.zip")]),
            ("I need a log ZIP and a TCP listener report.",
             [("log_archive", None), ("export", None)]),
            ("Read the logs from old.zip and export TCP listeners to ports.json.", []),
            ("I need to read the TCP listener report ports.json and I want to inspect the log archive logs.zip.", []),
        )
        for request, expected in cases:
            with self.subTest(request=request):
                self.assertEqual(requested_artifacts(request), expected)
