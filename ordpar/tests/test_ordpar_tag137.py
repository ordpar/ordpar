"""Site decisions 137 (Robin, 2026-10-26): "We can drop the "translated" tag from the list views. The
"Norwegian only" tag alone is enough."

Every row that tags an article — a search's list rows and inflected-form rows (`lookup.js`), the
rows of Favourites and History (the same code), a word page's built rows (`sitegen/wordpages.py`
`_tag`) — tags only an untranslated article, "Norwegian only"; a translated one has no tag. (The
suggestions and History's links mark a translated word by colour, not a tag: unchanged.)

The source side always runs; the built side reads *reile*'s word page `/bm-en/reile/` (three
entries, one translated, two Norwegian-only, as on 2026-12-15; *kolle* until then, when a second of
its four articles was translated and the other two were admitted; *råke* until 2026-12-11, when its
other three articles were translated, and *fly* until 2026-12-09, when all five of its articles were
translated) through an index fixture (`fixturepages.render(..., index=True)`, `fixtureindex`):
*reile* I and III (126161, 126164) withheld, as they had no library row on 2026-12-17, so the page
keeps its shape when a batch reaches them; while they still have none it is the build's own page.
Skipped without a build. Before this build: fails on both (the source's `tag.translated`; the
built page's two "translated" tags); the second not re-checked since the page is a fixture's.
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
sys.path.insert(0, ORDPAR)
from sitegen import wordpages  # noqa: E402

OUT = os.path.join(ORDPAR, "out")


def read(*parts):
    with open(os.path.join(ORDPAR, *parts), encoding="utf-8") as f:
        return f.read()


class Source(unittest.TestCase):

    def test_a_lookup_js_tags_only_norwegian_only(self):
        js = read("site", "lookup.js")
        self.assertNotIn("tag.translated", js)
        self.assertNotIn("ordpar-tag is-translated", js)
        self.assertEqual(js.count("t('tag.norwegianOnly')"), 2, "the two row kinds")

    def test_b_strings_and_sheet(self):
        strings = json.loads(read("site", "strings", "en.json"))
        self.assertNotIn("tag.translated", strings)
        self.assertEqual(strings["tag.norwegianOnly"], "Norwegian only")
        self.assertNotIn(".ordpar-tag.is-translated", read("site", "shell.css"))

    def test_c_word_page_rows(self):
        s = {"tag.norwegianOnly": "Norwegian only"}
        self.assertEqual(wordpages._tag({"translated": True}, s), "")
        self.assertEqual(wordpages._tag({"translated": False}, s),
                         '<span class="ordpar-tag">Norwegian only</span>')


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)
import fixturepages  # noqa: E402  (the index side of a fixture: reile I and III untranslated)


@unittest.skipUnless(os.path.exists(os.path.join(OUT, "bm-en", "reile", "index.html")), "no build")
class Built(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # an index fixture: reile I and III withheld (no library row on 2026-12-17), reile II
        # (47868, "bolt") the library's
        cls.fx = fixturepages.render(__file__, untranslated=[126161, 126164], index=True,
                                     words=["reile"])

    @classmethod
    def tearDownClass(cls):
        cls.fx.close()

    def test_d_reile_word_page(self):
        # reile's two untranslated articles (126161, 126164) had no library row, no card, were not
        # admitted and were cited by no library row on 2026-12-15; 47868 is translated. No word page
        # had three untranslated articles beside a translated one that were all off the admitted
        # list (2026-12-15), so the count is two, as the page has
        page = builtpage.full(self.fx.read("/bm-en/reile/"))
        tags = re.findall(r'<span class="ordpar-tag[^"]*">([^<]*)</span>', page)
        self.assertNotIn("translated", tags)
        self.assertEqual(tags.count("Norwegian only"), 2, tags)


if __name__ == "__main__":
    unittest.main(verbosity=2)
