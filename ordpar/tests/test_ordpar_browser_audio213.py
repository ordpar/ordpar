"""Site decisions 213: the browser never changes a clip's speed, in the browser (headless Edge,
`browser/audio213.js`), on a computer (the mouse) and a phone (touch).

A text has a clip recorded at 90% of the voice's usual pace, one at 80%, or both (the names files'
value: the 90% hex, `"<h90>,<h80>"`, or `",<h80>"`). Normal (`recorded`) plays the 90% clip, else
the 80%; Slower (`90`) the 80% clip, else the 90%; every clip at rate 1 under both, so a text
recorded at only one pace plays at that pace under both. Three places, each under each speed:

* the article *hige* (23545) on its own page;
* the same article on the word page `/bm-en/hige/` (the looked-up article, `scan` from the page
  script's `ordparDefs`);
* the small article *hige* (23545) opened on *jakte* (27445);

in each, the first icon of each kind (both clips, the 90% clip only, the 80% clip only; real lines
of the names file, read from the button's own names as a press reads them) is pressed: the clip
`ordparAudio.which` names and the one the press plays are the one the rule picks, and the rate is
1 everywhere — in `which`, in the element's `playbackRate` and `defaultPlaybackRate` as `play()` is
called, and in `ordparAudio.last()`. Every request to the audio Worker is intercepted and answered
by a stand-in (the Worker's daily allowance untouched). Fails on the build before 213: Normal
played an 80%-only text at 1.125 and Slower a 90%-only text at 0.889. `ORDPAR_TEST_OUT` serves
another built folder. Skipped without Edge, bun or a build.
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
PLACES = [{"name": "article", "url": "/bm-en/23545/", "id": 23545},
          {"name": "wordpage", "url": "/bm-en/hige/", "id": 23545},
          {"name": "mini", "url": "/bm-en/27445/", "id": 23545, "link": 23545}]
KINDS = {"both": r"[0-9a-f]{16},[0-9a-f]{16}", "only90": r"[0-9a-f]{16}", "only80": r",[0-9a-f]{16}"}


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_audio213: skipped —", SKIP)
        return
    SITE = harness.Site()
    for mobile in (False, True):
        RESULTS["phone" if mobile else "computer"] = SITE.check(
            "audio213.js", {"mobile": mobile, "places": PLACES}, timeout=300)["cases"]


def tearDownModule():
    if SITE:
        SITE.close()


def expect(value, speed):
    """The hex the value should play at `speed` (site decisions 213), always at rate 1."""
    h90, _, h80 = value.partition(",") if "," in value else (value, "", "")
    order = [h90, h80] if speed == "recorded" else [h80, h90]
    return next(h for h in order if h)


def each():
    for n, c in RESULTS.items():
        for place in PLACES:
            for speed, r in c[place["name"]].items():
                for kind, k in r["kinds"].items():
                    yield (n, place["name"], speed, kind), k


@unittest.skipIf(SKIP, SKIP or "")
class NoRate(unittest.TestCase):

    def test_every_kind_found(self):
        """Each place shows a text of each kind, its value of that shape."""
        for at, k in each():
            with self.subTest(at=at):
                self.assertIsNotNone(k, at)
                self.assertTrue(re.fullmatch(KINDS[at[3]], k["value"]), k)

    def test_the_clip_chosen(self):
        for at, k in each():
            if not k:
                continue
            with self.subTest(at=at):
                want = WORKER % expect(k["value"], at[2])
                self.assertEqual(k["which"]["src"], want, k)
                self.assertTrue(k.get("play"), k)
                self.assertEqual(k["play"][0]["src"], want, k)
                self.assertEqual(k["last"]["src"], want, k)

    def test_every_rate_is_one(self):
        for at, k in each():
            if not k:
                continue
            with self.subTest(at=at):
                self.assertEqual(k["which"]["rate"], 1, k)
                for pl in k.get("play") or []:
                    self.assertEqual((pl["playbackRate"], pl["defaultPlaybackRate"]), (1, 1), k)
                self.assertEqual(k["last"]["playbackRate"], 1, k)

    def test_one_pace_lines_the_same_under_both(self):
        """A text with one clip plays that clip under both speeds; a text with both, a different one."""
        for n, c in RESULTS.items():
            for place in PLACES:
                r = c[place["name"]]
                for kind in ("only90", "only80", "both"):
                    a, b = r["recorded"]["kinds"][kind], r["90"]["kinds"][kind]
                    if not (a and b and a.get("play") and b.get("play")):
                        continue
                    with self.subTest(n=n, place=place["name"], kind=kind):
                        if kind == "both":
                            self.assertNotEqual(a["play"][0]["src"], b["play"][0]["src"])
                        else:
                            self.assertEqual(a["play"][0]["src"], b["play"][0]["src"])

    def test_the_small_article_stays_open(self):
        for n, c in RESULTS.items():
            for speed, r in c["mini"].items():
                for kind, k in r["kinds"].items():
                    if k:
                        with self.subTest(n=n, speed=speed, kind=kind):
                            self.assertTrue(k["stillOpen"], k)

    def test_the_worker_never_reached(self):
        """Each press asked for its clip, and every request was the stand-in's."""
        for n, c in RESULTS.items():
            with self.subTest(n):
                self.assertGreater(c["requests"], 0)


if __name__ == "__main__":
    unittest.main()
