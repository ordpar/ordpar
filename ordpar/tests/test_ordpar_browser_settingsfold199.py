"""Site decisions 199: Article's six groups on the Settings page folded under their headings, all
closed when the page opens (headless Edge, `browser/settingsfold199.js`).

On a computer and a phone, each in light and dark:

* `/settings/` opens with its five boxes (the presets and the four sections, `style`, `article`,
  `search`, `data`) open and unfolded, and Article's six groups (`nbonly`, `language`, `inflection`,
  `xref`, `mini`, `audio`, in that order) each in a closed
  `<div class="ordpar-settings-sub"><details class="ordpar-settings-fold ordpar-settings-subfold"
  data-fold="article-<sub>">` whose `<summary>` is the group's `<h3 id="article-<sub>-title">`, each
  id once on the page; no other `<details>`; every Article field inside a fold; nothing of the page's
  own hiding a closed fold's body; nothing stored by opening the page;
* a press on a group's summary (a tap on the phone) opens it, a second closes it;
* `/settings/#article-mini-title` and `/settings/#ordpar-audiospeed-legend` loaded afresh open their
  group and no other, the target shown and in the viewport; `/settings/#article` and `/settings/#data`
  open nothing and bring their section to the top of the viewport;
* the address changed in place to `#article-xref-title` (a `hashchange`) opens Cross-references alone;
* on `/settings/#article-mini-title` with that group closed again, a click on a link to the address
  already in the bar (added by the test) opens it again;
* with Inflection opened by the reader, Concise sets its values in the groups that stay closed (the
  radios follow, the button shows pressed) and leaves the folds exactly as they were; a redraw of
  the whole page afterwards (the interface language set again) keeps Inflection open, the others
  closed.

Find on the page (Ctrl+F) opening a closed group cannot be driven headless and is not tested here;
the folds are plain `<details>` and the check above finds nothing of ours hiding their bodies.

`ORDPAR_TEST_OUT` names another built folder (a build before 199 fails: no folds);
`ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site. `ORDPAR_SETTINGSFOLD199_SHOTS=<folder>`
also photographs the viewport on load, after `#article` (the groups closed) and after
`#article-mini-title`. Skipped without Edge, bun or
a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

SUBS = ["nbonly", "language", "inflection", "xref", "mini", "audio"]
FOLDS = ["article-" + s for s in SUBS]
SECTIONS = ["presets", "style", "article", "search", "data"]
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone-light", dict(dark=False, phone=True)), ("phone-dark", dict(dark=True, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_settingsfold199: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_SETTINGSFOLD199_SHOTS")
    for name, a in RUNS:
        if shots:
            os.makedirs(shots, exist_ok=True)
            a = dict(a, shots={"dir": shots.replace("\\", "/"), "prefix": name})
        RESULT[name] = SITE.check("settingsfold199.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


def in_view(tc, state, what):
    tc.assertIsNotNone(state["top"], what)
    tc.assertTrue(state["shown"], what)
    tc.assertGreaterEqual(state["top"], -2, what)
    tc.assertLess(state["top"], state["vh"] - 20, what)


@unittest.skipIf(SKIP, SKIP or "")
class SettingsFolds(unittest.TestCase):

    def test_a_the_page_on_load(self):
        for name, r in RESULT.items():
            with self.subTest(run=name):
                self.assertEqual(r["dark"], name.endswith("dark") or name == "dark")
                load = r["cases"]["load"]
                self.assertEqual([s["id"] for s in load["secs"]], SECTIONS)
                for s in load["secs"]:
                    self.assertFalse(s["inFold"], s["id"])
                    self.assertTrue(s["h2"], s["id"])
                    self.assertTrue(s["shown"], s["id"])
                self.assertEqual(load["subFolds"], 6)
                self.assertEqual(len(load["folds"]), 6)      # no other <details> on the page
                for f, sub in zip(load["folds"], SUBS):
                    self.assertEqual(f["cls"], "ordpar-settings-fold ordpar-settings-subfold")
                    self.assertEqual(f["fold"], "article-" + sub)
                    self.assertFalse(f["open"], sub)
                    self.assertEqual(f["head"], "article-%s-title" % sub)
                    self.assertEqual(f["headTag"], "H3")
                    self.assertTrue(f["inSub"], sub)
                    self.assertEqual(f["section"], "article")
                self.assertEqual(load["ids"], {s: 1 for s in SUBS})
                self.assertTrue(load["summaryHtml"].startswith('<h3 id="article-nbonly-title"'))
                self.assertEqual(load["open"], [])
                self.assertGreater(load["fieldsInFolds"], 20)
                self.assertEqual(load["articleFieldsOutside"], 0)
                self.assertEqual(load["hiders"], [])
                self.assertEqual(load["stored"], ["theme"])  # nothing stored by the folds

    def test_b_a_summary_opens_and_closes(self):
        for name, r in RESULT.items():
            with self.subTest(run=name):
                t = r["cases"]["toggle"]
                self.assertTrue(t["pressed"])
                self.assertEqual(t["once"]["open"], ["article-language"])
                self.assertTrue(t["pressedAgain"])
                self.assertEqual(t["twice"]["open"], [])

    def test_c_an_address_inside_a_group_opens_it(self):
        for name, r in RESULT.items():
            for hid, fold in (("article-mini-title", "article-mini"),
                              ("ordpar-audiospeed-legend", "article-audio")):
                with self.subTest(run=name, address=hid):
                    st = r["cases"]["address"][hid]
                    self.assertEqual(st["url"], "/settings/#" + hid)
                    self.assertEqual(st["open"], [fold])
                    in_view(self, st, hid)
                    self.assertGreater(st["scrollY"], 0)

    def test_d_the_section_addresses_land_as_before(self):
        for name, r in RESULT.items():
            for hid in ("article", "data"):
                with self.subTest(run=name, address=hid):
                    st = r["cases"]["address"][hid]
                    self.assertEqual(st["open"], [])
                    self.assertGreater(st["scrollY"], 0)
                    self.assertGreaterEqual(st["top"], -2)
                    self.assertLess(st["top"], 40)          # the section at the top (its scroll margin)

    def test_e_a_hashchange_and_the_same_address_again(self):
        for name, r in RESULT.items():
            with self.subTest(run=name):
                h = r["cases"]["hash"]
                self.assertEqual(h["open"], ["article-xref"])
                in_view(self, h, "hashchange")
                s = r["cases"]["same"]
                self.assertEqual(s["before"]["open"], ["article-mini"])
                self.assertEqual(s["closedAgain"]["open"], [])
                self.assertTrue(s["pressed"])
                self.assertEqual(s["after"]["open"], ["article-mini"])
                in_view(self, s["after"], "same address")

    def test_f_a_preset_and_a_redraw_leave_the_folds(self):
        for name, r in RESULT.items():
            with self.subTest(run=name):
                pr = r["cases"]["preset"]
                self.assertTrue(pr["opened"])
                self.assertEqual(pr["before"]["open"], ["article-inflection"])
                self.assertTrue(pr["pressed"])
                self.assertEqual(pr["after"]["open"], ["article-inflection"])
                v = pr["values"]
                self.assertTrue(v["same"])
                self.assertTrue(v["radiosInStep"])
                self.assertGreater(v["inClosed"], 3)        # the preset reached closed groups
                self.assertEqual(v["matching"], "concise")
                self.assertEqual(v["pressed"], ["concise"])
                self.assertEqual(v["stored"], {"defs": "en", "exlimit": "2", "minicontent": "slim"})
                rd = r["cases"]["redraw"]
                self.assertTrue(rd["newElement"])            # the page was drawn anew
                self.assertEqual(rd["open"], ["article-inflection"])
                self.assertEqual(len(rd["folds"]), 6)


if __name__ == "__main__":
    unittest.main()
