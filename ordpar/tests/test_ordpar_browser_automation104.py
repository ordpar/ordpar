"""Site decisions 104: our own browser tests are never counted as readers.

The site's counting (`ordpar/site/events.js`) sends nothing from a browser that reports it is
driven by automation (`navigator.webdriver`). The privacy page says our own automatic tests are such
a browser. So the harness (`browser/harness.py`) launches Edge with `--enable-automation`, and this
file checks that it does, and that the browser then reports itself as automated, on a computer and a
phone (`browser/automation104.js`), on the front page and an article. Where `events.js` is on the
page, its `quiet()` is never '' (nothing may be sent): 'off' while the counting is off, 'webdriver'
once it is on.

Found 2026-12-01 by a run of the browser tests with the counting on: without the switch `navigator.webdriver`
read false and about 450 page views of one test run reached a local receiver; after the go-live the
check `deploy.py push` runs against ordpar.no would have been counted. The first case fails on the
harness before the fix; the browser cases fail on it too (webdriver false).

`ORDPAR_TEST_BASE=https://ordpar.no` runs the browser cases on the live site. Skipped without Edge,
bun or a build (the launch-command case runs always).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

SITE = None
RESULTS = {}
SKIP = harness.skip_reason()
PATHS = ("/", "/bm-en/24627/")


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_automation104: browser cases skipped —", SKIP)
        return
    SITE = harness.Site()
    for path in PATHS:
        RESULTS[path] = SITE.check("automation104.js", {"path": path}, timeout=120)["cases"]


def tearDownModule():
    if SITE:
        SITE.close()


class LaunchCommand(unittest.TestCase):

    def test_the_harness_asks_for_automation(self):
        src = open(harness.__file__, encoding="utf-8").read()
        start = src.index("def _start_edge")
        body = src[start:src.index("\n    def ", start + 10)]
        self.assertIn('"--enable-automation"', body)


@unittest.skipIf(SKIP, SKIP or "")
class Browser(unittest.TestCase):

    def test_webdriver_true_everywhere(self):
        for path in PATHS:
            for c in RESULTS[path]:
                with self.subTest(path=path, device=c["device"]):
                    self.assertTrue(c["webdriver"])

    def test_the_counting_stays_quiet(self):
        for path in PATHS:
            for c in RESULTS[path]:
                with self.subTest(path=path, device=c["device"]):
                    if c["quiet"] is not None:
                        self.assertIn(c["quiet"], ("off", "webdriver"))


if __name__ == "__main__":
    unittest.main()
