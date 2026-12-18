"""Site decisions 224, 226 and 227 (2026-12-17) in a browser (headless Edge, `browser/defaults226.js`):
the three new defaults, the fifth preset "Plain", and the one-time move of stored old defaults.

At 1,280 px (clicked) and 390 px (a phone, tapped), day, and at 390 px night:

* **Nothing stored**: on *hus* (24627) the head script's classes `ordpar-levels-on` and
  `ordpar-phraseorder-level` on `<html>` before the first level box is parsed (nothing moves on
  load); the headword's level box shown; every set-phrase section's translated blocks drawn by
  level, A1 first (226). The settings page lists each default first and checks it (decisions 107):
  "A link inside a small article" `inplace` first (224), "CEFR level after the headword" `on`,
  "Order of set phrases and search results" `level` (226); five presets, Default, Plain, English
  emphasized, Concise, For learners (227), Default pressed; the "?" box a line for each, Plain's in
  its approved words.
* **Plain pressed**: `levels` off, `phraseorder` alpha and `audio` off stored, Plain alone pressed;
  then **Default**: `levels` on, `phraseorder` level, `audio` back on (the sound Plain turned off
  comes back with the next preset, 227; one turned off by hand would stay off, `presets136`),
  Default alone pressed.
* **The one-time move**: with `nestminis` second, `levels` off, `phraseorder` alpha and `exeye` on
  stored and no mark, *hus* loaded once: inplace, on and level stored, `exeye` kept, the mark
  `ordpar-moved-226` stored, the classes and the level box there by the end of the load. Then `levels`
  off stored again and the page reloaded: kept, no box.
* **A link inside a small article** (224), nothing stored: on *båt* (8608), *skip (II)* (52833)
  opened, then *slagskip* (54202) pressed inside it: still one box, now *slagskip*, with the back
  line — not a second box.

Against today's build (the colours build, `ORDPAR_TEST_OUT`) every class fails: the boxes off and the
phrases alphabetical with nothing stored, four presets, nothing moved, a second box.
`ORDPAR_TEST_SHOTS=<folder>` saves the presets' box (and with Plain pressed), its "?" box, *hus*'s
head and set phrases, *hus* after the move, the small article before and after the press inside it,
per view. Skipped without Edge, bun or a build. The source side: `test_ordpar_defaults226.py`.
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
import harness  # noqa: E402

with open(os.path.join(os.path.dirname(HERE), "site", "strings", "en.json"), encoding="utf-8") as _f:
    STRINGS = json.load(_f)

VIEWS = {"computer-day": {"w": 1280, "h": 900, "mobile": False, "dark": False},
         "phone-day": {"w": 390, "h": 844, "mobile": True, "dark": False},
         "phone-night": {"w": 390, "h": 844, "mobile": True, "dark": True}}
PRESETS = [["default", "Default"], ["plain", "Plain"], ["english", "English emphasized"],
           ["concise", "Concise"], ["learners", "For learners"]]
RANK = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C": 5}

SITE = None
R = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_defaults226: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_TEST_SHOTS")
    for name, v in VIEWS.items():
        a = dict(v)
        if shots:
            a["shots"] = {"dir": shots.replace("\\", "/"), "prefix": "defaults226-" + name}
        R[name] = SITE.check("defaults226.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


def by_level(levels):
    ranks = [RANK.get(l, 6) for l in levels]
    return ranks == sorted(ranks)


@unittest.skipIf(SKIP, SKIP or "")
class Fresh(unittest.TestCase):

    def test_a_the_levels_from_the_first_paint(self):
        for name, r in R.items():
            f = r["fresh"]
            with self.subTest(view=name):
                self.assertEqual(f["paint"], {"levels": True, "order": True})
                self.assertEqual(f["cls"], {"levels": True, "order": True})
                self.assertTrue(f["article"]["box"], f["article"])
                self.assertEqual(f["stored"]["ordpar-moved-226"], "1")
                for k in ("nestminis", "levels", "phraseorder", "audio"):
                    self.assertIsNone(f["stored"][k], k)

    def test_b_set_phrases_by_level(self):
        for name, r in R.items():
            secs = r["fresh"]["article"]["secs"]
            with self.subTest(view=name):
                self.assertTrue(secs and sum(len(s) for s in secs) >= 3, secs)
                for s in secs:
                    self.assertTrue(by_level(s), s)
                # hus's phrases are not alphabetical by level, so the order is the setting's doing
                self.assertTrue(any(len(set(s)) > 1 for s in secs), secs)

    def test_c_the_settings_page_defaults_first(self):
        for name, r in R.items():
            s = r["fresh"]["settings"]
            with self.subTest(view=name):
                self.assertEqual(s["nestminis"], {"values": ["inplace", "second", "stacked", "off"], "checked": ["inplace"]})
                self.assertEqual(s["levels"], {"values": ["on", "off"], "checked": ["on"]})
                self.assertEqual(s["phraseorder"], {"values": ["level", "alpha"], "checked": ["level"]})

    def test_d_five_presets_plain_second(self):
        for name, r in R.items():
            s = r["fresh"]["settings"]
            with self.subTest(view=name):
                self.assertEqual(s["presets"], PRESETS)
                self.assertEqual(s["pressed"], ["default"])
                hint = r["fresh"]["hint"]
                self.assertEqual([h[0] for h in hint], [p[1] + ":" for p in PRESETS])
                for (pid, _n), (_l, text) in zip(PRESETS, hint):
                    self.assertIn(STRINGS["settings.presets.%s.note" % pid], text, pid)


@unittest.skipIf(SKIP, SKIP or "")
class Plain(unittest.TestCase):

    def test_a_plain_then_default(self):
        for name, r in R.items():
            p = r["plain"]
            with self.subTest(view=name):
                self.assertTrue(p["pressedOk"])
                a = p["after"]
                self.assertEqual((a["levels"], a["phraseorder"], a["audio"], a["nestminis"]), ("off", "alpha", "off", "inplace"))
                self.assertEqual(p["settings"]["pressed"], ["plain"])
                d = p["thenDefault"]
                # 227 (2026-12-18): the sound Plain turned off comes back on with the next preset
                self.assertEqual((d["levels"], d["phraseorder"], d["audio"], d["nestminis"]), ("on", "level", "on", "inplace"))
                self.assertEqual(p["settingsDefault"]["pressed"], ["default"])


@unittest.skipIf(SKIP, SKIP or "")
class TheMove(unittest.TestCase):

    def test_a_moved_once(self):
        for name, r in R.items():
            m = r["moved"]
            with self.subTest(view=name):
                self.assertEqual(m["stored"], {"nestminis": "inplace", "levels": "on", "phraseorder": "level",
                                               "audio": None, "exeye": "on", "ordpar-moved-226": "1"})
                self.assertEqual(m["cls"], {"levels": True, "order": True})
                self.assertTrue(m["article"]["box"], m["article"])

    def test_b_an_old_value_chosen_again_kept(self):
        for name, r in R.items():
            k = r["kept"]
            with self.subTest(view=name):
                self.assertEqual(k["stored"]["levels"], "off")
                self.assertEqual(k["cls"]["levels"], False)
                self.assertFalse(k["article"]["box"])


@unittest.skipIf(SKIP, SKIP or "")
class NestedInPlace(unittest.TestCase):

    def test_a_the_same_box(self):
        for name, r in R.items():
            n = r["nested"]
            with self.subTest(view=name):
                self.assertTrue(n["opened"] and n["pressed"], n)
                self.assertEqual(len(n["first"]), 1, n)
                self.assertEqual(len(n["after"]), 1, n)                   # no second box
                self.assertFalse(n["after"][0]["nest"], n)
                self.assertIn("slagskip", n["after"][0]["head"] or "", n)
                self.assertTrue(n["after"][0]["back"], n)


if __name__ == "__main__":
    unittest.main(verbosity=2)
