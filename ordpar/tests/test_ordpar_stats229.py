# -*- coding: utf-8 -*-
"""Site decisions 229 (Robin, 2026-12-18): the counting's numbers on Robin's ``/reports`` page, read
through the receiver. The receiver's side (``GET /stats``: the token, the shape, the
numbers on seeded rows, nothing written by a read) is `ordpar/receiver/test/stats.test.js`, run by
`test_ordpar_receiver104.py`; the tabs in a browser, `test_ordpar_browser_stats229.py`.

Here, against the receiver's stand-in (`ordpar/receiver/tools/local.mjs`, the Worker's code under
bun) over a database seeded around today's date:

* **`reports_page.stats_json`** reads ``GET /stats`` with the token from the access file, as the
  reports are read: the days newest first (today's readers not counted yet in the list, counted so
  far apart), the months with their installs, the installs' total; a wrong token, no access file, a
  receiver that does not answer, and a receiver deployed before 229 (404) each said plainly.
* **Through serve.py**: ``/reports/stats.json`` answers it, the token never in it; it answers this
  computer only, as all of ``/reports``.
* **The page**: three tabs at the top (Reports, Survey answers, Statistics), the survey's section
  in its own tab and not in the reports', the statistics fetched from ``/reports/stats.json``, the
  note on what the numbers count; the token never in the page.

The page is the private repository's (decisions 184), so the file skips without it; and without bun.
"""
import datetime
import http.server
import importlib.util
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
RECEIVER = os.path.join(ORDPAR, "receiver")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

HAVE_READER = importlib.util.find_spec("reports_page") is not None
BUN = shutil.which("bun")
TOKEN = "stats-test-token-0123456789abcdef"


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def seed(path, today):
    """A stand-in database with every migration and a small history around ``today`` (a date)."""
    day = lambda n: (today - datetime.timedelta(days=n)).isoformat()   # noqa: E731
    db = sqlite3.connect(path)
    mig = os.path.join(RECEIVER, "migrations")
    for name in sorted(n for n in os.listdir(mig) if n.endswith(".sql")):
        with open(os.path.join(mig, name), encoding="utf-8") as f:
            db.executescript(f.read())
    db.executemany("INSERT INTO daily_readers (day, readers) VALUES (?, ?)",
                   [(day(1), 12), (day(2), 8), ("2025-06-10", 7)])
    db.executemany("INSERT INTO reader_codes (day, code) VALUES (?, ?)",
                   [(day(0), "c1"), (day(0), "c2"), (day(0), "c3")])
    db.executemany("INSERT INTO hourly_views (hour, views) VALUES (?, ?)",
                   [(day(0) + "T00", 5), (day(1) + "T12", 30), (day(2) + "T08", 16)])
    db.executemany("INSERT INTO installs (day, n) VALUES (?, ?)", [(day(1), 2), ("2025-06-10", 3)])
    db.commit()
    db.close()


@unittest.skipUnless(BUN, "bun is not on PATH")
@unittest.skipUnless(HAVE_READER, "scripts/reports_page.py is not here (the private repository's)")
class StatsTab(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.today = datetime.datetime.now(datetime.timezone.utc).date()
        db = os.path.join(cls.tmp.name, "stand-in.sqlite")
        seed(db, cls.today)
        env = dict(os.environ, REPORTS_TOKEN=TOKEN)
        cls.proc = subprocess.Popen([BUN, "tools/local.mjs", "--port", "0", "--db", db], cwd=RECEIVER, env=env,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        line = cls.proc.stdout.readline().decode("utf-8", "replace").strip()
        if not line.startswith("listening "):
            cls.proc.kill()
            raise RuntimeError("the stand-in did not start: %r" % line)
        cls.url = line.split(" ", 1)[1]
        cls.access = os.path.join(cls.tmp.name, "ordpar-reports.json")
        cls.old_env = os.environ.get("ORDPAR_REPORTS_FILE")
        os.environ["ORDPAR_REPORTS_FILE"] = cls.access
        cls.write_access(cls.url, TOKEN)
        import reports_page
        cls.rp = reports_page

    @classmethod
    def write_access(cls, url, token):
        with open(cls.access, "w", encoding="utf-8") as f:
            json.dump({"url": url, "token": token}, f)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.proc.stdin.close()
            cls.proc.wait(timeout=10)
        except Exception:
            cls.proc.kill()
        cls.proc.stdout.close()
        if cls.old_env is None:
            os.environ.pop("ORDPAR_REPORTS_FILE", None)
        else:
            os.environ["ORDPAR_REPORTS_FILE"] = cls.old_env
        cls.tmp.cleanup()

    def tearDown(self):
        self.write_access(self.url, TOKEN)

    def test_a_the_numbers(self):
        got = self.rp.stats_json()
        self.assertTrue(got["ok"], got)
        self.assertEqual(got["receiver"], self.url)
        st = got["stats"]
        day = lambda n: (self.today - datetime.timedelta(days=n)).isoformat()   # noqa: E731
        if st["today"]["day"] != day(0):
            self.skipTest("the UTC day turned during the test")
        self.assertEqual(st["today"], {"day": day(0), "readers": 3, "views": 5})
        self.assertEqual(len(st["days"]), 30)                       # the default; the history is longer
        self.assertEqual(st["days"][0], {"day": day(0), "readers": None, "views": 5})
        self.assertEqual(st["days"][1], {"day": day(1), "readers": 12, "views": 30})
        self.assertEqual(st["days"][2], {"day": day(2), "readers": 8, "views": 16})
        self.assertEqual(st["days"][3], {"day": day(3), "readers": 0, "views": 0})
        june = [m for m in st["months"] if m["month"] == "2025-06"]
        self.assertEqual(june, [{"month": "2025-06", "avg_daily_readers": 7, "days_counted": 1, "views": 0,
                                 "installs": 3}])
        self.assertEqual(st["months"][-1]["month"], "2025-06")      # newest first
        self.assertEqual(st["installs_total"], 5)
        self.assertNotIn("c1", json.dumps(got))                     # counts only, never a code
        self.assertNotIn(TOKEN, json.dumps(got))

    def test_b_failures_said_plainly(self):
        self.write_access(self.url, "wrong-token-0123456789abcdef")
        got = self.rp.stats_json()
        self.assertFalse(got["ok"])
        self.assertIn("401", got["message"])
        os.remove(self.access)
        self.assertIn("No access file", self.rp.stats_json()["message"])
        self.write_access("http://127.0.0.1:%d" % _free_port(), TOKEN)
        self.assertIn("did not answer", self.rp.stats_json()["message"])

    def test_c_a_receiver_before_229(self):
        class Old(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *a):
                pass
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), Old)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            self.write_access("http://127.0.0.1:%d" % httpd.server_address[1], TOKEN)
            got = self.rp.stats_json()
            self.assertFalse(got["ok"])
            self.assertIn("404", got["message"])
            self.assertIn("deploy", got["message"])
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_d_through_serve(self):
        import serve
        self.assertTrue(serve.local_only("/reports/stats.json"))
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            base = "http://127.0.0.1:%d" % httpd.server_address[1]
            with urllib.request.urlopen(base + "/reports/stats.json", timeout=20) as res:
                self.assertIn("application/json", res.headers.get("Content-Type"))
                text = res.read().decode("utf-8")
            data = json.loads(text)
            self.assertTrue(data["ok"], data)
            self.assertEqual(data["stats"]["installs_total"], 5)
            self.assertNotIn(TOKEN, text)
            with urllib.request.urlopen(base + "/reports", timeout=20) as res:
                html = res.read().decode("utf-8")
            self.assertNotIn(TOKEN, html)
            self.assertNotIn("innerHTML", html)
            self.assertIn("/reports/stats.json", html)
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_e_the_page_has_three_tabs(self):
        html = self.rp.page_html()
        tabs = re.findall(r'<button[^>]*role="tab"[^>]*>([^<]*)</button>', html)
        self.assertEqual([t.strip() for t in tabs], ["Reports", "Survey answers", "Statistics"])
        for name in ("reports", "surveys", "stats"):
            self.assertIn('id="panel-%s"' % name, html)
        # the survey's section in its own tab, not in the reports'
        at = {n: html.index('id="panel-%s"' % n) for n in ("reports", "surveys", "stats")}
        self.assertLess(at["reports"], at["surveys"])
        self.assertLess(at["surveys"], at["stats"])
        self.assertTrue(at["surveys"] < html.index('id="slist"') < at["stats"])
        self.assertTrue(at["reports"] < html.index('id="fixes"') < at["surveys"])
        # the note on what the numbers count (ordpar/docs/receiver.md)
        stats = html[at["stats"]:html.index("<script>")]
        for words in ("distinct", "every page opened", "robots", "install event", "Add to Home Screen"):
            self.assertIn(words, stats)


if __name__ == "__main__":
    unittest.main(verbosity=2)
