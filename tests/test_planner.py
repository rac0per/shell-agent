import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import Mock, patch

import httpx
from openai import OpenAI

from shell_agent.planner import TaskPlan, plan_task
from shell_agent.tasks import natural_task


class PlannerTests(unittest.TestCase):
    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": ""})
    def test_offline_requests_keep_the_same_scope(self):
        for text in ("看看哪些程序在监听端口，把结果存成 Report.json",
                     "list local TCP listeners and save to Report.json"):
            plan = plan_task(text, None)
            self.assertEqual((plan.operation, plan.filename), ("listeners", "Report.json"))
        self.assertEqual(plan_task("upload the report", None).operation, "unsupported")

    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fixture"})
    def test_deepseek_default(self):
        def reply(request):
            body = json.loads(request.content)
            self.assertEqual(request.url.host, "api.deepseek.com")
            self.assertEqual(body["model"], "deepseek-flash")
            self.assertEqual(body["response_format"], {"type": "json_object"})
            return httpx.Response(200, json={"choices": [{"message": {"role": "assistant",
                "content": '{"operation":"listeners","filename":"ports.json"}'}}]})

        def client(**kwargs):
            return OpenAI(**kwargs, http_client=httpx.Client(transport=httpx.MockTransport(reply)))

        with patch("shell_agent.planner.OpenAI", side_effect=client):
            plan = plan_task("List listening ports and save to ports.json", None)
        self.assertEqual((plan.operation, plan.filename), ("listeners", "ports.json"))

    def test_hosted_plan_uses_local_approval(self):
        received = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                received.append(request)
                user = request["messages"][-1]["content"]
                if user.startswith("{"):
                    step = json.loads(user)
                    count = len(step["observed"])
                    plan = [
                        {"operation": "git_version", "filename": None},
                        {"operation": "listeners", "filename": "ports.json"},
                        {"operation": "complete", "filename": None, "message": "Reviewed the results."},
                    ][{0: 0, 1: 1, 3: 2}[count]]
                else:
                    plan = {"operation": "listeners", "filename": "ports.json"}
                content = json.dumps(plan)
                body = json.dumps({"id": "local", "object": "chat.completion", "created": 0,
                                   "model": "fixture", "choices": [{"index": 0, "finish_reason": "stop",
                                   "message": {"role": "assistant", "content": content}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        with HTTPServer(("127.0.0.1", 0), Handler) as server, TemporaryDirectory() as folder:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            env = dict(os.environ, OPENAI_API_KEY="fixture", NO_PROXY="127.0.0.1",
                       OPENAI_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1",
                       LOCALAPPDATA=folder, HOME=folder, XDG_STATE_HOME=folder,
                       PYTHONIOENCODING="utf-8")
            request = "列一下 TCP 监听情况，导出到 ports.json"
            try:
                result = subprocess.run([sys.executable, "-m", "shell_agent", "task",
                                         "--model", "fixture", request], input="n\n",
                                        cwd=folder, capture_output=True, encoding="utf-8",
                                        env=env, timeout=30)
                self.assertFalse((Path(folder) / "ports.json").exists())
                stepwise = subprocess.run([sys.executable, "-m", "shell_agent", "task",
                                           "--model", "fixture", "--stepwise",
                                           "Show Git version and export listeners to ports.json."],
                                          input="y\ny\ny\n", cwd=folder, capture_output=True,
                                          encoding="utf-8", env=env, timeout=30)
                declined = subprocess.run([sys.executable, "-m", "shell_agent", "task",
                                            "--model", "fixture", "--stepwise", "Show Git version."],
                                           input="n\n", cwd=folder, capture_output=True,
                                           encoding="utf-8", env=env, timeout=30)
            finally:
                server.shutdown()
                thread.join()
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(len(received), 5)
            session_id = result.stdout.split()[1]
            self.assertIn(session_id, received[0]["messages"][0]["content"])
            self.assertEqual(received[0]["messages"][-1]["content"], request)
            self.assertTrue(received[0]["response_format"]["json_schema"]["strict"])
            self.assertIn("Collect snapshot?", result.stdout)
            self.assertEqual(stepwise.returncode, 0, stepwise.stdout + stepwise.stderr)
            self.assertEqual(declined.returncode, 1, declined.stdout + declined.stderr)
            sent = [json.loads(r["messages"][-1]["content"])["observed"] for r in received[1:]]
            self.assertEqual(sent[0], [])
            self.assertEqual(sent[1][0]["exit_code"], 0)
            self.assertIn("git version", sent[1][0]["stdout"])
            self.assertEqual(sent[1][0]["verification"], "exit_zero")
            self.assertEqual(sent[2][-1], {"operation": "export", "artifact": "ports.json",
                                         "verification": "report_read_back_and_published"})
            self.assertEqual(sent[3], [])
            self.assertIn("listeners", json.loads((Path(folder) / "ports.json").read_text()))

    def test_non_execution_results_bypass_approval(self):
        for operation, phase in (("clarify", "clarification_required"), ("complete", "failed")):
            with self.subTest(operation=operation):
                plan = TaskPlan(operation=operation, filename=None, message="Check the result.")
                run, confirm, show, write = (Mock() for _ in range(4))
                with patch("shell_agent.planner.plan_task", return_value=plan):
                    self.assertEqual(natural_task(run, "request", None, confirm, show, write), 2)
                self.assertEqual(run.transition.call_args.args[1], phase)
                confirm.assert_not_called()
                write.assert_not_called()

    def test_rejects_incompatible_planner_payloads(self):
        for fields in (
            dict(operation="clarify", filename=None, message=" "),
            dict(operation="complete", filename="report.json", message="Done"),
            dict(operation="git_status", filename=None, message="Done"),
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                TaskPlan(**fields)
