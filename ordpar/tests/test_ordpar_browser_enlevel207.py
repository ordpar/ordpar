"""Site decisions 207 in a browser (headless Edge): the English search's results in the order of the
entry number and the CEFR level, weighed equally, for every reader.

Through `browser/enlevel207.js`, on a computer in light and dark and on a phone in light and dark,
each with the settings at their defaults (the level boxes on since site decisions 226,
2026-12-17), and once more on a computer with the level boxes turned off (turned on until 226,
when on became the default): the addresses `/bm-en/#en=<word>` opened and the result rows read in the order drawn:

* *hike*: *fottur*, *tur*, *vandring*; *work*: *jobbe*, *arbeid*, *arbeide*; *run*: *løpe*,
  *drive*, *springe*; *walk*: *gå*, *gåtur*, *tur* (the first rows; the order measured for the
  ruling, *walk* repinned to the library of 2026-12-09);
* the same rows, in the same order, with the level boxes on and off: the order is not a setting.

`ORDPAR_TEST_OUT` names another built folder (the deploy clone of the live site fails: its order
puts *vandring* first for *hike*); `ORDPAR_TEST_BASE` another copy served.
`ORDPAR_ENL207_SHOTS=<folder>` photographs the results for *hike* in each run. Skipped without Edge,
bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

#: query -> its first rows' headwords, as measured for the ruling. "walk" gave gå, spasertur, tur
#: until the library of 2026-12-09, when spasertur's gloss became "stroll" and
#: gåtur ("walk", A2, entry 1) was translated: gå (A1, entry 2) and gåtur both score 1, gå first on
#: the band (12 against 6), then tur (A1, entry 3, score 2)
MEASURED = {"hike": ["fottur", "tur", "vandring"],
            "work": ["jobbe", "arbeid", "arbeide"],
            "run": ["løpe", "drive", "springe"],
            "walk": ["gå", "gåtur", "tur"]}
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)),
        ("levels-off", dict(dark=False, phone=False, levels=False)))   # 226: on is the default

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_enlevel207: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_ENL207_SHOTS")
    for name, a in RUNS:
        b = dict(a, queries=list(MEASURED))
        if shots:
            os.makedirs(shots, exist_ok=True)
            b["shots"] = {"dir": shots.replace("\\", "/"), "prefix": name, "q": "hike"}
        RESULT[name] = SITE.check("enlevel207.js", b)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class EnglishOrder(unittest.TestCase):

    def test_a_the_runs(self):
        for name, a in RUNS:
            r = RESULT[name]
            self.assertEqual(r["dark"], a["dark"], name)
            self.assertEqual(r["levelsOn"], a.get("levels", True), name)   # 226: on by default

    def test_b_the_measured_orders(self):
        for name, _a in RUNS:
            r = RESULT[name]
            for q, first in MEASURED.items():
                got = [x["word"] for x in r["results"][q]]
                self.assertEqual(got[:len(first)], first, "%s %s on %s: %s" % (name, q, r["base"], got))

    def test_c_not_a_setting(self):
        for name, _a in RUNS:
            self.assertEqual(RESULT[name]["results"], RESULT["light"]["results"], name)


if __name__ == "__main__":
    unittest.main()
