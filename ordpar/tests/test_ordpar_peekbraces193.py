# -*- coding: utf-8 -*-
"""Site decisions 193 (a fault found in its build): a hover peek never shows a mention's raw
braces.

A summary gloss may mention a Norwegian word, marked `{…}` in the library ("completely, entirely
(adverb {helt})", *hel* 22945). The article's own gloss line renders the mention; the hover peek
of a bare link to the article took the gloss as stored, so both a translated page's peek
(`markup.headline_gloss`, through `face.SiteFace.xref`) and a Norwegian-only page's peek
(`face.SiteFace.target_english`) showed "{helt}". Pinned here: `face._link` drops a mention's
braces from any peek, as `face.plain_en` does for a sense peek (the words kept, the braces
gone); and over a build (`ordpar/out/`, or `ORDPAR_TEST_OUT`; a missing page skips its test),
*heil* 22726's peek of its link to *hel* 22945 reads "(as an adverb, helt)" (stored "as an
adverb, {helt}" since the gloss was re-authored, 2026-11-27; "(adverb {helt})" until then), and
no peek on that page carries a brace.

Fails on the code before the fix. Stdlib unittest.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

from ordpar.sitegen import face as face_mod  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
GLOSS = "whole, entire · completely, entirely (adverb {helt})"
SHOWN = "whole, entire · completely, entirely (adverb helt)"

ROWS = {
    1: {"id": 1, "lemmas": [{"form": "hel", "homograph": None}], "pos_en": "adjective",
        "summary": {"gloss": ["whole, entire", "completely, entirely (adverb {helt})"]},
        "senses": [{"defn": 1, "no": ["fullstendig"], "en": ["complete"]}]},
}


class StubFace(face_mod.SiteFace):
    def __init__(self):
        pass

    def translated_row(self, aid):
        return ROWS.get(aid)


class Functions(unittest.TestCase):

    def test_link_drops_the_braces(self):
        out = face_mod._link("/bm-en/1/", "<em>hel</em>", GLOSS, "en")
        self.assertIn(">%s</span>" % SHOWN, out)
        self.assertNotIn("{", out)
        self.assertNotIn("}", out)

    def test_link_leaves_a_peek_without_braces(self):
        out = face_mod._link("/bm-en/1/", "<em>hus</em>", "a house · a building", "en")
        self.assertIn(">a house · a building</span>", out)

    def test_norwegian_only_bare_peek(self):
        kind, text = StubFace().target_english("/nob/bm/1")
        self.assertEqual(kind, "bare")
        # site decisions 196: the mention in italics, as the article head draws it; no brace
        self.assertEqual(text, SHOWN.replace("adverb helt", "adverb <em lang=\"nb\">helt</em>"))


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def _page(aid):
    p = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return builtpage.full(fh.read())


class OverTheBuild(unittest.TestCase):

    def test_heil_peek_of_hel(self):
        html = _page(22726)
        if html is None:
            self.skipTest("no page 22726 in %s" % OUT)
        # the peek whole, to its link's end (site decisions 196 gives its qualifier spans and its
        # mention an `em`), read as text
        peeks = re.findall(r'href="/bm-en/22945/[^"]*"[^>]*>.*?</a><span class="ordbok-xpeek[^"]*"'
                           r'[^>]*>(.*?)</span></span>', html)
        self.assertTrue(peeks, "no link to hel 22945 on heil's page")
        for p in peeks:
            # the library's "as an adverb, {helt}"
            self.assertIn("(as an adverb, helt)", re.sub(r"<[^>]+>", "", p))

    def test_no_brace_in_any_peek_on_heil(self):
        html = _page(22726)
        if html is None:
            self.skipTest("no page 22726 in %s" % OUT)
        for p in re.findall(r'<span class="ordbok-xpeek[^"]*"[^>]*>(.*?)</span>', html):
            self.assertNotIn("{", p)
            self.assertNotIn("}", p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
