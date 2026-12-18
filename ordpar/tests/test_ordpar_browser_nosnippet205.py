"""Site decisions 205: the Norwegian half of every definition line's pair kept out of a search
engine's preview, the examples' Norwegian left in it, with no change a reader can see (headless
Edge).

Through `browser/nosnippet205.js`, on *båt* 8608 (senses, examples, set phrases, an etymology),
on a computer and a phone, light and dark, under the default settings and four others (Norwegian
only, the examples' eye, the labels in Norwegian, the definitions in Norwegian):

* (a) every Norwegian member of a definition line's or the etymology's pair
  (`.ordpar-pair>span[lang=nb]`) carries `data-nosnippet`; no example's quote with its translation
  carries it or sits inside an element that does, since in a preview an example's English is of no
  use without its Norwegian;
* (b) the speaker icons are drawn inside the marked definition lines and on the examples;
* (c) the article's layout (every element's box, colour, display and visibility) and its text, and
  a screenshot of the article's part in the viewport, are the same with the attribute and after a
  script removed it, the page first seen to hold still.

The producers' side and the audio's marks: `test_ordpar_nosnippet205.py`. Fails on the build
before 205 (`ORDPAR_TEST_OUT` the deploy clone): (a) finds no marked member and (b) no icon in
one; fails on 205's first build, which marked the examples: (a) finds them marked. Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

PATH = "/bm-en/8608/"
SETTINGS = [{}, {"nbonly": "on"}, {"exeye": "on"}, {"labels": "no"}, {"defs": "no"}]
RUNS = [(m, n) for m in (False, True) for n in (False, True)]
SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def _name(mobile, night):
    return ("phone" if mobile else "computer") + ("-dark" if night else "-light")


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_nosnippet205: skipped —", SKIP)
        return
    SITE = harness.Site()
    for mobile, night in RUNS:
        RESULT[_name(mobile, night)] = SITE.check(
            "nosnippet205.js", dict(mobile=mobile, night=night, path=PATH, settings=SETTINGS), timeout=300)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class NorwegianOutOfPreviews(unittest.TestCase):
    def runs(self):
        for name, r in RESULT.items():
            self.assertNotIn("error", r, "%s: %s" % (name, r))
            self.assertEqual(len(r["runs"]), len(SETTINGS), name)
            for one in r["runs"]:
                yield "%s %s" % (name, one["settings"] or "defaults"), one

    def test_0_the_theme(self):
        for name, one in self.runs():
            self.assertEqual(one["night"], "dark" in name, name)

    def test_a_every_line_marked_and_no_example(self):
        for name, one in self.runs():
            self.assertGreaterEqual(one["members"], 7, name)
            self.assertEqual(one["unmarked"], 0, "%s: %d of %d Norwegian definition lines without data-nosnippet"
                             % (name, one["unmarked"], one["members"]))
            self.assertGreaterEqual(one["examples"], 3, name)
            self.assertEqual(one["exClosed"], 0, "%s: %d of %d examples' quotes kept from previews"
                             % (name, one["exClosed"], one["examples"]))

    def test_b_the_icons_still_drawn(self):
        for name, one in self.runs():
            self.assertGreater(one["defIcons"], 0, "%s: no icon on a marked definition line" % name)
            self.assertGreater(one["exIcons"], 0, "%s: no icon on an example" % name)

    def test_c_nothing_a_reader_sees_changes(self):
        for name, one in self.runs():
            self.assertGreater(one["stripped"], 0, name)
            # the page held still between two looks before the removal: a difference after it is
            # the attribute's
            self.assertTrue(one["steady"] and one["steadyBoxes"], "%s: the page still moving: %s"
                            % (name, one.get("unsteady")))
            self.assertTrue(one["sameText"], "%s: the article's text changed" % name)
            self.assertTrue(one["sameBoxes"], "%s: a box changed: %s" % (name, one["firstDiff"]))
            self.assertTrue(one["samePixels"], "%s: the article's pixels changed" % name)


if __name__ == "__main__":
    unittest.main()
