"""Site decisions 222 and 221 (2026-12-17) in a browser (headless Edge, `browser/buttonfont222.js`):
the buttons in one font, and the colour schemes' new names on the settings page.

At 1,280 px and at 390 px (a phone: touch, a phone's user agent), the saved theme light and dark,
and at 375, 360 and 320 px (light; 360 and 320 since the tagline went on a phone, 2026-12-18),
on *hus*'s article page (`/bm-en/24627/`, the report form opened) and on `/settings/`:

* **The header's three** (Random word, a `<button>`; Favourites and Settings, links): the same
  computed font-family, weight (400) and size (0.95rem, 15.2px), the family Arial's stack
  (`shell.css`, one rule naming it), and on Windows the face drawn Arial. Until 222 the links
  were in the page's font (Segoe UI) and Random word in the browser's button font (Arial).
* **Every button-styled control in that family** (the one-style rule): the foot's Copy link,
  Share and Suggest a correction, the report form's Send and Cancel, the settings page's presets
  and actions; and every visible control the page has with a class `ordpar-button`,
  `ordpar-result-btn` or `ordpar-settings-button`. Until 222 the pill buttons were in the page's
  font. The article's Inflection button stays in the page's font (not that family).
* **Nothing moves when the chrome comes**: no layout shift recorded from the page's start that
  moves a part of the header up or down (on `/settings/` the page's scrollbar arriving early moves
  the centred header sideways by half its width, which is not the chrome's doing), and the room the stylesheet holds for Random word before the script runs
  (the header's `::after` stand-in) the size of Random word itself, to the pixel. At 390, 375, 360
  and 320 px Favourites and Settings stay on the name's row. (From the colours build until the
  tagline went they had 0.6rem sides on a phone: with 0.7rem, in Arial, they wrapped at 375 px and
  the page moved down 52 px when they came; at 360 px and narrower they wrapped whatever.)
* **The tagline off on a phone** (site decisions 222, 2026-12-18): "Norwegian–English dictionary"
  under the name is in the page everywhere, shown on a computer and hidden on a phone (the sheet's
  phone breakpoint), so Favourites and Settings have room beside the name at their 0.7rem sides
  (their computed padding); with the tagline gone the name's box holds the links' height from the
  first paint (above: nothing moves when they come).
* **The settings page's colour list** (221): the three schemes in order, labelled "Ordpar's red",
  "norsk-ordbok.no's orange", "ordbokene.no's maroon"; the two borrowed colours described by their
  notes, Ordpar's red by none.
* **norsk-ordbok.no's orange chosen** (stored `colour=burnt-orange`): the page's accent `#a92200`
  and its night tint `#e3c0b7`.

`ORDPAR_TEST_SHOTS=<folder>` saves the header close up, the foot row, the report form's buttons,
the Inflection button, and the settings page's colour list, presets and actions, per view (and
the article in norsk-ordbok.no's orange, day and night). Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

SITE = None
R = {}
SKIP = harness.skip_reason()
VIEWS = {"computer-day": {"w": 1280, "h": 800, "mobile": False, "dark": False},
         "computer-night": {"w": 1280, "h": 800, "mobile": False, "dark": True},
         "phone-day": {"w": 390, "h": 844, "mobile": True, "dark": False},
         "phone-night": {"w": 390, "h": 844, "mobile": True, "dark": True},
         # a 375 px phone: Favourites and Settings, 4 px wider in Arial, still beside the name
         "phone-375-day": {"w": 375, "h": 667, "mobile": True, "dark": False},
         # site decisions 222, the tagline off on a phone: 360 and 320 px, where they wrapped before
         "phone-360-day": {"w": 360, "h": 740, "mobile": True, "dark": False},
         "phone-320-day": {"w": 320, "h": 640, "mobile": True, "dark": False},
         "orange-day": {"w": 1280, "h": 800, "mobile": False, "dark": False, "colour": "burnt-orange"},
         "orange-night": {"w": 1280, "h": 800, "mobile": False, "dark": True, "colour": "burnt-orange"}}
FAMILY = "Arial, Helvetica, sans-serif"
BUTTON_CLASSES = ("ordpar-button", "ordpar-result-btn", "ordpar-settings-button")
NOTE_NO = "The colour norsk-ordbok.no uses. Ordpar is independent of norsk-ordbok.no."
NOTE_OB = "The colour ordbokene.no uses. Ordpar is independent of ordbokene.no."


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_buttonfont222: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_TEST_SHOTS")
    for name, v in VIEWS.items():
        a = dict(v)
        if shots:
            a["shots"] = {"dir": shots, "prefix": "buttonfont222-" + name}
        R[name] = SITE.check("buttonfont222.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


def font(d):
    return (d["family"], d["weight"], d["size"])


@unittest.skipIf(SKIP, SKIP or "")
class HeaderButtons(unittest.TestCase):

    def test_a_the_three_match(self):
        for name, r in R.items():
            for page in ("article", "settings"):
                h = r[page]["header"]
                got = {k: font(h[k]) for k in ("random", "favourites", "settings")}
                with self.subTest(view=name, page=page):
                    self.assertEqual(set(got.values()), {(FAMILY, "400", "15.2px")}, got)
                    if os.name == "nt":
                        for k in ("random", "favourites", "settings"):
                            self.assertTrue(h[k]["face"].startswith("Arial"), (k, h[k]["face"]))

    def test_b_no_shift_and_the_stand_in_fits(self):
        for name, r in R.items():
            for page in ("article", "settings"):
                h, shifts = r[page]["header"], r[page]["shifts"]
                with self.subTest(view=name, page=page):
                    # a header part moved down or up (on /settings/ the page's scrollbar arriving moves
                    # the centred header sideways by half its width, early: not the chrome's doing)
                    moved = [s for s in shifts if any(src["inHeader"] and src["from"] and src["to"]
                                                      and src["from"][1] != src["to"][1] for src in s["sources"])]
                    self.assertEqual(moved, [], moved)
                    self.assertEqual(h["standIn"]["content"], '""', h["standIn"])
                    self.assertLessEqual(abs(h["standIn"]["w"] - h["random"]["w"]), 1, (h["standIn"], h["random"]))
                    self.assertLessEqual(abs(h["standIn"]["h"] - h["random"]["h"]), 1, (h["standIn"], h["random"]))


@unittest.skipIf(SKIP, SKIP or "")
class OtherButtons(unittest.TestCase):

    def test_a_the_named_controls(self):
        for name, r in R.items():
            a, s = r["article"], r["settings"]
            with self.subTest(view=name, control="inflection"):
                self.assertIsNotNone(a["inflection"], "inflection")
                self.assertNotEqual(a["inflection"]["family"], FAMILY, a["inflection"])
            named = {"send": a["send"], "cancel": a["cancel"],
                     "report": a["reportBtn"], "preset": s["preset"], "action": s["action"]}
            named.update({"foot %s" % d["text"]: d for d in a["foot"]})
            for k, d in named.items():
                with self.subTest(view=name, control=k):
                    self.assertIsNotNone(d, k)
                    self.assertEqual(d["family"], FAMILY, d)
            self.assertGreaterEqual(len(a["foot"]), 2, a["foot"])

    def test_b_every_button_class(self):
        for name, r in R.items():
            for page in ("article", "settings"):
                hits = [d for d in r[page]["inventory"]
                        if set(d["cls"].split()) & set(BUTTON_CLASSES)]
                with self.subTest(view=name, page=page):
                    self.assertGreaterEqual(len(hits), 3, r[page]["inventory"])
                    off = [(d["cls"], d["text"], d["family"]) for d in hits if d["family"] != FAMILY]
                    self.assertEqual(off, [])

    def test_d_the_links_beside_the_name(self):
        for name, r in R.items():
            h = r["article"]["header"]
            with self.subTest(view=name):
                self.assertEqual(h["favourites"]["y"], h["settings"]["y"])
                self.assertLess(h["favourites"]["y"], 40, h["favourites"])     # the first row, not a row of its own

    def test_e_the_tagline_off_on_a_phone(self):
        for name, r in R.items():
            phone = VIEWS[name]["mobile"]
            for page in ("article", "settings"):
                h = r[page]["header"]
                with self.subTest(view=name, page=page):
                    self.assertIsNotNone(h["tagline"], "the tagline is in the page")
                    self.assertEqual(h["tagline"]["text"], "Norwegian\u2013English dictionary")
                    self.assertEqual(h["tagline"]["shown"], not phone, h["tagline"])
                    if phone:   # 0.7rem sides again (11.2 px), the name's row holding the links' height
                        for k in ("favourites", "settings"):
                            self.assertEqual(h[k]["padX"], "11.2px", (k, h[k]))
                        self.assertLessEqual(abs(h["brand"]["h"] - h["favourites"]["h"]), 0.5, (h["brand"], h["favourites"]))

    def test_f_random_word_on_the_switchs_row(self):
        # site decisions 222 (2026-12-18): below 360 px the switch reads "English search", and
        # Random word stays on its row (at 320 px it dropped to a row of its own before)
        for name, r in R.items():
            w, phone = VIEWS[name]["w"], VIEWS[name]["mobile"]
            for page in ("article", "settings"):
                h = r[page]["header"]
                with self.subTest(view=name, page=page):
                    self.assertIsNotNone(h["direction"], "the switch is in the header")
                    want = "English search" if w < 360 else "Search English words"
                    self.assertEqual(h["switchLabel"], [want], h["switchLabel"])
                    if phone:   # one row: the switch's middle inside Random word's height
                        d, rw = h["direction"], h["random"]
                        mid = d["y"] + d["h"] / 2
                        self.assertTrue(rw["y"] <= mid <= rw["y"] + rw["h"], (d, rw))

    def test_c_the_phone_row_keeps_one_line(self):
        # Arial is wider than the page's font: the foot's row on a phone still one line
        for name in ("phone-day", "phone-night", "phone-375-day"):
            with self.subTest(view=name):
                self.assertEqual(R[name]["article"]["footRow"]["lines"], 1, R[name]["article"]["footRow"])


@unittest.skipIf(SKIP, SKIP or "")
class ColourList(unittest.TestCase):

    def test_a_names_and_notes(self):
        for name, r in R.items():
            shown = r["settings"]["colours"]["shown"]
            with self.subTest(view=name):
                self.assertEqual([(c["id"], c["label"], c["note"]) for c in shown],
                                 [("wine", "Ordpar's red", None),
                                  ("burnt-orange", "norsk-ordbok.no's orange", NOTE_NO),
                                  ("ordbokene", "ordbokene.no's maroon", NOTE_OB)])

    def test_b_the_orange_painted(self):
        for name in ("orange-day", "orange-night"):
            a = R[name]["article"]
            with self.subTest(view=name):
                self.assertEqual((a["accent"], a["tint"]), ("#a92200", "#e3c0b7"))
                self.assertEqual(a["night"], name.endswith("night"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
