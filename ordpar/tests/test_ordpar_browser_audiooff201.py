"""Site decisions 201: the setting "Spoken words" (`audio`, Settings → Article → Audio) in the
browser (headless Edge, `browser/audiooff201.js`), on a computer (the mouse) and a phone (touch), by
day and at night:

* **Off** (`audio` = off stored): on *hus* (24627; its headword, definition lines, examples and,
  the Inflection toggle opened, its table forms carry icons when on) and *være* (69211; a set
  phrase's term) the build's marks are still in the page and no `button.ordpar-play` is drawn
  anywhere, the tables drawn all the same; a small article (*hjem*, 23742, opened from a link on
  *hus*) has its marks and no icon; a looked-up article from the search (`/bm-en/#q=hus`, the
  list's row for *hus* opened) and the word page `/bm-en/bru/` have none; on a computer the pointer resting where the headword's and an
  example's icon would be (the Loading setting at its default, which loads a rested-on clip)
  asks for nothing; through all of it no request to the Worker or to `/audio/`, and no
  `preconnect` to the Worker.
* **On**, the control, with nothing stored and with `audio` = on: *hus*'s icons on the headword,
  the definition lines, the examples and the table; the small article's; *være*'s set phrase's;
  the search's article's.
* **The Settings page**: the Audio group (last of Article's groups) holds "Spoken words" first, then
  the speed, both shown; the choices "On" (checked, the default) and "Off"; its "?" and the hint's
  words; Off chosen by its radio is stored, and the presets Concise, For learners and Default each
  leave it off (they set `defs` as before); *hus* then shows no icon.

Articles chosen for many icons and a long-standing shape: *hus* and *være* (audio159's own), *hjem*
and *bru, bro*. Fails on the build deployed before 201 (`ORDPAR_TEST_OUT=` the deploy clone): the
icons are drawn whatever is stored, and the Settings page has no such setting. Skipped without Edge,
bun or a build. With `ORDPAR_AUDIOOFF_SHOTS=<folder>` the computer by day and the phone at night
photograph *hus* with the setting off, and the computer by day the Settings page's Audio group.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

SITE = None
RESULTS = {}
SKIP = harness.skip_reason()
HINT = "\"Off\" hides the speaker icons everywhere on the site, and no recording is fetched."


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_audiooff201: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots_dir = os.environ.get("ORDPAR_AUDIOOFF_SHOTS")
    for mobile in (False, True):
        for night in (False, True):
            name = ("phone" if mobile else "computer") + ("-night" if night else "-day")
            args = {"mobile": mobile, "night": night}
            if shots_dir and name in ("computer-day", "phone-night"):
                args["shots"] = {"dir": shots_dir.replace("\\", "/"), "prefix": name}
            RESULTS[name] = SITE.check("audiooff201.js", args, timeout=300)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class Off(unittest.TestCase):

    def test_a_no_icon_on_the_article_page(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                o = r["cases"]["off"]
                self.assertEqual(o["stored"], "off")
                self.assertEqual(r["night"], n.endswith("night"))
                for page in ("hus", "vaere"):
                    h = o[page]
                    self.assertTrue(h, (page, o))
                    self.assertGreater(h["marks"], 10, (page, h))       # the build's marks stay
                    self.assertEqual(h["all"], 0, (page, h))            # no icon anywhere
                    self.assertEqual(h["preconnect"], 0, (page, h))
                self.assertGreater(o["hus"]["cellsMark"], 0, o["hus"])
                self.assertGreater(o["hus"]["tableCells"], 4, o["hus"])  # the table drawn, no icons
                self.assertGreater(o["vaere"]["exprMarks"], 0, o["vaere"])

    def test_b_no_icon_in_a_small_article(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                m = r["cases"]["off"]["mini"]
                self.assertTrue(m["opened"], m)
                self.assertGreater(m["marks"], 0, m)
                self.assertEqual(m["icons"], 0, m)

    def test_c_no_icon_in_a_looked_up_article(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                for k in ("search", "word"):
                    s = r["cases"]["off"][k]
                    self.assertTrue(s["drawn"], (k, s))
                    if k == "search":
                        self.assertTrue(s["opened"], s)               # the list's row for hus
                    self.assertGreater(s["marks"], 0, (k, s))
                    self.assertEqual(s["icons"], 0, (k, s))

    def test_d_nothing_asked_of_the_audio_server(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                o = r["cases"]["off"]
                if n.startswith("computer"):
                    self.assertTrue(o["restHead"] and o["restEx"], o)
                    self.assertEqual(o["restRequests"], 0, o["requests"])
                self.assertEqual(o["requests"], [])


@unittest.skipIf(SKIP, SKIP or "")
class On(unittest.TestCase):

    def test_e_icons_as_before(self):
        for n, r in RESULTS.items():
            for k in ("none", "on"):
                with self.subTest(n, stored=k):
                    c = r["cases"]["on"][k]
                    self.assertEqual(c["stored"], None if k == "none" else "on")
                    h = c["hus"]
                    self.assertEqual(h["head"], 1, h)
                    self.assertGreater(h["def"], 10, h)
                    self.assertGreater(h["ex"], 10, h)
                    self.assertGreater(h["cell"], 2, h)
                    self.assertEqual(h["preconnect"], 1, h)      # the Loading setting's default
                    self.assertTrue(c["mini"]["opened"], c["mini"])
                    self.assertGreater(c["mini"]["icons"], 0, c["mini"])
                    self.assertGreater(c["vaere"]["expr"], 0, c["vaere"])
                    self.assertGreater(c["search"]["icons"], 0, c["search"])


@unittest.skipIf(SKIP, SKIP or "")
class Settings(unittest.TestCase):

    def test_f_first_in_the_audio_group(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                g = r["cases"]["settings"]["group"]
                self.assertTrue(g, r["cases"]["settings"])
                self.assertEqual(g["heading"], "Audio")
                self.assertEqual(g["order"], ["audio", "audiospeed"])
                self.assertEqual(g["shown"], [True, True])
                self.assertEqual(g["groups"][-1], "article-audio-title", g["groups"])

    def test_g_its_words(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                g = r["cases"]["settings"]["group"]
                self.assertEqual(g["title"], "Spoken words")
                self.assertEqual([(c["value"], c["label"].strip(), c["checked"]) for c in g["choices"]],
                                 [("on", "On", True), ("off", "Off", False)])
                self.assertTrue(g["hasHint"])
                self.assertEqual(g["hint"], HINT)

    def test_h_a_preset_leaves_it_off(self):
        for n, r in RESULTS.items():
            with self.subTest(n):
                s = r["cases"]["settings"]
                self.assertEqual(s["afterOff"]["stored"], "off", s)
                self.assertEqual(s["afterOff"]["checked"], "off", s)
                for pid, defs in (("concise", "en"), ("learners", "both"), ("default", "both")):
                    v = s["presets"][pid]
                    self.assertEqual(v["pressed"], [pid], (pid, v))   # the preset took
                    self.assertEqual((v["stored"], v["checked"]), ("off", "off"), (pid, v))
                    self.assertIn(v["defs"], (defs, None) if defs == "both" else (defs,), (pid, v))
                self.assertEqual(s["husAfter"], 0, s)


@unittest.skipIf(SKIP, SKIP or "")
class Shots(unittest.TestCase):

    def test_i_the_photographs(self):
        if not os.environ.get("ORDPAR_AUDIOOFF_SHOTS"):
            self.skipTest("ORDPAR_AUDIOOFF_SHOTS not set")
        got = [f for r in RESULTS.values() for f in r.get("shots", [])]
        for want in ("computer-day-off-hus", "phone-night-off-hus", "computer-day-settings-audio"):
            self.assertTrue(any(re.search(re.escape(want) + r"\.png$", f) for f in got), (want, got))


if __name__ == "__main__":
    unittest.main()
