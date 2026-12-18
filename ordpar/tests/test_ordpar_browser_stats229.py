# -*- coding: utf-8 -*-
"""Site decisions 229 (Robin, 2026-12-18): the three tabs of Robin's ``/reports`` page in a browser
(`ordpar/tests/browser/stats229.js`), the page served by `scripts/serve.py` and reading the
receiver's stand-in (`ordpar/receiver/tools/local.mjs`) over a database seeded around today's date
(`test_ordpar_stats229.seed`), with one open report and one open set of survey answers.

* **As loaded**: Reports chosen and the hash ``#reports``; the labels "Reports (1)", "Survey answers
  (1)", "Statistics"; the survey's answers in their own tab, none in the reports'; nothing of the
  statistics read before their tab opens.
* **Statistics by a click**: the hash ``#stats``; the days newest first, today's row marked "so far"
  with today's codes, the days before with their readers, page views and pages per reader, a bar;
  the months; the installs' total; the note on what the numbers count, shown; no table of hours
  (page views per day only: Robin, 2026-12-18).
* **The hash**: a reload lands on Statistics; ``/reports#surveys`` on Survey answers; the arrow
  keys move between the tabs.
* **A receiver that does not answer**: the tab says so.

The page is the private repository's (decisions 184): skipped without it, without bun or without
the browser.
"""
import datetime
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, HERE)
import harness  # noqa: E402
from test_ordpar_stats229 import seed, _free_port  # noqa: E402

ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
RECEIVER = os.path.join(ORDPAR, "receiver")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
HAVE_READER = importlib.util.find_spec("reports_page") is not None
TOKEN = "browser-stats-token-0123456789abcdef"

SKIP = (harness.skip_reason() or (None if shutil.which("bun") else "bun is not on PATH")
        or (None if HAVE_READER else "scripts/reports_page.py is not here (the private repository's)"))
R = {}
DEAD = {}
TODAY = None


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Origin": "http://127.0.0.1:1", "Content-Type": "text/plain;charset=UTF-8"})
    with urllib.request.urlopen(req, timeout=10) as res:
        return res.status


def setUpModule():
    global TODAY
    if SKIP:
        print("test_ordpar_browser_stats229: skipped —", SKIP)
        return
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    TODAY = datetime.datetime.now(datetime.timezone.utc).date()
    db = os.path.join(tmp.name, "stand-in.sqlite")
    seed(db, TODAY)
    proc = subprocess.Popen([shutil.which("bun"), "tools/local.mjs", "--port", "0", "--db", db], cwd=RECEIVER,
                            env=dict(os.environ, REPORTS_TOKEN=TOKEN), stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def stop():
        try:
            proc.stdin.close()
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        proc.stdout.close()
    unittest.addModuleCleanup(stop)
    line = proc.stdout.readline().decode("utf-8", "replace").strip()
    if not line.startswith("listening "):
        raise RuntimeError("the stand-in did not start: %r" % line)
    url = line.split(" ", 1)[1]
    _post(url + "/report", {"id": 1000, "text": "a report", "category": "other", "reply": None, "build": None})
    _post(url + "/survey", {"answers": {"again": "yes"}, "follow": None})
    access = os.path.join(tmp.name, "ordpar-reports.json")

    def write_access(u):
        with open(access, "w", encoding="utf-8") as f:
            json.dump({"url": u, "token": TOKEN}, f)
    write_access(url)
    old = os.environ.get("ORDPAR_REPORTS_FILE")
    os.environ["ORDPAR_REPORTS_FILE"] = access

    def restore():
        if old is None:
            os.environ.pop("ORDPAR_REPORTS_FILE", None)
        else:
            os.environ["ORDPAR_REPORTS_FILE"] = old
    unittest.addModuleCleanup(restore)
    import serve
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def shut():
        httpd.shutdown()
        httpd.server_close()
    unittest.addModuleCleanup(shut)
    site = harness.Site(serve=False)
    site.base = "http://127.0.0.1:%d" % httpd.server_address[1]
    R.update(site.check("stats229.js", {"mode": "page"}, mapped=False))
    write_access("http://127.0.0.1:%d" % _free_port())
    DEAD.update(site.check("stats229.js", {"mode": "dead"}, mapped=False))


@unittest.skipIf(SKIP, SKIP or "")
class Tabs(unittest.TestCase):

    def day(self, n):
        return (TODAY - datetime.timedelta(days=n)).isoformat()

    def test_a_as_loaded(self):
        got = R["loaded"]
        self.assertEqual(got["hash"], "#reports")
        self.assertEqual([t["text"] for t in got["tabs"]], ["Reports (1)", "Survey answers (1)", "Statistics"])
        self.assertEqual([t["selected"] for t in got["tabs"]], ["true", "false", "false"])
        self.assertEqual([t["tabIndex"] for t in got["tabs"]], [0, -1, -1])
        self.assertEqual(got["panels"], {"panel-reports": True, "panel-surveys": False, "panel-stats": False})
        self.assertEqual((got["reportsInReports"], got["surveysInReports"], got["surveysInSurveys"]), (1, 0, 1))
        self.assertEqual((got["statsDrawn"], got["ststate"]), (0, ""))      # read only when the tab opens

    def test_b_statistics(self):
        got = R["stats"]
        self.assertEqual(got["hash"], "#stats")
        self.assertEqual(got["panels"], {"panel-reports": False, "panel-surveys": False, "panel-stats": True})
        self.assertEqual([t["selected"] for t in got["tabs"]], ["false", "false", "true"])
        self.assertIn("UTC from http://127.0.0.1:", got["ststate"])
        if not got["days"][0]["cells"][0].startswith(self.day(0)):
            self.skipTest("the UTC day turned during the test")
        self.assertEqual(got["dayRows"], 30)
        self.assertEqual(got["days"][0]["cells"], [self.day(0) + " (today, so far)", "3", "5", "1.7"])
        self.assertTrue(got["days"][0]["sofar"])
        self.assertEqual(got["days"][1]["cells"], [self.day(1), "12", "30", "2.5"])
        self.assertFalse(got["days"][1]["sofar"])
        self.assertEqual(got["days"][1]["bar"], "100%")
        self.assertEqual(got["days"][2]["cells"], [self.day(2), "8", "16", "2.0"])
        self.assertEqual(got["months"][-1], ["2025-06", "7", "1", "0", "3"])
        self.assertEqual(got["installs"], "Installs in all: 5")
        self.assertTrue(got["noteVisible"])
        self.assertEqual(got["hourly"], 2)          # the days and the months: no hourly table (Robin, 2026-12-18)
        for words in ("distinct daily codes", "every page opened", "robots", "Add to Home Screen"):
            self.assertIn(words, got["note"])

    def test_c_the_hash(self):
        self.assertEqual(R["reloaded"], {"hash": "#stats", "drawn": True, "panels": {
            "panel-reports": False, "panel-surveys": False, "panel-stats": True}})
        got = R["surveys"]
        self.assertEqual(got["hash"], "#surveys")
        self.assertEqual(got["panels"], {"panel-reports": False, "panel-surveys": True, "panel-stats": False})
        self.assertEqual(got["items"], 1)
        self.assertEqual(got["statsRead"], "")
        self.assertEqual(R["keys"], {"hash": "#stats", "focused": "tab-stats", "panels": {
            "panel-reports": False, "panel-surveys": False, "panel-stats": True}})

    def test_d_a_receiver_that_does_not_answer(self):
        self.assertEqual(DEAD["dead"]["cls"], "err")
        self.assertIn("did not answer", DEAD["dead"]["text"])
        self.assertEqual(DEAD["dead"]["tables"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
