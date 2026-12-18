"""The browser harness waits for Edge when Edge's launcher exits first.

**What it holds.** `harness.Site` starts headless Edge and polls its debugging port. Edge's
launcher process can hand off to the browser it starts and exit 0 before that port answers; under
load this happened in `deploy.py prepare`'s gate on 2026-11-23, and the harness, which stopped
polling as soon as the launcher had exited, raised "headless Edge did not answer" within about two
seconds in browser test files that pass when run alone. The harness now keeps polling after a
launcher that exited 0, and gives up early only on a failed exit.

**How.** No real Edge runs. The launcher is replaced by a Python process that exits 0 at once
(`subprocess.Popen` patched in the harness module), and a small HTTP server starts answering
`/json/version` on the harness's chosen port one second later. `_start_edge` must return; on the
harness before the fix it raised. A launcher that exits 1 must still raise, and quickly.
Standard library only; nothing outside a temporary profile folder is touched.
"""
import http.server
import os
import socketserver
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
import harness  # noqa: E402

REAL_POPEN = subprocess.Popen


class _Version(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"Browser": "stand-in"}')

    def log_message(self, *args):
        pass


def _launcher(exit_code):
    """A Popen that runs a Python process exiting with `exit_code` in place of Edge."""
    def popen(cmd, *args, **kwargs):
        return REAL_POPEN([sys.executable, "-c", "import sys; sys.exit(%d)" % exit_code],
                          *args, **kwargs)
    return popen


def _bare_site():
    site = harness.Site.__new__(harness.Site)
    site.server = site.edge = site.job = site.profile = site.port = None
    return site


class LauncherExitsFirst(unittest.TestCase):
    def setUp(self):
        self.port = harness._free_port()
        self.server = None

    def tearDown(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    def _answer_later(self, delay):
        def serve():
            time.sleep(delay)
            self.server = socketserver.TCPServer(("127.0.0.1", self.port), _Version)
            self.server.serve_forever(poll_interval=0.1)
        threading.Thread(target=serve, daemon=True).start()

    def test_a_launcher_exiting_0_is_waited_past(self):
        self._answer_later(1.0)
        site = _bare_site()
        try:
            with mock.patch.object(harness, "_free_port", return_value=self.port), \
                 mock.patch.object(harness.subprocess, "Popen", _launcher(0)):
                site._start_edge()       # raises on the harness before the fix
            self.assertEqual(site.port, self.port)
        finally:
            site.close()

    def test_a_failed_launcher_still_stops_early(self):
        site = _bare_site()
        start = time.monotonic()
        try:
            with mock.patch.object(harness, "_free_port", return_value=self.port), \
                 mock.patch.object(harness.subprocess, "Popen", _launcher(1)):
                with self.assertRaises(RuntimeError) as caught:
                    site._start_edge()
            self.assertLess(time.monotonic() - start, 10)
            self.assertIn("did not answer", str(caught.exception))
        finally:
            site.close()


if __name__ == "__main__":
    unittest.main()
