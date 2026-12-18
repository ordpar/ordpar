# -*- coding: utf-8 -*-
"""Site decisions 211 (Robin, 2026-12-08): a senseless page's small article shows its etymology
once, under its "Etymology" heading, in the line the `ety` setting picks, as the article does
(headless Edge, through `browser/minietym211.js`).

The case is Robin's: *fyllest* (18528, found only in set phrases), opened from *rett* (48355). Under
each `ety` value, the default included, the small article's body holds:

* each etymology line exactly ONCE (the fault: twice — once bare at the top, once in a copied
  "Etymology" section, because `mini.js` parsed the fetched page in quirks mode, where the class
  selector `.aB` (ordbok-expr) also matches `ab` (ordbok-inline), so the etymology section was
  copied again as if it were a set phrase);
* the "Etymology" heading, seen;
* the default and `en`: the English line seen, the Norwegian not; `no`: the Norwegian alone;
  `both`: both.

**Fails before the fix**: on the build of e2882e080 (live since 6 December) each line is in the body
twice and, under the default, the Norwegian line is seen in the copied section. Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

NB = "av lavtysk vulleisten, opprinnelig ‘utrette til fulle’"
EN = "from Low German vulleisten, originally 'to accomplish in full'"
ETY = ["", "en", "no", "both"]

SITE = None
RESULT = None
SKIP = harness.skip_reason()


def setUpModule():
    global SITE, RESULT
    if SKIP:
        print("test_ordpar_browser_minietym211: skipped —", SKIP)
        return
    SITE = harness.Site()
    RESULT = SITE.check("minietym211.js", dict(ety=ETY, page=48355, link=18528, nb=NB, en=EN),
                        timeout=180)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class SenselessMiniEtymology211(unittest.TestCase):

    def runs(self):
        self.assertEqual([r["ety"] for r in RESULT["runs"]], ETY, RESULT)
        for r in RESULT["runs"]:
            self.assertTrue(r["found"], r)
            yield r

    def test_each_line_once(self):
        for r in self.runs():
            self.assertEqual(r["nbCount"], 1, r)
            self.assertEqual(r["enCount"], 1, r)

    def test_under_its_heading(self):
        for r in self.runs():
            self.assertEqual(r["heads"], ["Etymology"], r)
            self.assertEqual(len(r["headsSeen"]), 1, r)

    def test_the_line_the_setting_picks(self):
        want = {"": (0, 1), "en": (0, 1), "no": (1, 0), "both": (1, 1)}
        for r in self.runs():
            self.assertEqual((r["nbSeen"], r["enSeen"]), want[r["ety"]], r)


if __name__ == "__main__":
    unittest.main()
