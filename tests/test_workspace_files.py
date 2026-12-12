import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from deepseek_fixture import deepseek_http_fixture
from shell_agent.state import State
from shell_agent.tasks import workspace_files
from shell_agent.workspace_files import FileRequest


class WorkspaceFileTests(unittest.TestCase):
    def test_stepwise_reuses_only_a_matching_unchanged_read_in_the_same_task(self):
        from shell_agent.planner import TaskPlan
        from shell_agent.tasks import natural_task
        from shell_agent.workspace_files import file_results

        state = State(self.folder / "state")
        self.addCleanup(state.db.close)
        source = self.notes / "small.txt"
        for mode, approvals in (("repeat", 1), ("rewrite", 2), ("different request", 2)):
            with self.subTest(mode=mode):
                calls, reviews = [], []
                source.write_bytes(b"small\n")
                def plan(*_, observed, **kwargs):
                    calls.append(1)
                    if len(calls) == 3:
                        return TaskPlan(operation="complete", message="Checked the file.")
                    limit = 1
                    if observed:
                        self.assertEqual(observed[0]["request"]["path"], "notes/small.txt")
                        if mode == "rewrite":
                            info = source.stat()
                            source.write_bytes(b"other\n")
                            os.utime(source, ns=(info.st_atime_ns, info.st_mtime_ns))
                        if mode == "different request":
                            limit = 2
                    return TaskPlan(operation="files", files=FileRequest(action="tail", path="notes/small.txt",
                                                                        limit=limit))
                run = state.start(self.folder)
                with patch("shell_agent.planner.plan_task", side_effect=plan), patch(
                    "shell_agent.tasks.file_results", wraps=file_results
                ) as reads:
                    code = natural_task(run, "Read notes/small.txt", None, lambda _: reviews.append(1) or True,
                                        lambda _: None, lambda *_: None, stepwise=True,
                                        expected_output="other" if mode == "rewrite" else "small")
                self.assertEqual((code, len(reviews), reads.call_count), (0, approvals, approvals))
                events = [e["event"] for row in state.history(run.session) if row["task_id"] == run.id
                          for e in row["events"]]
                self.assertEqual(events.count("workspace_files_reused"), int(mode == "repeat"))

    def test_compare_inputs_read_after_exact_approval_and_no_values_leak(self):
        from shell_agent.planner import Comparison
        from shell_agent.tasks import compare_inputs

        state = State(self.folder / "state")
        self.addCleanup(state.db.close)
        template, actual = self.notes / "expected.env", self.notes / ".env.local"
        template.write_text("FIRST=\nSECOND=\nTHIRD=\n")
        actual.write_text('FIRST="" # intentionally empty\nTHIRD=private-value-913\n')
        spec = Comparison(kind="env_keys", left="notes/expected.env", right="notes/.env.local")
        for decision in ("decline", "approve", "change"):
            messages, output = [], []
            def confirm(_):
                if decision == "change":
                    actual.write_text("FIRST=something-new\n")
                return decision != "decline"
            code = compare_inputs(state.start(self.folder), spec, confirm, messages.append,
                                  lambda data, _: output.append(json.loads(data)), None, None)
            self.assertNotIn("private-value-913", str(messages) + str(output))
            self.assertEqual(code == 0, decision == "approve")
            self.assertEqual(output, [{"missing": ["SECOND"], "empty": ["FIRST"]}] if decision == "approve" else [])

    def test_one_verified_comparison_does_not_cover_a_second_pair(self):
        from shell_agent.planner import Comparison, CompletionCriteria
        from shell_agent.tasks import missing_results

        pairs = [Comparison(kind="filename_stems", left="training", right=right)
                 for right in ("labels", "predictions")]
        criteria = CompletionCriteria(operations=["compare"], report=None, comparisons=pairs)
        evidence = [{"operation": "compare", "inputs": pairs[0].model_dump()}]
        self.assertEqual(missing_results(criteria, evidence), ["comparison of training and predictions"])
        evidence.append({"operation": "compare", "inputs": pairs[1].model_dump()})
        self.assertEqual(missing_results(criteria, evidence), [])

    def test_comparison_rejects_an_unread_side(self):
        from shell_agent.planner import Comparison
        from shell_agent.tasks import compare_inputs

        state = State(self.folder / "state")
        self.addCleanup(state.db.close)
        spec = Comparison(kind="filename_stems", left="notes", right="absent")
        result = compare_inputs(state.start(self.folder), spec, lambda _: self.fail("unexpected review"),
                                lambda _: None, lambda *_: self.fail("unexpected output"), None, None)
        self.assertNotEqual(result, 0)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.notes = self.folder / "notes"
        self.notes.mkdir()
        (self.notes / "long.txt").write_bytes(b"first\nsecret fixture\nlast\n")
        (self.notes / "small.txt").write_bytes(b"small\n")
        (self.notes / "data.bin").write_bytes(b"\x00other")

    def cli(self, args, answers="y\n", **env):
        return subprocess.run(
            [sys.executable, "-m", "shell_agent", *args], cwd=self.folder, input=answers,
            capture_output=True, encoding="utf-8", timeout=30,
            env=dict(os.environ, LOCALAPPDATA=str(self.folder), XDG_STATE_HOME=str(self.folder),
                     PYTHONIOENCODING="utf-8", **({"DEEPSEEK_API_KEY": ""} | env)),
        )

    def results(self, result, *, natural_task=False):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = result.stdout[result.stdout.index('{"results"'):]
        data, end = json.JSONDecoder().raw_decode(output)
        self.assertEqual(output[end:].strip(), "Steps executed. The requested outcome has no independent result check."
                         if natural_task else "")
        return data

    def test_cli_lists_ranks_reads_and_searches_without_a_provider(self):
        listed = self.results(self.cli(["files", "list", "notes"]))
        self.assertEqual([row["name"] for row in listed["results"]], ["data.bin", "long.txt", "small.txt"])
        largest = self.results(self.cli(["files", "largest", "notes", "--limit", "1"]))
        self.assertEqual(largest["results"][0]["name"], "long.txt")
        tail = self.results(self.cli(["files", "tail", "notes/long.txt", "--limit", "1"]))
        self.assertEqual(tail["results"], [{"file": "long.txt", "text": "last"}])
        search = self.results(self.cli(["files", "search", "notes", "--query", "secret"]))
        self.assertEqual(search["non_utf8_files_skipped"], 1)
        self.assertEqual(search["results"], [{"file": "long.txt", "line": 2, "text": "secret fixture"}])

    def test_directory_size_is_recursive_reviewed_and_excludes_links(self):
        nested = self.notes / "nested"
        nested.mkdir()
        (nested / "extra.txt").write_bytes(b"123")
        os.link(nested / "extra.txt", self.notes / "linked.txt")
        args = ["files", "size", "notes", "--pattern", "*.txt"]
        declined = self.cli(args, answers="n\n")
        self.assertEqual(declined.returncode, 1)
        self.assertNotIn('{"results"', declined.stdout)
        result = self.results(self.cli(args))
        self.assertEqual(result["results"], [{"file_count": 2, "total_bytes": 32}])

    def test_explicit_size_extension_reaches_review_when_model_omits_it(self):
        (self.notes / "service.log").write_bytes(b"running")
        plan = {"operation": "files", "files": {"action": "size", "path": "notes"}}
        with deepseek_http_fixture(lambda _: plan) as (provider, _):
            result = self.cli(["task", "统计 notes 目录中所有 .log 文件的大小，不含其他扩展名"], **provider)
        self.assertEqual(self.results(result, natural_task=True)["results"], [{"file_count": 1, "total_bytes": 7}])
        self.assertIn('"pattern": "*.log"', result.stdout)

    def test_decline_and_target_change_do_not_read(self):
        state = State(self.folder / "state")
        self.addCleanup(state.db.close)
        request = FileRequest(action="tail", path="notes/long.txt")
        outputs = []
        with patch("shell_agent.workspace_files.open_readonly", side_effect=AssertionError("Read before approval")):
            self.assertEqual(workspace_files(state.start(self.folder), request, lambda _: False, lambda _: None,
                                             lambda *_: self.fail("Unexpected output")), 1)

            def replace(_):
                file = self.notes / "long.txt"
                file.unlink()
                file.write_text("replacement", encoding="utf-8")
                return True

            self.assertEqual(workspace_files(state.start(self.folder), request, replace, outputs.append,
                                             lambda *_: self.fail("Unexpected output")), 1)
        self.assertTrue(any("changed after review" in message for message in outputs))

    def test_workspace_escape_and_linked_files_stop_before_review(self):
        outside = self.folder / "elsewhere.txt"
        outside.write_bytes(b"outside")
        os.link(outside, self.notes / "linked.txt")
        for path in ("../elsewhere.txt", "notes/linked.txt", str(outside.resolve())):
            with self.subTest(path=path):
                result = self.cli(["files", "tail", path])
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("Read these workspace files?", result.stdout)
                self.assertNotIn('{"results"', result.stdout)

    def test_natural_language_uses_the_same_preview(self):
        plan = {"operation": "files", "files": {"action": "largest", "path": "notes", "limit": 1}}
        with deepseek_http_fixture(lambda _: plan) as (provider, requests):
            result = self.cli(["task", "找出 notes 目录最大的文件"], **provider)
        self.assertEqual(self.results(result, natural_task=True)["results"][0]["name"], "long.txt")
        self.assertEqual(result.stdout.count("Read these workspace files?"), 1)
        self.assertEqual(len(requests), 1)
