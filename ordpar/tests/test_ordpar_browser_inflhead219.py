"""Site decisions 219 (2026-12-15): the inflected-form heading as the browser draws it (headless
Edge, through `browser/inflhead219.js`).

* **"also"**: *buffer* and *hus* (a headword above the form section) read "*buffer* is also an
  inflected form of:"; *gikk* (a form only) "*gikk* is an inflected form of:"; on the word page
  `/bm-en/buffer/` opened directly and in compact mode (`#popup=on`) as on the search page; the
  form page `/bm-en/gikk/` without.
* **Italics**: the word is an `<i class="ordpar-searched" lang="nb">`, italic, in the heading's own
  weight and colour, with no quotation marks; the miss keeps them ("Could not find “bufer”.").
* **Two sections differing in capitals**: *essen* one section; *Essen* "Essen" then "essen ... also";
  *ESSEN* both, the second with "also", no article twice; *a-en* one section, counted once.

In the list view as set by default, always (`on`) and never (`off`), light and night, on a
computer and on a phone. The rules over the index and the built pages:
`test_ordpar_inflhead219.py`. `ORDPAR_TEST_SHOTS=<dir>` saves a screenshot of every case of the
computer's default runs, light and night. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

CASES = [
    {"name": "buffer", "q": "buffer"},
    {"name": "hus", "q": "hus"},
    {"name": "gikk", "q": "gikk"},
    {"name": "Essen", "q": "Essen"},
    {"name": "essen", "q": "essen"},
    {"name": "ESSEN", "q": "ESSEN"},
    {"name": "a-en", "q": "a-en"},
    {"name": "bufer", "q": "bufer"},
    {"name": "page-buffer", "page": "buffer"},
    {"name": "page-gikk", "page": "gikk"},
    {"name": "popup-buffer", "page": "buffer", "hash": "#popup=on"},
]
RUNS = {
    "computer-default-light": dict(mobile=False, listview=None, night=False),
    "computer-default-night": dict(mobile=False, listview=None, night=True),
    "computer-on-light": dict(mobile=False, listview="on", night=False),
    "computer-off-light": dict(mobile=False, listview="off", night=False),
    "phone-default-light": dict(mobile=True, listview=None, night=False),
}
SITE = None
RESULT = {}
SKIP = harness.skip_reason()
SHOTS = os.environ.get("ORDPAR_TEST_SHOTS")
MARKS = "“”"


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_inflhead219: skipped —", SKIP)
        return
    SITE = harness.Site()
    for name, a in RUNS.items():
        a = dict(a, cases=CASES)
        if SHOTS and name.startswith("computer-default"):
            os.makedirs(SHOTS, exist_ok=True)
            a["shots"] = {"dir": SHOTS.replace("\\", "/"), "prefix": name}
        RESULT[name] = SITE.check("inflhead219.js", a, timeout=900)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class InflectedHeading(unittest.TestCase):
    def each(self, case):
        for run, r in RESULT.items():
            self.assertNotIn("error", r, "%s: %s" % (run, r))
            st = r["got"][case]
            where = "%s, %s: %s" % (run, case, st)
            self.assertNotIn("error", st, where)
            self.assertTrue(st["settled"], "the results never settled: " + where)
            yield where, st

    def texts(self, st):
        return [h["text"] for h in st["heads"]]

    def italic(self, st, where):
        for h in st["heads"]:
            self.assertEqual((h["tag"], h["lang"], h["italic"]), ("I", "nb", "italic"), where)
            self.assertTrue(h["sameWeight"] and h["sameColour"], where)
            self.assertTrue(h["text"].startswith(h["word"] + " is "), where)
            self.assertFalse(any(m in h["text"] for m in MARKS), where)

    def test_a_also_under_a_headword(self):
        for case in ("buffer", "hus", "page-buffer", "popup-buffer"):
            word = case.split("-")[-1]
            for where, st in self.each(case):
                self.assertEqual(self.texts(st), ["%s is also an inflected form of:" % word], where)
                self.italic(st, where)

    def test_b_no_also_without_one(self):
        for case in ("gikk", "page-gikk"):
            for where, st in self.each(case):
                self.assertEqual(self.texts(st), ["gikk is an inflected form of:"], where)
                self.italic(st, where)

    def test_c_capitals(self):
        for where, st in self.each("essen"):
            self.assertEqual(self.texts(st), ["essen is an inflected form of:"], where)
            self.assertEqual(st["count"], st["heads"][0]["rows"], where)
        for where, st in self.each("Essen"):
            self.assertEqual(self.texts(st), ["Essen is an inflected form of:",
                                              "essen is also an inflected form of:"], where)
            self.italic(st, where)
            self.assertEqual(st["count"], sum(h["rows"] for h in st["heads"]), where)
        for where, st in self.each("ESSEN"):
            t = self.texts(st)
            self.assertEqual(len(t), 2, where)
            self.assertNotIn(" also ", t[0], where)
            self.assertIn(" also ", t[1], where)
            self.assertEqual(st["count"], sum(h["rows"] for h in st["heads"]), where)

    def test_d_a_en_counted_once(self):
        for where, st in self.each("a-en"):
            self.assertEqual(self.texts(st), ["a-en is an inflected form of:"], where)
            self.assertEqual(st["count"], 1, where)

    def test_e_the_miss_keeps_its_marks(self):
        for where, st in self.each("bufer"):
            self.assertEqual(st["miss"], "Could not find “bufer”.", where)
            self.assertEqual(st["heads"], [], where)


if __name__ == "__main__":
    unittest.main()
