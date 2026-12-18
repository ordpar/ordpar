"""Site decisions 225 (2026-12-18) in a browser (headless Edge, `browser/inflinks225.js`): the rows
under "… is an inflected form of:" look clickable.

On a computer (1,280 px) day and night and a phone (390 px) day and night, on the word pages
*gikk* and *hender* (`/bm-en/<form>/`, drawn by `lookup.js`) and the search *hender* answered on
the search page (`/bm-en/#q=hender`):

* **The underline, always**: each row's headword link `text-decoration` underline, solid, 1.5 px
  thick, 3 px below the text, in the accent at 45% (the articles' cross-reference underline's
  colour: `--ordpar-maroon` by day, the scheme's night line or tint by night), compared with a
  probe element styled the same way on the page.
* **The whole row the link**: the element under a point of the first row outside the link's own
  box (its snippet line, or the row's end) is the row's link; a real click (or tap) there opens the
  link's article. Each row holds one link.
* **The light under the pointer**: the row's background the list rows' hover colour
  (`--ordpar-pill`) while the pointer is on it, none before or after (computer).
* **The focus on the row**: the first row's link reached by Tab, `:focus-visible`, the row with a
  2 px solid outline and the hover colour, the link's own outline none (computer).

Against today's build (`ORDPAR_TEST_OUT`, the colours build) the underline and the row checks fail:
the headword was underlined only under the pointer, only the headword clicked. The dictionary's
result rows and the fallback rows keep their look (the rules are scoped to `.ordpar-inflected`):
pinned at source by `TheSheet` below, which runs without a browser.
`ORDPAR_TEST_SHOTS=<folder>` saves each page's section, hovered and focused, per view. Skipped
without Edge, bun or a build.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
import harness  # noqa: E402

SHELL_CSS = open(os.path.join(os.path.dirname(HERE), "site", "shell.css"), encoding="utf-8").read()
VIEWS = {"computer-day": {"w": 1280, "h": 900, "mobile": False, "dark": False},
         "computer-night": {"w": 1280, "h": 900, "mobile": False, "dark": True},
         "phone-day": {"w": 390, "h": 844, "mobile": True, "dark": False},
         "phone-night": {"w": 390, "h": 844, "mobile": True, "dark": True}}
PAGES = [{"name": "gikk", "url": "/bm-en/gikk/"}, {"name": "hender", "url": "/bm-en/hender/"},
         {"name": "hender-search", "url": "/bm-en/#q=hender"}]

SITE = None
R = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_inflinks225: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_TEST_SHOTS")
    for name, v in VIEWS.items():
        a = dict(v, pages=PAGES)
        if shots:
            a["shots"] = {"dir": shots.replace("\\", "/"), "prefix": "inflinks225-" + name}
        R[name] = SITE.check("inflinks225.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


def rgba(s):
    """'rgb(1, 2, 3)', 'rgba(1, 2, 3, 0.45)' or 'color(srgb 0.5 0.1 0.2 / 0.45)' -> (r, g, b, a), r g b 0..255."""
    s = s.strip()
    m = re.match(r"rgba?\(([^)]*)\)", s)
    if m:
        parts = [float(x) for x in re.split(r"[ ,/]+", m.group(1).strip()) if x]
        return tuple(parts[:3]) + (parts[3] if len(parts) > 3 else 1.0,)
    m = re.match(r"color\(srgb ([^)]*)\)", s)
    if m:
        parts = [float(x) for x in re.split(r"[ /]+", m.group(1).strip()) if x]
        return tuple(round(x * 255, 1) for x in parts[:3]) + (parts[3] if len(parts) > 3 else 1.0,)
    raise AssertionError("an unknown colour: %r" % s)


def close(a, b, tol=2.0):
    x, y = rgba(a), rgba(b)
    return all(abs(p - q) <= tol for p, q in zip(x[:3], y[:3])) and abs(x[3] - y[3]) <= 0.02


@unittest.skipIf(SKIP, SKIP or "")
class Rows(unittest.TestCase):

    def each(self):
        for view, r in R.items():
            for name, o in r["pages"].items():
                yield view, name, o

    def test_a_underlined_always(self):
        for view, name, o in self.each():
            rows = o["rows"]["rows"]
            with self.subTest(view=view, page=name):
                self.assertGreaterEqual(len(rows), 1, o)
                self.assertAlmostEqual(rgba(o["rows"]["want"])[3], 0.45, places=2)
                for row in rows:
                    self.assertEqual((row["line"], row["style"], row["thickness"], row["offset"]),
                                     ("underline", "solid", "1.5px", "3px"), row)
                    self.assertTrue(close(row["color"], o["rows"]["want"]), (row["color"], o["rows"]["want"]))
                    self.assertEqual(row["links"], 1, row)

    def test_b_the_whole_row_is_the_link(self):
        for view, name, o in self.each():
            with self.subTest(view=view, page=name):
                pt = o["point"]
                self.assertTrue(pt["outsideLinkBox"], pt)
                self.assertTrue(pt["inLink"], pt)
        for view, r in R.items():
            clicked = [o["clicked"] for o in r["pages"].values() if "clicked" in o]
            with self.subTest(view=view):
                self.assertEqual(len(clicked), 1)
                self.assertEqual(clicked[0]["path"], clicked[0]["want"], clicked[0])

    def test_c_the_light_under_the_pointer(self):
        for view, name, o in self.each():
            if R[view]["view"]["mobile"]:
                continue
            with self.subTest(view=view, page=name):
                self.assertTrue(close(o["hover"], o["rows"]["pill"]), (o["hover"], o["rows"]["pill"]))
                self.assertEqual(rgba(o["unhover"])[3], 0.0, o["unhover"])
                self.assertEqual(rgba(o["rows"]["rows"][0]["bg"])[3], 0.0)
                self.assertEqual(o["hoverCursor"], "pointer")

    def test_d_the_focus_on_the_row(self):
        for view, name, o in self.each():
            if R[view]["view"]["mobile"]:
                continue
            with self.subTest(view=view, page=name):
                f = o["focus"]
                self.assertIsNotNone(f, "Tab never reached the row's link")
                self.assertTrue(f["visible"], f)
                self.assertEqual((f["outline"], f["offset"], f["linkOutline"]), ("solid 2px", "-2px", "none"), f)
                self.assertTrue(close(f["bg"], o["rows"]["pill"]), f)


class TheSheet(unittest.TestCase):
    """The rules scoped to the inflected-form section, so no other row changes."""

    def test_a_scoped(self):
        block = SHELL_CSS[SHELL_CSS.index("/* SITE DECISIONS 225"):]
        block = block[:block.index("/* a homograph numeral in a row")]
        rules = [r for r in re.findall(r"([^{}]+)\{", re.sub(r"/\*.*?\*/", "", block, flags=re.S))]
        sel = [s.strip() for r in rules for s in r.split(",") if s.strip()]
        self.assertGreaterEqual(len(sel), 8, sel)
        for s in sel:
            self.assertTrue(s.startswith(".ordpar-inflected ") or s in (":root", "html.nightMode"), s)
        # the plain link row elsewhere keeps its look: no underline until the pointer is on it
        self.assertIn(".ordpar-hit-link {\n  font-size: 1.1rem;\n  font-weight: 600;\n  text-decoration: none;\n}", SHELL_CSS)
        self.assertIn(".ordpar-hit-link:hover { text-decoration: underline; }", SHELL_CSS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
