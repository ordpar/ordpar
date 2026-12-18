# -*- coding: utf-8 -*-
"""Site decisions 194, 206: the front page's announcement box in a browser (headless Edge,
`browser/news206.js`), on a computer (1,280 px) and a phone (390 px: touch, a phone's user agent),
each light and dark.

* **Where it is**: in the main, before the results and before the line to "More ways to use
  Ordpar", under the header's search box; its key (`2026-11`), heading and two paragraphs, three
  links and two italics, the close button named "Close this announcement"; tinted (its ground is
  not the page's) with a border, in the text colour. Nothing above it moves for it: the header, the
  search box and Random word are where they are with the box taken out, and the more-ways line
  moves up by the box's height and margin.
* **The close**: a press on the × (a tap on the phone) removes the box and stores
  `ordpar-news-2026-11` = `closed`; after a reload the box is not in the page.
* **Another key**: with only another announcement's close stored, the box shows.
* **"Delete stored data"** on `/settings/` removes the stored key, and the box is back.
* **A search** drawn on the front page hides the box.
* **The keyboard**: from the search box, Tab reaches the ×, Enter removes the box and leaves focus
  on the search box.

`ORDPAR_TEST_SHOTS=<folder>` saves the page's top for each view. Fails on the build before 206
(`ORDPAR_TEST_OUT` the deploy clone): no box. The source side: `test_ordpar_news206.py`. Skipped
without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

SITE = None
R = {}
SKIP = harness.skip_reason()
VIEWS = {"computer-light": {"w": 1280, "h": 800, "mobile": False, "dark": False},
         "computer-dark": {"w": 1280, "h": 800, "mobile": False, "dark": True},
         "phone-light": {"w": 390, "h": 844, "mobile": True, "dark": False},
         "phone-dark": {"w": 390, "h": 844, "mobile": True, "dark": True}}
KEY = "2026-11"
HEADING = "November 2026"
PARAS = [
    "We translated 5,828 more articles into English in November. By the end of November, 27,701 of "
    "Bokmålsordboka's 94,203 articles were translated. Read more",
    "Every article now also has a suggested CEFR level, from A1 for a beginner to C for an advanced "
    "learner. To show it after the headword, turn on CEFR level after the headword in Settings, or "
    "choose the preset For learners.",
]
LINKS = ["/dictionary-changes/", "/help/#cefr-levels", "/settings/#article"]
ITALICS = ["CEFR level after the headword", "For learners"]


def setUpModule():
    if SKIP:
        print("test_ordpar_browser_news206: skipped —", SKIP)
        return
    global SITE
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_TEST_SHOTS")
    if shots:
        os.makedirs(shots, exist_ok=True)
    for name, view in VIEWS.items():
        args = dict(view)
        args["shot"] = os.path.join(shots, "news206-%s.png" % name).replace("\\", "/") if shots else None
        R[name] = SITE.check("news206.js", args, timeout=300)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class FrontNews(unittest.TestCase):

    def views(self):
        for name, r in R.items():
            yield name, r

    def test_a_where_it_is_and_what_it_says(self):
        for name, r in self.views():
            with self.subTest(view=name):
                L = r["layout"]
                self.assertEqual(L["night"], VIEWS[name]["dark"], L)
                self.assertTrue(L["box"], "%s: no announcement box on the front page" % name)
                self.assertTrue(L["shown"], L)
                self.assertEqual(L["tag"], "ASIDE")
                self.assertEqual(L["key"], KEY)
                self.assertTrue(L["inMain"] and L["beforeResults"] and L["beforeMore"], L)
                self.assertTrue(L["underSearch"], L)
                self.assertTrue(L["aboveMore"], L)
                self.assertEqual(L["heading"], HEADING)
                self.assertEqual(L["paragraphs"], PARAS)
                self.assertEqual(L["links"], LINKS)
                self.assertEqual(L["italics"], ITALICS)
                self.assertEqual(L["closeName"], "Close this announcement")
                self.assertNotEqual(L["bg"], L["pageBg"], L)
                self.assertTrue(L["border"].startswith("solid"), L)
                # inside the page's width
                self.assertGreaterEqual(L["boxRect"][0], 0, L)
                self.assertLessEqual(L["boxRect"][0] + L["boxRect"][2], L["viewport"], L)

    def test_b_nothing_above_it_moves(self):
        for name, r in self.views():
            with self.subTest(view=name):
                L, W = r["layout"], r["layout"]["without"]
                self.assertEqual(L["headerRect"], W["headerRect"])
                self.assertEqual(L["qRect"], W["qRect"])
                self.assertEqual(L["randomRect"], W["randomRect"])
                # the more-ways line moves down by the box and its margin, and no more
                shift = L["moreRect"][1] - W["moreRect"][1]
                self.assertLessEqual(abs(shift - (L["boxRect"][3] + L["marginBottom"])), 1, (shift, L))
                self.assertEqual(L["moreRect"][0], W["moreRect"][0])

    def test_c_the_close_and_a_reload(self):
        for name, r in self.views():
            with self.subTest(view=name):
                c = r["close"]
                self.assertTrue(c["pressed"], c)
                self.assertTrue(c["gone"], c)
                self.assertEqual(c["stored"], {"ordpar-news-" + KEY: "closed"})
                self.assertFalse(c["afterReload"]["inPage"], c)
                self.assertEqual(c["afterReload"]["stored"], {"ordpar-news-" + KEY: "closed"})

    def test_d_another_key_shows_again(self):
        for name, r in self.views():
            with self.subTest(view=name):
                self.assertTrue(r["other"]["shown"], r["other"])

    def test_e_delete_stored_data_brings_it_back(self):
        for name, r in self.views():
            with self.subTest(view=name):
                d = r["delete"]
                self.assertTrue(d["closed"] and d["drawn"] and d["wiped"], d)
                self.assertEqual(d["storedAfter"], {}, d)
                self.assertTrue(d["shown"], d)

    def test_f_a_search_hides_it(self):
        for name, r in self.views():
            with self.subTest(view=name):
                s = r["search"]
                self.assertTrue(s["answered"], s)
                self.assertFalse(s["shown"], s)

    def test_g_the_keyboard(self):
        for name, r in self.views():
            with self.subTest(view=name):
                k = r["keys"]
                self.assertTrue(k["onX"], k)
                self.assertTrue(k["visibleFocus"], k)
                self.assertTrue(k["gone"], k)
                self.assertEqual(k["focus"], "ordpar-q", k)
                self.assertEqual(k["stored"], {"ordpar-news-" + KEY: "closed"})


if __name__ == "__main__":
    unittest.main()
