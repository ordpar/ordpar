"""Site decisions 204: the player chooses a recording by speed, in the browser (headless Edge,
`browser/audio204.js`), on a computer (the mouse) and a phone (touch).

A text has a clip recorded at 90% of the voice's usual pace, one at 80%, or both (the names files'
value: the 90% hex, `"<h90>,<h80>"`, or `",<h80>"`). Three texts, each under each speed:

* *hus* (24627), its headword: both clips;
* *formor* (16599), its headword: the 80% clip only (one of the texts that had no icon before 204);
* the example *landet som våre formødre og forfedre har bygget* on *formor* (16599): the 90% clip
  only;

for each: an icon; the clip `ordparAudio.which` says a press would play and its rate; and the press
itself (the browser is muted, `--mute-audio`): the clip asked for, its `playbackRate` and the pitch
kept. Normal (`recorded`): the 90% clip, else the 80%; Slower (`90`): the 80% clip, else the 90%;
every clip at 1 (site decisions 213; 1.125 and 0.889 before). On /settings/: the speed's radios read "Normal" (checked, the default)
and "Slower"; For learners pressed stores `90`; Default puts `recorded` back. A picture of the
Audio group is written beside the session's report when `ORDPAR_TEST_SHOT` names a file.

Each press asks the Worker for one clip: twelve a run. Fails on the build deployed before 204 (no
icon for *formor*, no `which`, "As recorded"). `ORDPAR_TEST_OUT` serves another built folder.
Skipped without Edge, bun or a build.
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
WORKER = "https://ordpar-audio.ordpar.workers.dev/ordpar-%s.mp3"
TEXTS = [{"id": 24627, "key": "hus", "kind": "both"},
         {"id": 16599, "key": "formor", "kind": "only80"},
         {"id": 16599, "key": "landet som våre formødre og forfedre har bygget", "kind": "only90"}]


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_audio204: skipped —", SKIP)
        return
    SITE = harness.Site()
    shot = os.environ.get("ORDPAR_TEST_SHOT")
    for mobile in (False, True):
        args = {"mobile": mobile, "texts": TEXTS}
        if shot and not mobile:
            args["shot"] = shot
        RESULTS["phone" if mobile else "computer"] = SITE.check("audio204.js", args, timeout=240)["cases"]


def tearDownModule():
    if SITE:
        SITE.close()


def expect(value, speed):
    """(hex, rate) the value should play at `speed`, by the ruled table."""
    h90, _, h80 = value.partition(",") if "," in value else (value, "", "")
    # site decisions 213: every clip at 1 (1.125 and 0.889 before for the clip tried second)
    order = [(h90, 1), (h80, 1)] if speed == "recorded" else [(h80, 1), (h90, 1)]
    return next((h, r) for h, r in order if h)


@unittest.skipIf(SKIP, SKIP or "")
class Speed(unittest.TestCase):

    def test_the_values(self):
        for n, c in RESULTS.items():
            for kind, pat in (("both", r"[0-9a-f]{16},[0-9a-f]{16}"), ("only80", r",[0-9a-f]{16}"),
                              ("only90", r"[0-9a-f]{16}")):
                with self.subTest(n=n, kind=kind):
                    v = c["texts"][kind]["recorded"]["value"]
                    self.assertTrue(v and re.fullmatch(pat, v), v)

    def test_an_icon_each(self):
        for n, c in RESULTS.items():
            for kind, t in c["texts"].items():
                for speed, r in t.items():
                    with self.subTest(n=n, kind=kind, speed=speed):
                        self.assertTrue(r["icon"], r)

    def test_which_and_the_press(self):
        for n, c in RESULTS.items():
            for kind, t in c["texts"].items():
                for speed, r in t.items():
                    with self.subTest(n=n, kind=kind, speed=speed):
                        h, rate = expect(r["value"], speed)
                        self.assertEqual(r["which"]["src"], WORKER % h)
                        self.assertAlmostEqual(r["which"]["rate"], rate, places=4)
                        self.assertEqual(r["press"]["src"], WORKER % h)
                        self.assertAlmostEqual(r["press"]["playbackRate"], rate, places=4)
                        self.assertTrue(r["press"]["preservesPitch"])

    def test_the_four_cases_seen(self):
        """Each row of the table is met: the 90% clip at 1 and the 80% at 1 (hus), the 80% at 1
        (formor under Normal; 1.125 before 213), the 90% at 1 (the example under Slower; 0.889)."""
        for n, c in RESULTS.items():
            with self.subTest(n):
                t = c["texts"]
                self.assertEqual(t["both"]["recorded"]["press"]["playbackRate"], 1)
                self.assertEqual(t["both"]["90"]["press"]["playbackRate"], 1)
                self.assertNotEqual(t["both"]["recorded"]["press"]["src"], t["both"]["90"]["press"]["src"])
                self.assertEqual(t["only80"]["recorded"]["press"]["playbackRate"], 1)
                self.assertEqual(t["only90"]["90"]["press"]["playbackRate"], 1)

    def test_the_settings_page(self):
        for n, c in RESULTS.items():
            with self.subTest(n):
                self.assertEqual([(r["value"], r["words"], r["checked"]) for r in c["radios"]],
                                 [("recorded", "Normal", True), ("90", "Slower", False)])
                self.assertEqual(c["learners"], {"stored": "90", "effective": "90", "checked": "90"})
                self.assertEqual(c["dflt"], "recorded")


if __name__ == "__main__":
    unittest.main()
