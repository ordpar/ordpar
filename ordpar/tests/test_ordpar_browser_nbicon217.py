"""Site decisions 217 (2026-12-14): the header's Norwegian-only button off by default, and never on a
phone — in the browser (headless Edge). It amends 152's two copies of the button (`shell.js`
`nbIcon`): the phone's copy on the "Search English words" switch's row is gone, and the setting
`nbicon` defaults to off.

Through `browser/nbicon217.js`, on *hus* 24627, on a phone (390 x 844, mobile) and a computer:

* **Nothing stored**: no button in the header, on either.
* **`nbicon` stored "on"**: on a computer the button beside Favourites and Settings
  (`.ordpar-nbo-nav`), one; on a phone none.
* **Norwegian only on, the English equivalents hidden** (`ordpar-nbo-noeq`, the switch hidden),
  `nbicon` "on": the switch's row (`.ordpar-direction`) not shown, on a phone too, where it stayed
  for the button before; no room held for it before the chrome comes (`.ordpar-header-inner::before`).
* **"Reset settings"** for a reader with `nbicon` "on": the setting dropped, no button.

The static half (the sheet's rules, the setting's row and default, the hint):
`test_ordpar_nbonly152.py`. Fails on the site before 217 (`ORDPAR_TEST_BASE=https://ordpar.no`:
the button shown with nothing stored, and on a phone on the switch's row). Skipped without Edge,
bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

VIEWPORTS = ("computer", "phone")
SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_nbicon217: skipped —", SKIP)
        return
    SITE = harness.Site()
    for vp in VIEWPORTS:
        RESULT[vp] = SITE.check("nbicon217.js", dict(id=24627, mobile=vp == "phone"))["R"]


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class TheHeaderButton(unittest.TestCase):

    def test_a_none_by_default(self):
        for vp in VIEWPORTS:
            self.assertEqual(RESULT[vp]["none"]["icons"], [], vp)
            self.assertIn("ordpar-nbicon-off", RESULT[vp]["none"]["cls"].split(), vp)

    def test_b_turned_on_a_computer_only(self):
        on = RESULT["computer"]["on"]
        self.assertEqual(len(on["icons"]), 1, on)
        self.assertIn("ordpar-nbo-nav", on["icons"][0].split(), on)
        self.assertNotIn("ordpar-nbicon-off", on["cls"].split())
        self.assertEqual(RESULT["phone"]["on"]["icons"], [], RESULT["phone"]["on"])

    def test_c_the_switch_row_goes_with_the_equivalents(self):
        for vp in VIEWPORTS:
            n = RESULT[vp]["noeq"]
            self.assertIn("ordpar-nbo-noeq", n["cls"].split(), vp)
            self.assertEqual(n["row"], 0, (vp, n))
            self.assertEqual(n["room"], "none", (vp, n))
        self.assertEqual(RESULT["phone"]["noeq"]["icons"], [])
        self.assertEqual(len(RESULT["computer"]["noeq"]["icons"]), 1)

    def test_d_reset_settings(self):
        for vp in VIEWPORTS:
            R = RESULT[vp]
            self.assertTrue(R["resetPressed"], vp)
            self.assertIsNone(R["resetStored"], vp)
            self.assertEqual(R["reset"]["icons"], [], (vp, R["reset"]))


if __name__ == "__main__":
    unittest.main()
