import csv
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from monitor import probe


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response({"/health": 200, "/redirect": 302}.get(self.path, 503))
        if self.path == "/redirect":
            self.send_header("Location", "/health")
        self.end_headers()

    def log_message(self, *args):
        pass


class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def invoke(self, path, *args):
        return subprocess.run([sys.executable, str(Path(__file__).with_name("monitor.py")), "--host",
                               "127.0.0.1", "--port", str(self.server.server_port),
                               "--scheme", "http", "--path", path, *args],
                              capture_output=True, text=True, timeout=10)

    def test_healthy_service_and_history(self):
        with tempfile.TemporaryDirectory() as temp:
            history = Path(temp) / "history.csv"
            result = self.invoke("/health", "--csv", str(history))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([row["state"] for row in json.loads(result.stdout)["checks"]], ["OK"] * 3)
            self.assertEqual(self.invoke("/health", "--csv", str(history)).returncode, 0)
            with history.open(newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[2]["detail"], "HTTP 200")

    def test_http_failure_doesnt_mean_tcp_failure(self):
        result = self.invoke("/unavailable")
        self.assertEqual(result.returncode, 1)
        self.assertEqual([row["state"] for row in json.loads(result.stdout)["checks"]],
                         ["OK", "OK", "FAIL"])

    def test_dns_failure_skips_downstream_checks(self):
        with patch("monitor.socket.getaddrinfo", side_effect=OSError("DNS unavailable")):
            rows = probe("app.example", 443, "/", 1, "https")
        self.assertEqual([row["state"] for row in rows], ["FAIL", "SKIP", "SKIP"])

    def test_tcp_failure_skips_http(self):
        with patch("monitor.tcp_check", side_effect=OSError("Connection refused")):
            rows = probe("127.0.0.1", 443, "/", 1, "https")
        self.assertEqual([row["state"] for row in rows], ["OK", "FAIL", "SKIP"])

    def test_redirect_not_followed(self):
        result = self.invoke("/redirect")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["checks"][-1]["detail"], "HTTP 302")


if __name__ == "__main__":
    unittest.main()
