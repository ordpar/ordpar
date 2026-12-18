"""Site decisions 196 in the English search's result rows: a Norwegian word a summary gloss names is
in italics there, as everywhere else the gloss shows (headless Edge).

Two English searches, each finding several articles, so each shows the list of rows:

* *all*: the row of *alle* (846), "all · everything (as *alt*) · everyone, everybody (as
  *alle*)", the match in the first unit and the two mentions in the others;
* *bow*: the row of *bøye* (8560), "to bend · to bow (as *bøye seg*)", whose matched equivalent
  is the whole second unit, the mention inside it.

Read piece by piece (`browser/enmentions196.js`) with each piece's computed weight, style, tag and
language, on a computer in light and dark and on a phone in light and dark:

* the row is there, among two or more rows;
* each mention is a whole piece of its own, in an `em`, italic, `lang="nb"`: at weight 400 outside
  a match, at 700 inside one (it keeps the match's bold);
* the matched equivalent is bold (700) in `ordpar-en-hit`, `lang="en"`, upright but for the
  mention;
* the rest of the gloss is upright at 400.

`ORDPAR_TEST_OUT` names another built folder (the deploy clone of the live site fails: the
mentions are upright, in no `em`, `lang="en"`); `ORDPAR_TEST_BASE=https://ordpar.no` runs it against
the live site. `ORDPAR_ENM196_SHOTS=<folder>` photographs the rows in each run. Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

#: query -> (article, its mentions, its matched text, whether the mentions sit in the match)
CASES = {"all": (846, ["alt", "alle"], "all", False),
         "bow": (8560, ["bøye seg"], "to bow (as ", True)}
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_enmentions196: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_ENM196_SHOTS")
    for name, a in RUNS:
        for q, (aid, _m, _h, _in) in CASES.items():
            b = dict(a, q=q, id=aid)
            if shots:
                os.makedirs(shots, exist_ok=True)
                b = dict(b, shots={"dir": shots.replace("\\", "/"), "prefix": name})
            RESULT[name, q] = SITE.check("enmentions196.js", b)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class EnglishRows(unittest.TestCase):

    def piece(self, run, q, text):
        r = RESULT[run, q]
        for p in r["pieces"]:
            if p["t"].strip() == text.strip():
                return p
        self.fail("%s %s: no piece %r in %s on %s" % (run, q, text, r["pieces"], r["base"]))

    def test_a_the_theme_and_the_rows(self):
        for name, a in RUNS:
            for q, (aid, _m, _h, _in) in CASES.items():
                r = RESULT[name, q]
                self.assertEqual(r["dark"], a["dark"], name)
                self.assertTrue(r["found"], "%s %s: no row for %d on %s" % (name, q, aid, r["base"]))
                self.assertGreaterEqual(r["rows"], 2, (name, q))

    def test_b_the_mentions_in_italics_in_norwegian(self):
        for name, _a in RUNS:
            for q, (_aid, mentions, _h, inside) in CASES.items():
                for m in mentions:
                    p = self.piece(name, q, m)
                    self.assertEqual((p["tag"], p["st"], p["lang"]), ("em", "italic", "nb"),
                                     "%s %s: the mention is %s on %s" % (name, q, p, RESULT[name, q]["base"]))
                    self.assertEqual((p["w"], p["hit"]), ("700", True) if inside else ("400", False),
                                     "%s %s: the mention %s" % (name, q, p))

    def test_c_the_match_still_bold(self):
        for name, _a in RUNS:
            for q, (_aid, _m, match, _in) in CASES.items():
                p = self.piece(name, q, match)
                self.assertTrue(p["hit"], "%s %s: %s" % (name, q, p))
                self.assertEqual((p["w"], p["st"], p["lang"]), ("700", "normal", "en"),
                                 "%s %s: %s" % (name, q, p))

    def test_d_the_rest_upright(self):
        for name, _a in RUNS:
            for q, (_aid, mentions, match, _in) in CASES.items():
                for p in RESULT[name, q]["pieces"]:
                    if p["t"].strip() in mentions or p["hit"]:
                        continue
                    self.assertEqual((p["w"], p["st"]), ("400", "normal"), "%s %s: %s" % (name, q, p))


if __name__ == "__main__":
    unittest.main()
