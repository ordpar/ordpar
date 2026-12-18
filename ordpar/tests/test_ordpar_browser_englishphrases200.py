"""Site decisions 200, its follow-up: the English search finds a fixed expression by its English
set phrase (headless Edge, `browser/englishphrases200.js`).

Five English searches, on a computer in light and dark and on a phone in light and dark:

* *yesterday morning*: one result, *i går morges* (106736), so its article opens in full (a
  search with one result does, site decisions 148);
* *yesterday*: two rows, *gårsdag* (21779) and the fixed expression *i går* (106735), whose row
  shows its set phrase "yesterday" bold (`ordpar-en-hit`, weight 700, `lang="en"`);
* *in the nick of time*: rows for three fixed expressions, among them *i grevens tid* (102428),
  whose row's bold piece is the whole phrase;
* *first come, first served*, a set phrase with a comma: two rows, *først til mølla* (114887) and
  its longer form (115260), each with the whole phrase as one bold piece, not cut at the comma;
* *once bitten, twice shy*: one result, *brent barn skyr ilden* (109149), opened in full (*lock,
  stock and barrel*, *rubbel og bit* 104656, until the library of 2026-12-09, when *rubb og rake*
  104517 came to give it too).

Other comma phrases that would serve (2026-12-09): *as you sow, so shall you reap* (two rows),
*every Tom, Dick and Harry* (two), *six of one, half a dozen of the other* (two), *when in Rome,
do as the Romans do* (two), *lock, stock and barrel* (two).

`ORDPAR_TEST_OUT` names another built folder (the deploy clone of the live site fails: no fixed
expression is found, *yesterday* shows *gårsdag* alone); `ORDPAR_TEST_BASE=https://ordpar.no`
runs it against the live site. `ORDPAR_ENPHRASES200_SHOTS=<folder>` photographs each search's
results in each run. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

#: query -> (the fixed expression it finds, the ids of the rows (None: one result, opened in
#: full), the bold piece of that expression's row)
CASES = {"yesterday morning": (106736, None, None),
         "yesterday": (106735, [21779, 106735], "yesterday"),
         "in the nick of time": (102428, [102428], "in the nick of time"),
         "first come, first served": (114887, [114887, 115260], "first come, first served"),
         "once bitten, twice shy": (109149, None, None)}
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_englishphrases200: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_ENPHRASES200_SHOTS")
    for name, a in RUNS:
        b = dict(a, searches=[[q, c[0]] for q, c in CASES.items()])
        if shots:
            os.makedirs(shots, exist_ok=True)
            b["shots"] = {"dir": shots.replace("\\", "/"), "prefix": name}
        RESULT[name] = SITE.check("englishphrases200.js", b)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class EnglishPhrases(unittest.TestCase):

    def test_a_the_theme_took(self):
        for name, a in RUNS:
            self.assertEqual(RESULT[name]["dark"], a["dark"], name)

    def test_b_one_result_opens_in_full(self):
        for name, _a in RUNS:
            for q, (aid, rows, _bold) in CASES.items():
                if rows is not None:
                    continue
                f = RESULT[name]["found"][q]
                self.assertEqual(f["full"], [aid], "%s %r on %s: %s" % (name, q, RESULT[name]["base"], f))

    def test_c_the_rows_and_the_bold_phrase(self):
        for name, _a in RUNS:
            for q, (aid, rows, bold) in CASES.items():
                if rows is None:
                    continue
                f = RESULT[name]["found"][q]
                where = "%s %r on %s: %s" % (name, q, RESULT[name]["base"], f)
                for i in rows:
                    self.assertIn(i, f["rows"], where)
                hits = [p for p in f["pieces"] if p["hit"]]
                self.assertEqual([p["t"] for p in hits], [bold], where)
                self.assertEqual((hits[0]["w"], hits[0]["st"], hits[0]["lang"]),
                                 ("700", "normal", "en"), where)
                for p in f["pieces"]:
                    if not p["hit"]:
                        self.assertEqual(p["w"], "400", where)


if __name__ == "__main__":
    unittest.main()
