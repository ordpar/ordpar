#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A Norwegian word named inside a summary gloss (a mention, `{meg}` in the data) is marked as
Norwegian, `lang="nb"`, everywhere the site draws it (site decisions 196), so a screen reader
reads it in Norwegian. It looks the same: an italic word.

Three places draw a gloss's mention:

- the article head (`sitegen/article.py`, through `markup.expand`, whose other uses are not a
  gloss's and keep a bare `<em>`), and `sitegen/glossmarks.py` `mentions_html` and
  `marked_html`: the hover and the small article's header, and the word pages (and the deck's
  rendering, which reads the same module);
- `site/lookup.js`'s gloss drawing with marks (`appendGlossText`): the list rows, suggestions,
  History, Favourites and the similar rows;
- `site/lookup.js` `englishGloss`: the English search's rows (pinned by
  `test_ordpar_enmentions196.py`).

The build check reads the built page of *a* (article 8), whose gloss names *meg*, when
`ordpar/out/` (or ORDPAR_TEST_OUT) has it; it is skipped otherwise.

    python ordpar/tests/test_ordpar_mentionlang196.py
"""
import io
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from ordpar.sitegen import glossmarks  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
LOOKUP = os.path.join(ROOT, "ordpar", "site", "lookup.js")


class Python(unittest.TestCase):
    def test_mentions_html(self):
        got = glossmarks.mentions_html("particle used before {meg}")
        self.assertIn('<em lang="nb">meg</em>', got)
        self.assertNotIn("<em>", got)

    def test_marked_html(self):
        text = "particle used before meg"
        got = glossmarks.marked_html(text, glossmarks.encode([("m", 21, 24)]))
        self.assertIn('<em lang="nb">meg</em>', got)
        self.assertNotIn("<em>", got)


class Script(unittest.TestCase):
    def test_gloss_ranges_mark_a_mention_norwegian(self):
        src = io.open(LOOKUP, encoding="utf-8").read()
        i = src.index("function appendGlossText")
        body = src[i:i + 2500]
        self.assertRegex(body, r"if \(r\[0\] === 'm'\) \{ e\.lang = 'nb'; \}")


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


class Built(unittest.TestCase):
    def test_the_head_of_a(self):
        p = os.path.join(OUT, "bm-en", "8", "index.html")
        if not os.path.isfile(p):
            self.skipTest("no built page for article 8 under %s" % OUT)
        html = builtpage.full(io.open(p, encoding="utf-8").read())
        ems = re.findall(r"<em[^>]*>meg</em>", html)
        self.assertTrue(ems, "article 8's gloss names no *meg* in the built page")
        for em in ems:
            self.assertIn('lang="nb"', em)


if __name__ == "__main__":
    unittest.main()
