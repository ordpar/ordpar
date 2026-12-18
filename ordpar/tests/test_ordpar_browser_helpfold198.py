"""Site decisions 198: the Help page's sections folded under their headings, all closed when the page
opens, and an address naming a section opening its fold (headless Edge, `browser/helpfold198.js`).

On a computer and a phone, each in light and dark:

* `/help/` opens with its four folds (`reading-an-article`, `settings`, `pronunciation`,
  `cefr-levels`, in that order) all closed, and its four headings the page's only `h2`s;
* `/help/#<id>` loaded afresh opens that fold and no other, its body shown, its heading scrolled
  into the viewport;
* the address changed in place to `#pronunciation` (a `hashchange`) opens that fold alone;
* on `/help/#settings` with that fold closed again, a click on a link to the address already in
  the bar (`#settings`, added by the test: the page has no such link of its own) opens it again;
* a press on a fold's summary (a tap on the phone) opens it, a second closes it;
* from `/settings/`, the level setting's "?" box's link (`/help/#cefr-levels`) followed lands on
  the Help page with that fold open and in view, the others closed.

Find on the page (Ctrl+F) opening a closed fold cannot be driven headless and is not tested here; the
built markup keeps nothing that would stop it (`test_ordpar_helpfold198.py` `Style.test_b`).

`ORDPAR_TEST_OUT` names another built folder (today's build before 198 fails: no folds);
`ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site. `ORDPAR_HELPFOLD198_SHOTS=<folder>`
also photographs the page closed and after `#cefr-levels`. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

IDS = ["reading-an-article", "settings", "pronunciation", "cefr-levels"]
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone-light", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_helpfold198: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_HELPFOLD198_SHOTS")
    for name, a in RUNS:
        if shots:
            os.makedirs(shots, exist_ok=True)
            a = dict(a, shots={"dir": shots.replace("\\", "/"), "prefix": name})
        RESULT[name] = SITE.check("helpfold198.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


def opened(state):
    return [f["id"] for f in state["folds"] if f["open"]]


@unittest.skipIf(SKIP, SKIP or "")
class HelpFolds(unittest.TestCase):

    def in_view(self, run, state, what):
        self.assertIsNotNone(state["top"], "%s %s: no heading" % (run, what))
        self.assertGreaterEqual(state["top"], -1, "%s %s: the heading above the viewport: %s" % (run, what, state))
        self.assertLess(state["bottom"], state["vh"], "%s %s: the heading below the viewport: %s" % (run, what, state))

    def test_a_the_theme_took(self):
        for name, a in RUNS:
            self.assertEqual(RESULT[name]["dark"], a["dark"], name)

    def test_b_all_closed_on_load(self):
        for run, _a in RUNS:
            st = RESULT[run]["cases"]["closed"]
            self.assertEqual([f["id"] for f in st["folds"]], IDS, "%s on %s" % (run, RESULT[run]["base"]))
            self.assertEqual(opened(st), [], run)
            self.assertEqual(st["h2s"], len(IDS), run)

    def test_c_each_address_opens_its_fold(self):
        for run, _a in RUNS:
            for hid in IDS:
                st = RESULT[run]["cases"]["address"][hid]
                self.assertEqual(st["url"], "/help/#" + hid, run)
                self.assertEqual(opened(st), [hid], "%s #%s: %s" % (run, hid, st))
                self.assertTrue(st["bodyShown"], "%s #%s" % (run, hid))
                self.in_view(run, st, "#" + hid)

    def test_d_a_hashchange_opens_its_fold(self):
        for run, _a in RUNS:
            st = RESULT[run]["cases"]["hash"]
            self.assertEqual(opened(st), ["pronunciation"], "%s: %s" % (run, st))
            self.in_view(run, st, "hashchange")

    def test_e_a_link_to_the_address_in_the_bar_opens_it_again(self):
        for run, _a in RUNS:
            c = RESULT[run]["cases"]["same"]
            self.assertEqual(opened(c["before"]), ["settings"], run)
            self.assertEqual(opened(c["closedAgain"]), [], run)
            self.assertEqual(opened(c["after"]), ["settings"], "%s: %s" % (run, c["after"]))
            self.in_view(run, c["after"], "same address")

    def test_f_a_summary_toggles_its_fold(self):
        for run, _a in RUNS:
            c = RESULT[run]["cases"]["toggle"]
            self.assertTrue(c["pressed"], run)
            self.assertEqual(opened(c["once"]), ["settings"], run)
            self.assertTrue(c["once"]["bodyShown"], run)
            self.assertEqual(opened(c["twice"]), [], run)
            self.assertFalse(c["twice"]["bodyShown"], run)

    def test_g_the_level_settings_help_link_lands_open(self):
        for run, _a in RUNS:
            c = RESULT[run]["cases"]["settings"]
            self.assertTrue(c["hint"], run)
            self.assertEqual(c["href"], "/help/#cefr-levels", run)
            self.assertTrue(c["followed"], run)
            self.assertEqual(c["after"]["url"], "/help/#cefr-levels", run)
            self.assertEqual(opened(c["after"]), ["cefr-levels"], "%s: %s" % (run, c["after"]))
            self.in_view(run, c["after"], "from Settings")


if __name__ == "__main__":
    unittest.main()
