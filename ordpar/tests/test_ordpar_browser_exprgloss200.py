"""Site decisions 200: a fixed expression's summary gloss shows nowhere on the site; in its place
is what a fixed expression with no gloss shows (headless Edge, `browser/exprgloss200.js`).

On a computer and a phone, each in light and dark:

* *i går morges* (106736, a fixed expression whose library row stores the gloss "yesterday
  morning", the deck's): its page has no gloss line under the headword, and its Eng. phrase box
  still reads "yesterday morning";
* its list-view row (a search for "i går morges") shows its first sense's English, "in the morning
  of the day before today", without the gloss's class and in the weight of the unglossed
  expression *i går kveld* (102532)'s row, not the gloss's semibold;
* its suggestion (typing "i går morges") shows its Eng. phrase, "yesterday morning", in the weight
  of *i går kveld*'s suggestion ("last night", its Eng. phrase);
* the control *borgerlig* (7049, an ordinary word with a gloss): its gloss line under the
  headword, its row's snippet in the gloss's class and semibold.

Other fixed expressions with a stored gloss that the site now reads as unglossed, any of which
would serve: *i går* (106735), *i morges* (103977), *i fjor* (113185), *i alt* (107572), *med en
gang* (102249), *ha det* (102539).

`ORDPAR_TEST_OUT` names another built folder (the build before 200, 317f532d780e0176, fails: a
gloss line on 106736, its row and suggestion the gloss in semibold);
`ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site.
`ORDPAR_EXPRGLOSS200_SHOTS=<folder>` also photographs 106736's page in each run. Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

IGAR, KVELD, BORGERLIG = 106736, 102532, 7049
ARGS = {"pages": [IGAR, KVELD, BORGERLIG],
        "rows": [["i går morges", IGAR], ["i går kveld", KVELD], ["borgerlig", BORGERLIG]],
        "suggest": ["i går morges", "i går kveld"]}
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone-light", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_exprgloss200: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_EXPRGLOSS200_SHOTS")
    for name, a in RUNS:
        a = dict(a, **ARGS)
        if shots:
            os.makedirs(shots, exist_ok=True)
            a["shots"] = {"dir": shots.replace("\\", "/"), "prefix": name, "id": IGAR}
        RESULT[name] = SITE.check("exprgloss200.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class ExpressionGloss(unittest.TestCase):

    def test_a_the_theme_took(self):
        for name, a in RUNS:
            self.assertEqual(RESULT[name]["dark"], a["dark"], name)

    def test_b_no_gloss_line_on_the_expression(self):
        for run, _a in RUNS:
            pg = RESULT[run]["pages"][str(IGAR)]
            where = "%s on %s" % (run, RESULT[run]["base"])
            self.assertEqual(pg["glossLines"], 0, "%s: %s" % (where, pg["glosses"]))
            self.assertNotIn("yesterday morning", pg["head"], where)
            self.assertEqual(pg["phrase"], "yesterday morning", where)
            # the unglossed sibling the same: no gloss line, its Eng. phrase box
            k = RESULT[run]["pages"][str(KVELD)]
            self.assertEqual(k["glossLines"], 0, run)
            self.assertEqual(k["phrase"], "last night", run)

    def test_c_the_row_shows_what_an_unglossed_expression_shows(self):
        for run, _a in RUNS:
            r, k = RESULT[run]["rows"][str(IGAR)], RESULT[run]["rows"][str(KVELD)]
            where = "%s on %s" % (run, RESULT[run]["base"])
            self.assertIsNotNone(r, "%s: no row for 106736" % where)
            self.assertIsNotNone(k, "%s: no row for 102532" % where)
            self.assertEqual(r["text"], "in the morning of the day before today", "%s: %s" % (where, r))
            self.assertNotIn("ordpar-sgloss", r["cls"], where)
            self.assertNotIn("ordpar-sgloss", k["cls"], where)
            self.assertEqual(r["weight"], k["weight"], "%s: %s vs %s" % (where, r, k))

    def test_d_the_suggestion_shows_what_an_unglossed_expression_shows(self):
        for run, _a in RUNS:
            s, k = RESULT[run]["suggest"]["i går morges"], RESULT[run]["suggest"]["i går kveld"]
            where = "%s on %s" % (run, RESULT[run]["base"])
            self.assertTrue(s.get("option", "").startswith("i går morges"), "%s: %s" % (where, s))
            self.assertEqual(s["text"], "yesterday morning", where)
            self.assertEqual(k["text"], "last night", where)
            self.assertEqual(s["weight"], k["weight"], "%s: %s vs %s" % (where, s, k))

    def test_e_the_control_keeps_its_gloss(self):
        for run, _a in RUNS:
            pg = RESULT[run]["pages"][str(BORGERLIG)]
            self.assertEqual(pg["glossLines"], 1, run)
            self.assertTrue(pg["glosses"][0]["text"].startswith("non-socialist"), run)
            self.assertTrue(pg["glosses"][0]["shown"], run)
            r = RESULT[run]["rows"][str(BORGERLIG)]
            self.assertIn("ordpar-sgloss", r["cls"], run)
            self.assertTrue(r["text"].startswith("non-socialist"), run)
            self.assertEqual(r["weight"], "600", run)


if __name__ == "__main__":
    unittest.main()
