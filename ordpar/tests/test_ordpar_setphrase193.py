# -*- coding: utf-8 -*-
"""Site decisions 193: a translated headword with no senses of its own and at least one set
phrase shows the library's label "only in set phrases" wherever the site shows its summary gloss.

The library gives such a row no summary gloss (`scripts/markup.py`: `only_in_set_phrases`,
`SET_PHRASE_LABEL`, `row_headline`); the site read the gloss directly and so showed nothing, or
"Norwegian only" on a form page. Pinned here:

* **the functions** (stub rows, always run): `article.gloss_items`, `meta_description`,
  `snippet`, `snippet_is_gloss` and `face.SiteFace.target_english` (a Norwegian-only unit's
  bare link to such a target) give the label for such a row, whatever gloss it still stores;
  the article's own head (`article.fragment`) does NOT show it, since the article itself shows
  that the headword is found only in set phrases (193 amended 2026-11-21); a row with senses
  and a gloss, and an untranslated row, are unchanged; the label is the library's string,
  never a copy;
* **over a build** (`ordpar/out/`, or `ORDPAR_TEST_OUT`; a page missing from the build skips
  its test): *avhenge* 3514 — its description and link card's description "avhenge: only in set
  phrases", no gloss line under its headword, its list snippet the label; its form page
  `/bm-en/avhang/` names *avhenge* with the label and does not say "Norwegian only"; *vinn*
  68554's label in the hover of the bare link in Norwegian-only *vinnskipelig* 68568's etymology
  ("beslektet med vinn og skipe"); *hus* 24627
  and the untranslated *vinnskipelig* 68568 unchanged (*befinne* 4893 and *befinnende* 4894 until
  2026-12-11, when *befinnende* was translated; *vinnskipelig* has no library row, no card and no
  place in the admitted list); the English search index carries no
  equivalent "only in set phrases", and *depend on* still finds an article (*avhenge av* 100771
  among them by its set phrase since site decisions 200, which indexes a fixed expression's set
  phrases and never its stored gloss: *hinge on* does not find it).

Fails on the code before 193. Stdlib unittest.
"""
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

from ordpar.sitegen import article, deck, face as face_mod  # noqa: E402
from ordpar import build_index as B  # noqa: E402

LABEL = deck.markup.SET_PHRASE_LABEL
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
INDEX = os.path.join(OUT, "index")

# stub rows: 1 set-phrase-only with no gloss; 2 set-phrase-only still storing one; 3 senses and
# a gloss; 4 neither senses nor expressions; 5 the set phrase itself
ROWS = {
    1: {"id": 1, "lemmas": [{"form": "avhenge", "homograph": None}], "pos_en": "verb",
        "senses": [], "exprs": [5]},
    2: {"id": 2, "lemmas": [{"form": "befinne", "homograph": None}], "pos_en": "verb",
        "exprs": [5], "summary": {"gloss": ["to be situated (in {befinne seg})"]}},
    3: {"id": 3, "lemmas": [{"form": "hus", "homograph": None}], "pos_en": "noun",
        "summary": {"gloss": [{"syn": ["a house"]}, {"syn": ["a building"]}]},
        "senses": [{"defn": 1, "no": ["bygning"], "en": ["a building"]}], "exprs": [5]},
    4: {"id": 4, "lemmas": [{"form": "x", "homograph": None}], "pos_en": "noun",
        "senses": [], "exprs": []},
    5: {"id": 5, "lemmas": [{"form": "avhenge av", "homograph": None}],
        "pos_en": "fixed expression", "summary": {"gloss": ["to depend on"]},
        "senses": [{"defn": 9, "no": ["være avhengig av"], "en": ["to be dependent on"]}]},
}


class StubStore:
    library = ROWS
    mirror = {}

    def is_embedded_only(self, aid):
        return False


class StubFace(face_mod.SiteFace):
    def translated_row(self, aid):
        return ROWS.get(aid)


class Functions(unittest.TestCase):

    def test_the_label_is_the_librarys(self):
        self.assertEqual(LABEL, "only in set phrases")
        src = open(os.path.join(ROOT, "ordpar", "sitegen", "article.py"), encoding="utf-8").read()
        self.assertNotIn('"only in set phrases"', src)      # never a copy of the words
        self.assertNotIn("'only in set phrases'", src)

    def test_gloss_items(self):
        self.assertEqual(article.gloss_items(ROWS[1]), [LABEL])
        self.assertEqual(article.gloss_items(ROWS[2]), [LABEL])   # whatever it still stores
        self.assertEqual(article.gloss_items(ROWS[3]), ["a house", "a building"])
        self.assertEqual(article.gloss_items(ROWS[4]), [])
        self.assertEqual(article.gloss_items(None), [])

    def test_meta_description(self):
        self.assertEqual(article.meta_description(ROWS[1], ROWS[1], None), LABEL)
        self.assertEqual(article.meta_description(ROWS[2], ROWS[2], None), LABEL)
        self.assertEqual(article.meta_description(ROWS[3], ROWS[3], None), "a house · a building")
        # an untranslated page: the row's Norwegian, as before (none here)
        self.assertEqual(article.meta_description(ROWS[1], None, None), "")

    def test_snippet(self):
        self.assertEqual(article.snippet(ROWS[1], ROWS[1]), (LABEL, "en"))
        self.assertEqual(article.snippet(ROWS[2], ROWS[2]), (LABEL, "en"))
        self.assertEqual(article.snippet(ROWS[3], ROWS[3]), ("a house · a building", "en"))
        self.assertEqual(article.snippet(ROWS[1], None), ("", "nb"))
        # the label takes the gloss's style in the rows (`"_g"`)
        self.assertTrue(article.snippet_is_gloss(ROWS[1], ROWS[1]))
        self.assertTrue(article.snippet_is_gloss(ROWS[3], ROWS[3]))
        self.assertFalse(article.snippet_is_gloss(ROWS[1], None))
        self.assertFalse(article.snippet_is_gloss(ROWS[4], ROWS[4]))


class FaceAndFragment(unittest.TestCase):

    def setUp(self):
        self.face = StubFace(StubStore())
        self.mk = face_mod.MarkupShim(self.face)
        self.saved = face_mod.install(self.face)
        self.face.set_library(ROWS)
        self.face.set_page(99)

    def tearDown(self):
        face_mod.restore(self.saved)

    def test_target_english_bare(self):
        self.assertEqual(self.face.target_english("/nob/bm/1"), ("bare", LABEL))
        self.assertEqual(self.face.target_english("/nob/bm/2"), ("bare", LABEL))
        self.assertEqual(self.face.target_english("/nob/bm/3"), ("bare", "a house · a building"))
        self.assertIsNone(self.face.target_english("/nob/bm/4"))

    def test_the_peek_on_a_norwegian_only_unit(self):
        with article.norwegian_only(self.mk):
            out = self.mk.expand("[avhenge](/nob/bm/1)", norwegian=True)
        self.assertIn('<span class="ordbok-xpeek" lang="en" data-nosnippet>%s</span>' % LABEL, out)

    def test_no_label_in_the_article_head(self):
        # 193 amended 2026-11-21: the article itself shows it; the head gets no gloss line
        lib = dict(ROWS)
        out = article.fragment(ROWS[1], ROWS[1], lib, self.mk,
                               {"homograph": "homograph {n}", "inflection": "Inflection"},
                               paradigm=False)
        self.assertNotIn('class="ordpar-gloss"', out)
        self.assertNotIn(LABEL, out.split('class="ordbok-expr', 1)[0])
        out = article.fragment(ROWS[1], None, lib, self.mk,
                               {"homograph": "homograph {n}", "inflection": "Inflection"},
                               paradigm=False)
        self.assertNotIn(LABEL, out.split('class="ordbok-expr', 1)[0])


# --------------------------------------------------------------------------- over a build

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)
import examplepins  # noqa: E402  (the untranslated example still untranslated)


def _page(*parts):
    p = os.path.join(OUT, "bm-en", *parts, "index.html")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return builtpage.full(fh.read())


def _meta(html, attr):
    m = re.search(r'<meta %s content="([^"]*)"' % re.escape(attr), html)
    return m.group(1) if m else None


def _gloss_line(html):
    m = re.search(r'<p class="ordpar-gloss"[^>]*>(.*?)</p>', html)
    return m.group(1) if m else None


def _snip(form, aid):
    p = os.path.join(INDEX, "snip", B.snippet_key(form) + ".json")
    if not os.path.exists(p):
        return False, False
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    return d.get(str(aid)), aid in d.get("_g", [])


class OverTheBuild(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        examplepins.untranslated(__file__, (68568, "vinnskipelig"), out=OUT)

    def get(self, *parts):
        html = _page(*parts)
        if html is None:
            self.skipTest("no page %s in %s" % ("/".join(parts), OUT))
        return html

    def test_avhenge_description(self):
        html = self.get("3514")
        self.assertEqual(_meta(html, 'name="description"'), "avhenge: " + LABEL)
        self.assertEqual(_meta(html, 'property="og:description"'), "avhenge: " + LABEL)

    def test_avhenge_no_head_gloss_line(self):
        self.assertIsNone(_gloss_line(self.get("3514")))

    def test_avhenge_snippet(self):
        self.get("3514")
        text, semibold = _snip("avhenge", 3514)
        if text is False:
            self.skipTest("no snippet files in %s" % INDEX)
        self.assertEqual(text, LABEL)
        self.assertTrue(semibold)

    def test_avhang_form_page(self):
        html = self.get("avhang")
        desc = _meta(html, 'name="description"')
        self.assertEqual(desc, "avhang: an inflected form of avhenge, verb (past): %s." % LABEL)
        self.assertNotIn("Norwegian only", desc)
        # the row's snippet, in the gloss's style (the page drops a redundant lang="en")
        self.assertRegex(html, r'ordpar-hit-snippet ordpar-sgloss"(?: lang="en")?>%s</span>' % LABEL)

    def test_vinn_peek_on_norwegian_only_vinnskipelig(self):
        # Norwegian only; its etymology "beslektet med vinn", a bare link (*befinnende*'s "av
        # befinne" until 2026-12-11, when *befinnende* was translated)
        html = self.get("68568")
        m = re.search(r'<a class="ordbok-xword" href="/bm-en/68554/"[^>]*>.*?</a>'
                      r'<span class="ordbok-xpeek" lang="en"(?: data-nosnippet)?>([^<]*)</span>', html)
        self.assertTrue(m, "no peek on the link to vinn")
        self.assertEqual(m.group(1), LABEL)

    def test_hus_unchanged(self):
        # *hus*'s gloss as re-authored (2026-11-27): "house · building" ("a house · a building"
        # until then)
        html = self.get("24627")
        self.assertTrue(_meta(html, 'name="description"').startswith(
            "hus: house · building. Definition: 1. "))
        self.assertEqual(_gloss_line(html), 'house<span class="ordpar-gsep"> · </span>building')
        text, semibold = _snip("hus", 24627)
        if text is not False:
            self.assertEqual((text, semibold), ("house · building", True))

    def test_untranslated_unchanged(self):
        html = self.get("68568")    # *vinnskipelig* (*befinnende* 4894 until 2026-12-11)
        desc = _meta(html, 'name="description"')
        self.assertTrue(desc.startswith("vinnskipelig (not yet in English): "), desc)
        self.assertNotIn(LABEL, desc)
        self.assertIsNone(_gloss_line(html))

    def test_english_index(self):
        files = glob.glob(os.path.join(INDEX, "en", "*.json"))
        if not files:
            self.skipTest("no English index in %s" % INDEX)
        for p in files:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            for aid, entry in (d.get("a") or {}).items():
                self.assertNotIn(LABEL, entry[-1] if isinstance(entry[-1], list) else [], (p, aid))
            self.assertNotIn(LABEL, d.get("e") or {}, p)
        E = B.EnglishIndex(INDEX)
        # "depend on" finds an article, not the label ("depend" alone is no key of the index,
        # before 193 as after). Site decisions 200 keeps a fixed expression's stored summary
        # gloss out of the index and indexes its set phrases instead: *avhenge av* 100771 is
        # found by its set phrase "to depend on", never by its stored gloss ("to hinge on")
        got = [m["id"] for m in E.matches("depend on")]
        self.assertTrue(got)
        self.assertIn(100771, got)
        self.assertNotIn(100771, [m["id"] for m in E.matches("hinge on")])
        self.assertEqual(E.matches(LABEL), [])


if __name__ == "__main__":
    unittest.main()
