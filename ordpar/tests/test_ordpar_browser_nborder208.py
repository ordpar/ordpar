"""Site decisions 208 in a browser (headless Edge): a Norwegian search's results by CEFR level, A1
first, under the setting that orders the set phrases (`phraseorder`), only while the level boxes are
on.

Through `browser/nborder208.js`, on a computer in light and in dark and on a phone in light and in
dark:

* **the setting's words** on the settings page (the boxes on): *Order of set phrases and search
  results*, its choices *Same order as ordbokene.no* and *By CEFR level, A1 first*, and its "?";
* **the orders**: *fly* (`SEARCHES`) and the other searches, each opened at `/bm-en/#q=`: with the
  boxes on and the setting at *By CEFR level*, and since site decisions 226 (2026-12-17) with nothing
  stored, by level (`shown_order` with them) — for *fly* III, *fly, flyge*, I, II, IV; with the
  setting at level and the boxes off, or the boxes on and the setting at ordbokene.no's order, the
  results and the "is an inflected form of" rows in the order they always had (the Python twin's
  `shown_order` without levels over the served build's index);
* **the full view** (list view off): the full articles of *fly* by level;
* **a change redraws**: *fly* open, the setting changed on the page, to level, back, to level, the
  boxes off and on: the rows redrawn each time in the order the settings give, with no reload.

`ORDPAR_TEST_OUT` names another built folder (the deploy clone of the live site fails: its shards
carry no levels and its pages the old words); `ORDPAR_TEST_BASE` another copy served (its index
must be the one `ORDPAR_TEST_OUT` names, which the expectations are read from).
`ORDPAR_NBO208_SHOTS=<folder>` photographs the settings page at the setting and *fly*'s results by
level in each run. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import harness  # noqa: E402
from ordpar import build_index as B  # noqa: E402

#: the searches; the first is the one the full view, the redraw and the photographs use
SEARCHES = ["fly", "så", "var"]
#: fly by level, as ruled: III (A1), fly V / flyge (A2), I, II, IV (C)
FLY_BY_LEVEL = [15542, 15544, 15540, 15541, 15543]
RUNS = (("computer-light", dict(dark=False, mobile=False)), ("computer-dark", dict(dark=True, mobile=False)),
        ("phone-light", dict(dark=False, mobile=True)), ("phone-dark", dict(dark=True, mobile=True)))
WORDS = {"title": "Order of set phrases and search results",
         "choices": ["By CEFR level, A1 first", "Same order as ordbokene.no"]}   # 226: the default first

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def expected(by_level):
    idx = B.Index(os.path.join(harness.OUT, "index"))
    out = {}
    for q in SEARCHES:
        d = B.shown_order(idx.lookup(q), by_level)
        out[q] = {"results": [a["id"] for a in d["done"] + d["todo"]],
                  "forms": [[a["id"] for a in g["articles"]] for g in d["forms"]]}
    return out


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_nborder208: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_NBO208_SHOTS")
    for name, a in RUNS:
        b = dict(a, queries=SEARCHES)
        if shots:
            os.makedirs(shots, exist_ok=True)
            b["shots"] = {"dir": shots.replace("\\", "/"), "prefix": name}
        RESULT[name] = SITE.check("nborder208.js", b)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class NorwegianOrder(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.plain, cls.level = expected(False), expected(True)

    def test_a_the_runs(self):
        for name, a in RUNS:
            self.assertEqual(RESULT[name]["dark"], a["dark"], name)

    def test_b_the_words(self):
        for name, _a in RUNS:
            f = RESULT[name]["field"]
            self.assertIsNotNone(f, name)
            self.assertTrue(f["shown"], name)
            self.assertEqual(f["title"], WORDS["title"], name)
            self.assertEqual(f["choices"], WORDS["choices"], name)
            self.assertEqual(f["checked"], ["level"], name)                 # 226: the default
            self.assertIn("Same order as ordbokene.no: an article's set phrases alphabetically, and "
                          "a search's results in ordbokene.no's order, except that translated articles "
                          "come first", f["hint"] or "", name)

    def test_c_fly_by_level(self):
        self.assertEqual(self.level["fly"]["results"], FLY_BY_LEVEL)
        for name, _a in RUNS:
            self.assertEqual(RESULT[name]["states"]["level"]["fly"]["results"], FLY_BY_LEVEL,
                             "%s on %s" % (name, RESULT[name]["base"]))

    def test_d_each_state(self):
        for name, _a in RUNS:
            st = RESULT[name]["states"]
            for q in SEARCHES:
                where = "%s %s on %s" % (name, q, RESULT[name]["base"])
                # site decisions 226: nothing stored is by level
                for s in ("level", "plain"):
                    self.assertEqual(st[s][q], self.level[q], s + ": " + where)
                for s in ("boxesOff", "alpha"):
                    self.assertEqual(st[s][q], self.plain[q], s + ": " + where)

    def test_e_the_order_changes(self):
        # each search shows a different order by level, in its results or its form rows
        for q in SEARCHES:
            self.assertNotEqual(self.plain[q], self.level[q], q)

    def test_f_the_full_view(self):
        for name, _a in RUNS:
            self.assertEqual(RESULT[name]["full"]["results"], FLY_BY_LEVEL, name)

    def test_g_a_change_redraws(self):
        want = {"start": self.plain["fly"], "level": self.level["fly"], "back": self.plain["fly"],
                "again": self.level["fly"], "boxesOff": self.plain["fly"], "boxesOn": self.level["fly"]}
        for name, _a in RUNS:
            r = RESULT[name]["redraw"]
            for step, w in want.items():
                self.assertEqual({"results": r[step]["results"], "forms": r[step]["forms"]}, w,
                                 "%s %s" % (name, step))
                if step != "start":
                    self.assertFalse(r[step]["reloaded"], "%s %s" % (name, step))


if __name__ == "__main__":
    unittest.main()
