from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from shell_agent.https_fetch import FetchRequest, public_ip
from shell_agent.planner import TaskPlan
from shell_agent.state import State
from shell_agent.tasks import natural_task, run_fetch
from shell_agent.windows_sandbox import EXPORT_LIMIT


CSV = b'id,name,unused\n1,"A,B",x\n2,Z,y\n'


class FixtureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append((self.path, self.headers))
        if self.path == "/wait":
            self.server.release.wait(4)
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "https://127.0.0.1/private")
            self.end_headers()
            return
        self.send_response(200)
        if self.path != "/unbounded":
            size = EXPORT_LIMIT + 1 if self.path == "/oversized" else len(CSV)
            self.send_header("Content-Length", str(size))
        self.end_headers()
        if self.path != "/oversized":
            self.wfile.write(b"x" * (EXPORT_LIMIT + 1) if self.path == "/unbounded" else CSV)

    def log_message(self, *_):
        pass


class FetchTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enter_cleanup(tempfile.TemporaryDirectory()))
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.state = State(root / "state")
        self.addCleanup(self.state.db.close)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        self.addCleanup(self.server.server_close)
        self.server.requests = []
        self.server.release = threading.Event()
        self.addCleanup(self.server.release.set)
        cert = Path(__file__).parent / "fixtures" / "https-local-cert.pem"
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(cert, cert.with_name("https-local-key.pem"), password="local-test-only")
        self.server.socket = server_context.wrap_socket(self.server.socket, server_side=True)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.port = self.server.server_port
        self.origin = f"https://download.test:{self.port}"
        client_context = ssl.create_default_context(cafile=str(cert))
        self.enter_cleanup(patch("shell_agent.https_fetch.ssl.create_default_context", return_value=client_context))
        self.resolve = self.enter_cleanup(patch("shell_agent.https_fetch.socket.getaddrinfo", return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("8.8.8.8", self.port))]))
        # Keep production public-address checks and hostname verification; only
        # route the single pinned socket to our private TLS fixture.
        original_connect = socket.socket.connect
        def connect(sock, address):
            self.assertEqual(address, ("8.8.8.8", self.port))
            return original_connect(sock, self.server.server_address)
        self.enter_cleanup(patch.object(socket.socket, "connect", connect))

    def enter_cleanup(self, manager):
        stack = ExitStack()
        self.addCleanup(stack.close)
        return stack.enter_context(manager)

    def fetch(self, path, answers=(True, True), *, request=None, destination="input.csv"):
        run = self.state.start(self.workspace)
        fetch = FetchRequest(url=self.origin + path, destination=destination)
        text = f"Download {fetch.url} to {destination}." if request is None else request
        approvals = iter(answers)
        messages = []
        status = run_fetch(run, fetch, text, lambda _: next(approvals), messages.append, [], None)
        return status, messages

    def test_two_approvals_gate_network_and_disk(self):
        self.assertEqual(self.fetch("/one", (False,))[0], 1)
        self.resolve.assert_not_called()
        self.assertEqual(self.fetch("/one", (True, False))[0], 1)
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assertEqual(self.fetch("/two?format=csv")[0], 0)
        self.assertEqual((self.workspace / "input.csv").read_bytes(), CSV)
        self.assertEqual([p for p, _ in self.server.requests], ["/one", "/two?format=csv"])
        for _, headers in self.server.requests:
            self.assertEqual(headers["Host"], f"download.test:{self.port}")
            self.assertNotIn("Authorization", headers)
            self.assertNotIn("Cookie", headers)
        self.assertEqual(self.fetch("/collision", ())[0], 2)
        self.assertEqual(len(self.server.requests), 2)

    def test_download_then_project_through_default_task_engine(self):
        request = (f"Download {self.origin}/raw to input.csv, then select the name and id columns "
                   "from input.csv and save to summary.csv.")
        plans = [
            TaskPlan(operation="fetch_https", fetch={"url": self.origin + "/raw", "destination": "input.csv"},
                     output_files=[{"path": "input.csv"}, {"path": "summary.csv"}]),
            TaskPlan(operation="project_csv", projection={"source": "input.csv", "destination": "summary.csv",
                                                         "columns": ["name", "id"]}),
            TaskPlan(operation="complete", message="Prepared the two files."),
        ]
        (self.workspace / "keep.txt").write_bytes(b"unchanged")
        prompts = []
        run = self.state.start(self.workspace)
        with patch("shell_agent.planner.plan_task", side_effect=plans):
            code = natural_task(run, request, None, lambda p: (prompts.append(p) or True), lambda _: None,
                                lambda *_: None, stepwise=True)
        self.assertEqual(code, 0)
        self.assertEqual(len(prompts), 4)
        self.assertEqual([p for p, _ in self.server.requests], ["/raw"])
        self.assertEqual((self.workspace / "input.csv").read_bytes(), CSV)
        import csv
        text = (self.workspace / "summary.csv").read_text(encoding="utf8")
        self.assertEqual(list(csv.reader(io.StringIO(text))), [["name", "id"], ["A,B", "1"], ["Z", "2"]])
        self.assertEqual((self.workspace / "keep.txt").read_bytes(), b"unchanged")
        self.assertEqual(sorted(p.name for p in self.workspace.iterdir()), ["input.csv", "keep.txt", "summary.csv"])

    def test_model_cannot_supply_or_change_url_or_filename(self):
        for request in [f"Download {self.origin}/different to input.csv", f"Download {self.origin}/one to other.csv",
                        f"Download {self.origin}/one.zip to input.csv", f"Download {self.origin}/one to our-input.csv"]:
            self.assertEqual(self.fetch("/one", (), request=request)[0], 2)
        run = self.state.start(self.workspace)
        plan = TaskPlan(operation="fetch_https", fetch={"url": self.origin + "/raw", "destination": "input.csv"})
        with patch("shell_agent.planner.plan_task", return_value=plan):
            status = natural_task(run, "Explain this CSV.", None, lambda _: self.fail("unexpected approval"),
                                  lambda _: None, lambda *_: None,
                                  planner_context=f"Download {self.origin}/raw to input.csv")
        self.assertEqual(status, 2)
        self.resolve.assert_not_called()

    def test_non_public_address_in_any_answer_blocks_connection(self):
        for address in ["127.0.0.1", "169.254.169.254", "10.1.2.3", "224.0.0.1", "100.64.1.2",
                        "::1", "::ffff:127.0.0.1", "64:ff9b::a00:1", "2002:a00:1::1", "fc00::1", "fe80::1"]:
            self.assertFalse(public_ip(address), address)
        self.resolve.return_value.append((socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", self.port)))
        self.assertEqual(self.fetch("/one", (True,))[0], 1)
        self.assertEqual(self.server.requests, [])

    def test_redirect_timeout_and_size_limit_never_publish(self):
        for path in ["/redirect", "/oversized", "/unbounded"]:
            self.assertEqual(self.fetch(path, (True,))[0], 1)
        with patch("shell_agent.https_fetch.TIME_LIMIT", 0.25):
            started = time.monotonic()
            self.assertEqual(self.fetch("/wait", (True,))[0], 1)
            self.assertLess(time.monotonic() - started, 2)
        self.assertEqual([p for p, _ in self.server.requests], ["/redirect", "/oversized", "/unbounded", "/wait"])
        self.assertEqual(list(self.workspace.iterdir()), [])
