# -*- coding: utf-8 -*-
"""Site decisions 191 (Robin, 2026-11-18): THE COMPACT MODE for a pop-up. Since site decisions 217 the
headword's Norwegian-only button follows the setting `nbicon`, off by default, so with nothing stored
(as here) no button is made, in the compact mode or under the old CSS line; with `nbicon` on it is
(`test_ordpar_browser_nbonly152.py`'s Definer case). The rest as 191 had it: The address flag
`popup=on` shows ordpar.no's pages without the header, the footer and the development note, and
with the headword's Norwegian-only button (`.ordpar-nbhw`, site decisions 152) — what Definer's CSS
line drew until then — for the whole visit (the tab or pop-up), so a pop-up needs no CSS of its own.

* **In the browser** (headless Edge, `browser/popup191.js`, a computer and a phone; `listview` saved
  as multi, so *hus* opens its article): `/bm-en/#popup=on&q=hus` shows no header and no footer and
  shows `.ordpar-nbhw`, with `ordpar-compact` on `<html>` when `<body>` is first made (before the first
  paint) and `popup=on` gone from the address; a cross-reference's article followed in the same tab
  keeps all three; `/settings/` opened in that tab shows its header and footer, and an article after it
  is compact again; the same word's page in a fresh tab without the flag shows the header and the
  footer and no `.ordpar-nbhw`; there the old CSS line still hides the header and shows the button;
  and that page opened as `/bm-en/hus/#popup=on` is compact, the flag gone from its address.
* **The head script** (`sitegen/head.py` `THEME_JS`, run under bun on the stand-in page of
  `test_ordpar_settingsaddr146.py`): `popup=on` sets the class and the visit's flag
  (`sessionStorage` `ordpar-popup`, never `localStorage`), comes off the address with the settings
  (`#q=hus` left), starts no settings visit and leaves an existing one alone; a page opened without
  it takes the tab's flag; `/settings/` never draws it; `popup=off` ends it; with the storage blocked
  the address still applies to its page; a bare `#popup` (`/more/`'s section, which Settings links
  to) is left alone, an anchor.
* **The address** (`shell.js` `popupAddress`): with every setting at its default exactly
  `https://ordpar.no/bm-en/#popup=on&q={{str}}`; with one saved setting the flag first, that setting
  next, `q={{str}}` last; `about.POPUP_ADDRESS` the same, so `/more/`'s step-4 line is marked.
* **The sheet**: `shell.css` hides the three under `html.ordpar-compact`, the article sheet (`page.SITE_CSS`) shows
  `.ordpar-nbhw` there.

`ORDPAR_TEST_BASE` points the browser half at another copy (the site before 191: fails — the header
shown, no class, `popup=on` left in the address). The browser half is skipped without Edge, bun or a
build; the JS half without bun or node.
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, HERE)
import harness  # noqa: E402
from test_ordpar_settingsaddr146 import _prelude, _read, _run, SITE as SITE_DIR  # noqa: E402
from ordpar.sitegen import about, head, page  # noqa: E402

CSS = (".ordpar-header, .ordpar-footer, .ordpar-devnote { display: none !important; } "
       ".ordpar-nbhw { display: inline-flex !important; }")
PLAIN = "https://ordpar.no/bm-en/#popup=on&q={{str}}"
VIEWPORTS = ("computer", "phone")
SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_popup191: skipped —", SKIP)
        return
    SITE = harness.Site()
    for vp in VIEWPORTS:
        RESULT[vp] = SITE.check("popup191.js", dict(mobile=vp == "phone", word="hus", css=CSS))["R"]


def tearDownModule():
    if SITE:
        SITE.close()


def compact(test, vp, name, r):
    test.assertEqual((r["header"], r["footer"], r["devnote"]), (0, 0, 0), (vp, name, r))
    # site decisions 217: the headword's button only with `nbicon` on, off by default (nothing stored here)
    test.assertEqual(r["nbhw"], 0, (vp, name, r))
    test.assertIn("ordpar-compact", r["cls"].split(), (vp, name, r))
    test.assertNotIn("popup", r["href"], (vp, name, r))


@unittest.skipIf(SKIP, SKIP or "")
class InTheBrowser(unittest.TestCase):

    def test_a_the_pop_up_address(self):
        for vp in VIEWPORTS:
            r = RESULT[vp]["first"]
            self.assertRegex(r["path"], r"^/bm-en/[^/]+/$", (vp, r))
            compact(self, vp, "first", r)
            self.assertEqual(r["hash"], "", (vp, r))
            self.assertIn("ordpar-compact", (r["firstBody"] or "").split(), (vp, r))   # before the first paint

    def test_b_a_link_followed(self):
        for vp in VIEWPORTS:
            R = RESULT[vp]
            self.assertTrue(R.get("next"), (vp, "no cross-reference to follow"))
            self.assertEqual(R["onward"]["path"], R["next"], vp)
            compact(self, vp, "onward", R["onward"])
            self.assertIn("ordpar-compact", (R["onward"]["firstBody"] or "").split(), vp)

    def test_c_settings_shows_its_header(self):
        for vp in VIEWPORTS:
            s = RESULT[vp]["settings"]
            self.assertEqual((s["header"], s["footer"]), (1, 1), (vp, s))
            self.assertNotIn("ordpar-compact", s["cls"].split(), (vp, s))
            compact(self, vp, "back", RESULT[vp]["back"])     # the visit kept past Settings

    def test_d_a_fresh_tab_without_the_flag(self):
        for vp in VIEWPORTS:
            f = RESULT[vp]["fresh"]
            self.assertEqual((f["header"], f["footer"], f["nbhw"]), (1, 1, 0), (vp, f))
            self.assertNotIn("ordpar-compact", f["cls"].split(), (vp, f))

    def test_e_the_old_css_line_still_works(self):
        for vp in VIEWPORTS:
            o = RESULT[vp]["oldcss"]
            self.assertEqual((o["header"], o["footer"], o["devnote"]), (0, 0, 0), (vp, o))
            self.assertEqual(o["nbhw"], 0, (vp, o))     # 217: no button made while `nbicon` is off

    def test_f_the_flag_off_the_address(self):
        for vp in VIEWPORTS:
            d = RESULT[vp]["direct"]
            self.assertIn(d["hash"], ("", "#"), (vp, d))
            compact(self, vp, "direct", d)


class TheHeadScript(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.r = _run(_prelude() + r"""
const S = store({});
let h = head('#popup=on&q=hus', '/bm-en/', {}, S);
out.first = { classes: h.classes, replaced: h.replaced, visit: h.visit, writes: h.writes,
              session: Object.assign({}, S._m) };
h = head('', '/bm-en/123/', {}, S);
out.next = { classes: h.classes, replaced: h.replaced };
h = head('', '/settings/', {}, S);
out.settings = { classes: h.classes, session: S.getItem('ordpar-popup') };
h = head('#q=x', '/bm-en/', {}, S);
out.after = { classes: h.classes };
// beside settings: both read, both off the address, the settings' visit started as before
const S2 = store({});
h = head('#popup=on&defs=en&q=hus', '/bm-en/', {}, S2);
out.both = { classes: h.classes, replaced: h.replaced, visit: h.visit };
// the flag alone leaves the tab's settings visit as it was
const S3 = store({ 'ordpar-visit': '{"defs":"en"}' });
h = head('#popup=on&q=a', '/bm-en/', {}, S3);
out.keeps = { classes: h.classes, visit: h.visit, replaced: h.replaced };
// popup=off ends it; another value is ignored but taken off
h = head('#popup=off&q=a', '/bm-en/', {}, S);
out.off = { classes: h.classes, session: S.getItem('ordpar-popup'), replaced: h.replaced };
h = head('#popup=maybe&q=a', '/bm-en/', {}, store({}));
out.bad = { classes: h.classes, replaced: h.replaced };
// storage blocked: the address applies to its page
h = head('#popup=on&q=a', '/bm-en/', {}, null, true);
out.blocked = { classes: h.classes };
// no flag, no visit: as before
h = head('#q=hus', '/bm-en/', {}, store({}));
out.none = { classes: h.classes, replaced: h.replaced };
// a bare `#popup`, /more/'s section (Settings links to /more/#popup): an anchor, left alone
h = head('#popup', '/more/', {}, store({}));
out.anchor = { classes: h.classes, replaced: h.replaced };
process.stdout.write(JSON.stringify(out));""")

    def test_the_flag_applied_and_taken_off(self):
        f = self.r["first"]
        self.assertIn("ordpar-compact", f["classes"])
        self.assertEqual(f["replaced"], [[{"keep": 1}, "/bm-en/#q=hus"]])
        self.assertIsNone(f["visit"])                       # no settings visit started
        self.assertEqual(f["writes"], [])                   # nothing in localStorage
        self.assertEqual(f["session"], {"ordpar-popup": "on"})

    def test_held_for_the_visit_never_on_settings(self):
        self.assertIn("ordpar-compact", self.r["next"]["classes"])
        self.assertEqual(self.r["next"]["replaced"], [])
        self.assertNotIn("ordpar-compact", self.r["settings"]["classes"])
        self.assertEqual(self.r["settings"]["session"], "on")      # kept for the pages after
        self.assertIn("ordpar-compact", self.r["after"]["classes"])

    def test_beside_the_settings(self):
        b = self.r["both"]
        self.assertIn("ordpar-compact", b["classes"])
        self.assertIn("ordpar-defs-en", b["classes"])
        self.assertEqual(b["visit"], {"defs": "en"})
        self.assertEqual(b["replaced"][0][1], "/bm-en/#q=hus")
        k = self.r["keeps"]
        self.assertEqual(k["visit"], {"defs": "en"})
        self.assertIn("ordpar-compact", k["classes"])
        self.assertEqual(k["replaced"][0][1], "/bm-en/#q=a")

    def test_off_bad_blocked_none(self):
        o = self.r["off"]
        self.assertNotIn("ordpar-compact", o["classes"])
        self.assertIsNone(o["session"])
        self.assertEqual(o["replaced"][0][1], "/bm-en/#q=a")
        self.assertNotIn("ordpar-compact", self.r["bad"]["classes"])
        self.assertEqual(self.r["bad"]["replaced"][0][1], "/bm-en/#q=a")
        self.assertIn("ordpar-compact", self.r["blocked"]["classes"])
        self.assertNotIn("ordpar-compact", self.r["none"]["classes"])
        self.assertEqual(self.r["none"]["replaced"], [])

    def test_the_more_pages_anchor_left_alone(self):
        a = self.r["anchor"]
        self.assertEqual(a["replaced"], [])
        self.assertNotIn("ordpar-compact", a["classes"])


class TheAddress(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.r = _run(_prelude() + r"""
function addr(saved) { head('', '/more/', saved, null); return shell().popupAddress(); }
out.none = addr({});
out.defaults = addr({ theme: 'system', defs: 'both' });
out.one = addr({ theme: 'dark' });
out.two = addr({ defs: 'en', theme: 'dark' });
const back = head(out.two.slice(out.two.indexOf('#')), '/bm-en/', {}, store({}));
out.back = { visit: back.visit, classes: back.classes, left: back.replaced[0][1] };
process.stdout.write(JSON.stringify(out));""")

    def test_the_plain_address(self):
        self.assertEqual(self.r["none"], PLAIN)
        self.assertEqual(self.r["defaults"], PLAIN)
        self.assertEqual(about.POPUP_ADDRESS, PLAIN)

    def test_one_saved_setting(self):
        self.assertEqual(self.r["one"], "https://ordpar.no/bm-en/#popup=on&theme=dark&q={{str}}")
        self.assertEqual(self.r["two"], "https://ordpar.no/bm-en/#popup=on&theme=dark&defs=en&q={{str}}")
        self.assertTrue(self.r["two"].endswith("&q={{str}}"))
        b = self.r["back"]
        self.assertEqual(b["visit"], {"theme": "dark", "defs": "en"})
        self.assertIn("ordpar-compact", b["classes"])
        self.assertEqual(b["left"], "/bm-en/#q={{str}}")

    def test_more_marks_the_line(self):
        _t, body = about.more_page()
        codes = re.findall(r'<div class="ordpar-code"><code([^>]*)>(.*?)</code></div>', body)
        self.assertEqual([(m, c.replace("&amp;", "&")) for m, c in codes], [(" data-ordpar-popup", PLAIN)])


class TheSheet(unittest.TestCase):

    def test_the_rules(self):
        css = _read(SITE_DIR, "shell.css")
        self.assertIn("html.ordpar-compact .ordpar-header,\nhtml.ordpar-compact .ordpar-footer,\n"
                      "html.ordpar-compact .ordpar-devnote { display: none !important; }", css)
        self.assertIn("html.ordpar-compact .ordpar-nbhw{display:inline-flex}", page.SITE_CSS)
        # not the search dropdown's class (`.ordpar-popup`), which `<html>` must never carry
        self.assertNotIn("ordpar-popup'", head.THEME_JS)
        self.assertEqual(head.POPUP_KEY, "ordpar-popup")
        self.assertIn(json.dumps(head.POPUP_KEY), head.THEME_JS)


if __name__ == "__main__":
    unittest.main()
