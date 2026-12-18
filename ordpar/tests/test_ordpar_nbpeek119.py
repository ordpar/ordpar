# -*- coding: utf-8 -*-
"""Site-review decisions 119 (Robin, 2026-10-24): a Norwegian-only article's links carry their
TARGET's English — the page HTML's side.

Until this build a Norwegian-only unit's cross-reference was a plain link with no peek (an
untitled link: `face.SENTINEL` dropped it), so neither a hover peek nor a gloss in the mini's
header. Now, inside a Norwegian-only unit (an untranslated page, a translated page's untranslated
set phrases: `article.norwegian_only`), an untitled link to a translated target takes, from the
target's library row at build time (`face.SiteFace.target_english`):

1. a **bare** link to a target with summary glosses: the glosses joined " · " in the link's peek,
   `<span class="ordbok-xpeek" lang="en" data-nosnippet>`, exactly as a translated page's Norwegian line has it
   (the mini script takes the header gloss from it, as there);
2. a **`#def<N>`** link: that sense's whole English definition line, as the target's page shows it
   (its segments in the page's order, links reduced to their words, broken at the page's `;<br>`),
   in `<span class="ordbok-xpeek ordpar-nbdef" lang="en" data-nosnippet>` (regular weight, wrapped at 22rem; left
   out of the mini's header);
3. nothing where the target is untranslated, a bare link's target has no summary glosses, or the
   targeted sense has no English; and nothing outside a Norwegian-only unit (a translated page).

Two parts: the face over stub rows (always runs), and the built pages — *skipsur* (52907):
*ur* II bare, two glosses; *viljeutsagn* (135214): *viljen* 2 one sense; *gørrvom* (136322):
*gørrsekk* 1 Norwegian only; *telg* (60230), its compound *broddtelg* Norwegian only; *stø* IV
(58039), translated, its sense link keeping its own citing gloss — from `ordpar/out/` (or
`ORDPAR_TEST_OUT`), or fetched from `ORDPAR_TEST_BASE` (the live site before the build, snapshot
be80aae5188: failed on *stø* II, and on *krukke*, its compounds not yet links, 118); and the offline
copy's pack holding *viljeutsagn*, its peeks the page's (`build_offline.read_pack`; a build folder
only). Until 2026-11-27 the bare link
was *stø* II's *lene* II and the compounds *krukke*'s: *lene* II's glosses became one ("to lean"),
so the join no longer showed, and *krukke* and one of its compounds were translated. Until
2026-11-29 the untranslated sense target was *stø* II's *skorde* I 1 (53420), translated since, so
that its link carries the sense's English line as item 2 says. Until 2026-12-09 the one-sense link
was *stø* II's *stø* IV 1 and the untranslated sense target *kappleik*'s *bygdedans* 1 (8286): *stø*
II, *kappleik* and *bygdedans* were translated, so that *stø* II's links no longer draw item 2 at all.
Until 2026-12-11 the untranslated sense target was *rosse*'s *flage* 1 (48912, 15176), translated since.
Until 2026-12-15 the bare link was *dreneringsrør*'s *rør* I (10816, 49382), the one-sense link
*ekvipering*'s *forretning* 4 (12222, 16720) and the untranslated sense target *koloritt*'s
*klangfarge* 1 (30884, 29898): *dreneringsrør*, *ekvipering* and *klangfarge* were translated, so the
first two are no longer Norwegian-only pages (*ekvipering*'s link carries its own gloss, "shop") and
*koloritt*'s link carries the sense's English line.
Until 2026-12-17 the one-sense link was *råme*'s *rå* IV 2 (49539, 49459), the untranslated sense
target *sverdside*'s *spinneside* 1 (58678, 56107) and the compounds *gambit*'s (18958): *råme*,
*sverdside*, *spinneside*, *gambit* and its compounds were translated, so that those pages are no
longer Norwegian only. Since
then the examples are articles that the admission order reaches among the last, each checked to be
still untranslated before the tests run (`examplepins`), except *telg* and *broddtelg*, which are a
fixture (`fixturepages`): only five Norwegian-only pages of the build of 2026-12-17 had a compound
list, so *telg*'s page is rendered here through the build's own renderer with both withheld from the
library (each then drawn exactly as an article no batch has reached), unless `ORDPAR_TEST_BASE`
names another copy. *skipsur* is on the same fixture since 2026-12-18 (withheld; the admission order
would reach it within about 4,200 admissions), its link to *ur* II the library's. A page missing from the build skips its test. The browser's side
(the hover, the mini's header, the weight): `test_ordpar_browser_nbpeek119.py`.
"""
import os
import re
import sys
import unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

from ordpar.sitegen import article, face as face_mod  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
BASE = (os.environ.get("ORDPAR_TEST_BASE") or "").rstrip("/")

# stub rows: 1 translated with summary glosses; 2 translated, no summary; 3 untranslated
ROWS = {
    1: {"id": 1, "summary": {"gloss": ["to lean", "to rest, to prop (something) against"]},
        "senses": [{"defn": 2, "en": ["to hold up, upright or in place",
                                      "[to support](/nob/bm/2#def9), [to help](/nob/bm/3)"],
                    "subs": [{"defn": 5, "en": ["a {kind} of [x · y](/nob/bm/2)"]},
                             {"defn": 6, "en": []}]}]},
    2: {"id": 2, "senses": [{"defn": 9, "en": ["to back"]}]},
    3: {"id": 3, "senses": [{"defn": 4, "no": ["noe"], "en": None}]},
}


class StubStore:
    library = ROWS
    mirror = {}

    def is_embedded_only(self, aid):
        return False


class StubFace(face_mod.SiteFace):
    def translated_row(self, aid):
        return ROWS[aid] if aid in (1, 2) else None


class Face(unittest.TestCase):

    def setUp(self):
        self.face = StubFace(StubStore())
        self.mk = face_mod.MarkupShim(self.face)
        self.saved = face_mod.install(self.face)
        self.face.set_library(ROWS)
        self.face.set_page(99)

    def tearDown(self):
        face_mod.restore(self.saved)

    def nb(self, text):
        with article.norwegian_only(self.mk):
            return self.mk.expand(text, norwegian=True)

    def test_a_bare_the_summary_glosses(self):
        self.assertEqual(self.nb("[lene (II)](/nob/bm/1)"),
                         '<span class="ordbok-xref"><a class="ordbok-xword" href="/bm-en/1/" lang="nb">'
                         '<em>lene (II)</em></a><span class="ordbok-xpeek" lang="en" data-nosnippet>'
                         'to lean · to rest, to prop (something) against</span></span>')
        self.assertEqual(self.face.nb_counts, {"bare": 1, "sense": 0})

    def test_b_one_sense_the_definition_line(self):
        out = self.nb("[stø (IV, 1)](/nob/bm/1#def2)")
        self.assertIn('<span class="ordbok-xpeek ordpar-nbdef" lang="en" data-nosnippet>to hold up, upright or in '
                      'place;<br>to support, to help</span>', out)
        # a subsense, its mention's braces and its link's " · " as the page prints them
        self.assertIn('ordpar-nbdef" lang="en" data-nosnippet>a kind of x; y</span>', self.nb("[a](/nob/bm/1#def5)"))
        self.assertEqual(self.face.nb_counts, {"bare": 0, "sense": 2})

    def test_c_nothing(self):
        for text in ("[a](/nob/bm/2)",          # translated, no summary glosses
                     "[a](/nob/bm/3)",          # untranslated
                     "[a](/nob/bm/3#def4)",     # untranslated sense
                     "[a](/nob/bm/1#def6)",     # a sense with no English
                     "[a](/nob/bm/1#def77)"):   # no such sense
            self.assertNotIn("xpeek", self.nb(text), text)
        self.assertEqual(self.face.nb_counts, {"bare": 0, "sense": 0})

    def test_d_not_outside_a_norwegian_only_unit(self):
        self.assertNotIn("xpeek", self.mk.expand("[a](/nob/bm/1)", norwegian=True))
        self.assertNotIn("xpeek", self.mk.expand("[a](/nob/bm/1#def2)", norwegian=True))
        # a titled link keeps its own title inside one too
        self.assertIn('lang="en" data-nosnippet>own</span>', self.nb('[a](/nob/bm/1#def2 "own")'))

    def test_e_the_fragment_scopes(self):
        row = {"id": 99, "lemmas": [{"form": "stø", "homograph": "II"}], "pos_en": "noun",
               "senses": [{"defn": 1, "no": ["[lene (II)](/nob/bm/1)"]}]}
        lib = dict(ROWS)
        lib[99] = row
        self.face.set_library(lib)
        out = article.fragment(row, None, lib, self.mk, {"homograph": "homograph {n}",
                                                          "inflection": "Inflection"},
                               paradigm=False)
        self.assertIn('<span class="ordbok-xpeek" lang="en" data-nosnippet>to lean · to rest', out)
        self.assertEqual(self.face.nb_only, 0)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)
import examplepins  # noqa: E402  (the untranslated examples still untranslated)
import fixturepages  # noqa: E402  (the Norwegian-only page with a compound list, rendered for the test)

# the fixture (the docstring): *telg*'s page, *telg* and *broddtelg* withheld from the library; since
# 2026-12-18 *skipsur*'s page too, *skipsur* withheld (no library row on 2026-12-17)
FIXTURE_PAGES, UNTRANSLATED = (60230, 52907), (60230, 132637, 52907)
FIXTURE = []


def page(aid):
    """The article page's HTML: a fixture's (unless `ORDPAR_TEST_BASE` names another copy), else the
    built page, or None when this copy has no such page."""
    if aid in FIXTURE_PAGES and not BASE:
        if not FIXTURE:
            FIXTURE.append(fixturepages.render(__file__, FIXTURE_PAGES, UNTRANSLATED))
        return FIXTURE[0].html(aid)
    if BASE:
        try:
            with urllib.request.urlopen("%s/bm-en/%d/" % (BASE, aid), timeout=30) as r:
                return builtpage.full(r.read().decode("utf-8"))
        except Exception:
            return None
    path = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return builtpage.full(fh.read())


def xref(html, href):
    """The `<span class="ordbok-xref">` around the first link to `href` in the article."""
    m = re.search(r'<span class="ordbok-xref"><a class="ordbok-xword" href="%s"[^>]*>.*?</a>'
                  r'(?:<span class="ordbok-xpeek[^"]*" lang="en"(?: data-nosnippet)?>.*?</span>)?</span>' % re.escape(href),
                  html)
    return m.group(0) if m else None


class BuiltPages(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # the Norwegian-only pages and targets must still be untranslated (`examplepins`; the
        # build only, not a copy `ORDPAR_TEST_BASE` names)
        # (*telg*, *broddtelg* and *skipsur* are a fixture, which no batch can overtake: the docstring)
        examplepins.untranslated(__file__, (135214, "viljeutsagn"),
                                 (136322, "gørrvom"), (136320, "gørrsekk"), out=OUT)

    @classmethod
    def tearDownClass(cls):
        while FIXTURE:
            FIXTURE.pop().close()

    def get(self, aid):
        html = page(aid)
        if html is None:
            self.skipTest("no page %d in %s" % (aid, BASE or OUT))
        return html

    def test_a_skipsur_ur_bare(self):
        # *ur* II's two glosses joined (until 2026-11-27 *stø* II's *lene* II, until 2026-12-15
        # *dreneringsrør*'s *rør* I; see the docstring)
        x = xref(self.get(52907), "/bm-en/64749/")
        self.assertTrue(x and x.replace(" data-nosnippet", "").endswith(
            '</a><span class="ordbok-xpeek" lang="en">clock · watch</span></span>'), x)

    def test_b_viljeutsagn_viljen_one_sense(self):
        # *viljeutsagn*'s *viljen* 2 (until 2026-12-09 *stø* II's *stø* IV 1, until 2026-12-15
        # *ekvipering*'s *forretning* 4, until 2026-12-17 *råme*'s *rå* IV 2; see the docstring)
        x = xref(self.get(135214), "/bm-en/68299/#def4")
        self.assertTrue(x and x.replace(" data-nosnippet", "").endswith('</a><span class="ordbok-xpeek ordpar-nbdef" lang="en">'
                                         'what one or someone else wants;<br>wish</span></span>'), x)

    def test_c_gorrvom_gorrsekk_norwegian_only(self):
        # a sense link to an untranslated target (until 2026-11-29 *stø* II's *skorde* I 1, until
        # 2026-12-09 *kappleik*'s *bygdedans* 1, until 2026-12-11 *rosse*'s *flage* 1, until 2026-12-15
        # *koloritt*'s *klangfarge* 1, until 2026-12-17 *sverdside*'s *spinneside* 1; see the docstring)
        x = xref(self.get(136322), "/bm-en/136320/#def2")
        self.assertTrue(x, "no gørrsekk link")
        self.assertNotIn("xpeek", x)

    def test_d_telg_compound_untranslated_target(self):
        # *telg*'s *broddtelg* since 2026-12-17 (*gambit*'s two compounds until then), a fixture
        html = self.get(60230)
        for href in ("/bm-en/132637/",):
            x = xref(html, href)
            self.assertTrue(x, href)
            self.assertNotIn("xpeek", x, href)

    def test_e_a_translated_page_keeps_its_own_glosses(self):
        html = self.get(58039)
        self.assertNotIn("ordpar-nbdef", html)
        # its sense link keeps the citing article's gloss, not the target's line
        x = xref(html, "/bm-en/58083/#def2")
        self.assertTrue(x and x.replace(" data-nosnippet", "").endswith('<span class="ordbok-xpeek" lang="en">to support</span></span>'), x)
        self.assertNotIn("ordpar-nbdef", self.get(24627))

    def test_f_the_offline_copy_follows(self):
        # the offline copy packs the built pages (`build_offline.py`, decisions 61): *viljeutsagn*'s
        # there with its peeks (*stø* II's until 2026-12-09, *ekvipering*'s until 2026-12-15, *råme*'s
        # until 2026-12-17)
        if BASE:
            self.skipTest("the offline packs are read from a build folder")
        import glob
        import build_offline
        found = None
        for path in glob.glob(os.path.join(OUT, "offline", "bm-en-*.bin")):
            with open(path, "rb") as fh:
                items = build_offline.read_pack(fh.read())
            if 135214 in items:                     # the pack's keys are the article ids
                found = builtpage.full(items[135214].decode("utf-8"))
                break
        if found is None:
            self.skipTest("no offline pack holds 135214 in %s" % OUT)
        self.assertEqual(xref(found, "/bm-en/68299/#def4"), xref(self.get(135214), "/bm-en/68299/#def4"))
        self.assertIn("ordpar-nbdef", found)
        # the attribute since site decisions 154 (either build); *viljeserklæring*'s gloss since
        # 2026-12-17, its qualifier's markup after it (*stø* II's *lene* II, "to lean", until
        # 2026-12-09, then *ekvipering*'s *utstyr*, "equipment", then *råme*'s *fuktighet*, "moisture ·
        # humidity", until 2026-12-17)
        self.assertRegex(found, r'<span class="ordbok-xpeek" lang="en"(?: data-nosnippet)?>declaration of intent <span class="ordpar-gb">')


if __name__ == "__main__":
    unittest.main()
