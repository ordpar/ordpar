"""Site decisions 200: a fixed expression's summary gloss shows nowhere on the site. A library row
whose `pos_en` is "fixed expression" may store a gloss (the deck's: a card's prompt and answer
key); the site reads it as having none, through one gate (`sitegen/sitegloss.py`), and so shows
what a fixed expression with no gloss shows.

Pins:

* **The gate** (`sitegloss`): `block` is None for a fixed expression whatever it stores, the
  stored block for any other row; `hides_gloss` and `has_gloss` agree with it.
* **The readers, over every glossed fixed expression in the library** (`articles.jsonl`, 408 rows
  when this was written): `article.gloss_items` empty, `snippet_is_gloss` false, `snippet` the
  first sense's English, `dropdown_text` the first set-phrase box (`first_idiom`),
  `snippet_marks` empty, `meta_description` no gloss, `glossmarks.head_entries` and
  `glossmarks.peek_html` empty, `build_index.library_pass` no `en` units and no gloss flag. The
  controls keep theirs: *borgerlig* (7049, an ordinary glossed word) and a headword found only in
  set phrases (its label, site decisions 193).
* **Over the build** (`ordpar/out/`, or `ORDPAR_TEST_OUT`; skipped without one), for every one of
  those rows that has a page: no gloss line in its article head; no gloss in its
  `<meta name="description">` (no "Definition: " lead, which only a gloss brings, nor the glosses
  alone); its `snip/` entry the first sense's English, cut as the index cuts it, not in `"_g"`
  (the gloss's semibold) and without `"_q"` marks; its suggestion text (`"_d"`) the first
  set-phrase box; in the English search's index (`en/*.json`) its set phrases as its units and
  nothing else, so never its stored gloss, and no entry at all where it has none; and no peek
  of a link to it, on any page, that reads as its gloss (a peek is an authored link title, which
  never joins glosses with " · ", or its target's gloss) or carries the gloss's markup.
  *I går morges* (106736): no gloss line under the headword, its Eng. phrase box still "yesterday
  morning", its suggestion "yesterday morning", its snippet "in the morning of the day before
  today". The control *borgerlig* (7049): its gloss in the head, the `snip/` entry (in `"_g"`),
  the suggestion (no `"_d"`), the English index and the peek of its link on *borgerlig moral*
  (118557).

Against the build before 200 (the deploy clone of the live site, build 317f532d780e0176) the
build checks fail: 106736's head shows "yesterday morning", every glossed expression's snippet is
its gloss, 30 peeks read as an expression's gloss. In a browser:
`test_ordpar_browser_exprgloss200.py`. Stdlib unittest.
"""
import glob
import html
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo
sys.path.insert(0, ROOT)
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
LIBRARY = os.path.join(ROOT, "articles.jsonl")

from ordpar.sitegen import article, deck, glossmarks, sitegloss  # noqa: E402
from ordpar import build_index as B  # noqa: E402

IGAR = 106736          # i går morges: gloss "yesterday morning", Eng. phrase "yesterday morning"
BORGERLIG = 7049       # the control: an ordinary translated word with a gloss
BORGERLIG_MORAL = 118557   # a page that links to borgerlig


def _rows():
    if not os.path.exists(LIBRARY):
        raise unittest.SkipTest("no articles.jsonl")
    out = []
    with open(LIBRARY, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


_LIB = {}


def library():
    if not _LIB:
        _LIB.update({r["id"]: r for r in _rows()})
    return _LIB


def glossed_expressions():
    """{id: row}: the library's fixed expressions that store a summary gloss."""
    return {i: r for i, r in library().items()
            if r.get("pos_en") == "fixed expression" and (r.get("summary") or {}).get("gloss")}


def stored_gloss(row):
    """The stored headline gloss as plain text, joined " · " as every surface joins it."""
    return " · ".join(article._plain(x) for x in deck.gloss.headline_rendered(deck.gloss.block_of(row)))


class Gate(unittest.TestCase):

    def test_block(self):
        expr = {"id": 1, "pos_en": "fixed expression", "summary": {"gloss": ["a"]}}
        word = {"id": 2, "pos_en": "noun", "summary": {"gloss": ["a"]}}
        self.assertIsNone(sitegloss.block(expr))
        self.assertTrue(sitegloss.hides_gloss(expr))
        self.assertFalse(sitegloss.has_gloss(expr))
        self.assertIs(sitegloss.block(word), word["summary"])
        self.assertFalse(sitegloss.hides_gloss(word))
        self.assertTrue(sitegloss.has_gloss(word))
        self.assertIsNone(sitegloss.block(None))
        self.assertIsNone(sitegloss.block({"id": 3, "pos_en": "noun"}))
        self.assertFalse(sitegloss.has_gloss({"id": 4, "pos_en": "noun", "summary": {"gloss": []}}))


class Readers(unittest.TestCase):

    def test_every_glossed_expression_reads_as_unglossed(self):
        rows = glossed_expressions()
        self.assertGreater(len(rows), 100)
        bad = []
        for aid, r in sorted(rows.items()):
            got = {
                "gloss_items": article.gloss_items(r),
                "snippet_is_gloss": article.snippet_is_gloss(r, r),
                "snippet_marks": article.snippet_marks(r, r),
                "head_entries": glossmarks.head_entries(r, lambda t: t),
                "peek_html": glossmarks.peek_html(r),
            }
            want = {"gloss_items": [], "snippet_is_gloss": False, "snippet_marks": "",
                    "head_entries": [], "peek_html": ""}
            if got != want:
                bad.append((aid, got))
            if article.snippet(r, r)[0] != article._plain(article._first_line(r, "en")):
                bad.append((aid, "snippet", article.snippet(r, r)))
            if article.dropdown_text(r, r) != article._plain(article.first_idiom(r)):
                bad.append((aid, "dropdown_text", article.dropdown_text(r, r)))
            if article.meta_description(r, r, None) == stored_gloss(r):
                bad.append((aid, "meta_description"))
        self.assertEqual(bad[:5], [], "%d glossed expressions still read with their gloss" % len(bad))

    def test_i_gar_morges(self):
        r = library().get(IGAR)
        if r is None:
            self.skipTest("no row %d" % IGAR)
        self.assertEqual(stored_gloss(r), "yesterday morning")       # the library keeps it
        self.assertEqual(article.gloss_items(r), [])
        self.assertEqual(article.dropdown_text(r, r), "yesterday morning")   # its Eng. phrase box
        self.assertEqual(article.snippet(r, r), ("in the morning of the day before today", "en"))
        self.assertFalse(article.snippet_is_gloss(r, r))

    def test_control_keeps_its_gloss(self):
        r = library().get(BORGERLIG)
        if r is None:
            self.skipTest("no row %d" % BORGERLIG)
        items = article.gloss_items(r)
        self.assertTrue(items and items[0].startswith("non-socialist"), items)
        self.assertTrue(article.snippet_is_gloss(r, r))
        self.assertIsNone(article.dropdown_text(r, r))
        self.assertTrue(glossmarks.head_entries(r, lambda t: t))
        self.assertIn("non-socialist", glossmarks.peek_html(r))
        self.assertTrue(article.snippet_marks(r, r))

    def test_set_phrase_only_headword_keeps_its_label(self):
        rows = [r for r in library().values() if deck.markup.only_in_set_phrases(r)]
        if not rows:
            self.skipTest("no headword found only in set phrases")
        for r in rows[:20]:
            self.assertNotEqual(r.get("pos_en"), "fixed expression", r["id"])
            self.assertEqual(article.gloss_items(r), [deck.markup.SET_PHRASE_LABEL], r["id"])
            self.assertTrue(article.snippet_is_gloss(r, r), r["id"])

    def test_library_pass(self):
        rows = [library()[i] for i in (IGAR, BORGERLIG) if i in library()]
        if len(rows) < 2:
            self.skipTest("rows missing")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "articles.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            _ids, lite = B.library_pass(path)
        self.assertFalse(lite[IGAR]["gloss"])
        self.assertNotIn("en", lite[IGAR])
        self.assertTrue(lite[BORGERLIG]["gloss"])
        self.assertTrue(lite[BORGERLIG]["en"])


# --- over the build -------------------------------------------------------------------------

def _need_build():
    if not os.path.isdir(os.path.join(OUT, "bm-en")) or not os.path.isdir(os.path.join(OUT, "index", "snip")):
        raise unittest.SkipTest("no build in %s" % OUT)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def _page(aid):
    p = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return builtpage.full(f.read())


_SNIP = {}


def snips():
    """Every `snip/` file folded together: {"text": {id: text}, "g": {ids}, "d": {id: text},
    "q": {id: marks}}."""
    if not _SNIP:
        text, g, d, q = {}, set(), {}, {}
        for p in glob.glob(os.path.join(OUT, "index", "snip", "*.json")):
            with open(p, encoding="utf-8") as f:
                s = json.load(f)
            for k, v in s.items():
                if not k.startswith("_"):
                    text[int(k)] = v
            g.update(s.get("_g") or [])
            d.update({int(k): v for k, v in (s.get("_d") or {}).items()})
            q.update({int(k): v for k, v in (s.get("_q") or {}).items()})
        _SNIP.update(text=text, g=g, d=d, q=q)
    return _SNIP


_EN = {}


def english():
    """The English index folded together: {"a": {ids}, "posted": {ids with a unit under a key},
    "units": {id: its units}}."""
    if not _EN:
        a, posted, units = set(), set(), {}
        for p in glob.glob(os.path.join(OUT, "index", "en", "*.json")):
            with open(p, encoding="utf-8") as f:
                s = json.load(f)
            a.update(int(k) for k in (s.get("a") or {}))
            units.update((int(k), v[5]) for k, v in (s.get("a") or {}).items())
            for v in s.values():
                if isinstance(v, dict):
                    for lst in v.values():
                        if isinstance(lst, list) and lst and all(isinstance(x, list) for x in lst):
                            posted.update(x[0] for x in lst if x and isinstance(x[0], int))
        _EN.update(a=a, posted=posted, units=units)
    return _EN


_DESC = re.compile(r'<meta name="description" content="([^"]*)"')
_GLOSS_LINE = re.compile(r'<p class="ordpar-gloss"[^>]*>(.*?)</p>', re.S)


def _desc(page):
    m = _DESC.search(page)
    return html.unescape(m.group(1)) if m else ""


class Built(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        _need_build()
        cls.rows = glossed_expressions()
        cls.pages = {aid: _page(aid) for aid in cls.rows}
        cls.pages = {aid: p for aid, p in cls.pages.items() if p is not None}
        if not cls.pages:
            raise unittest.SkipTest("none of the glossed expressions has a page in %s" % OUT)

    def test_a_no_gloss_line_in_the_head(self):
        bad = [aid for aid, p in self.pages.items() if 'class="ordpar-gloss"' in p]
        self.assertEqual(bad[:10], [], "%d of %d pages show a gloss line (%s)" % (len(bad), len(self.pages), OUT))

    def test_b_no_gloss_in_the_meta_description(self):
        bad = []
        for aid, p in self.pages.items():
            d = _desc(p)
            g = stored_gloss(self.rows[aid]).rstrip(".")
            # the glosses alone, unless they are word for word the page's one definition (four
            # rows, such as skrape bunnen 105041: "to use one's last reserves" both)
            alone = d.rstrip(".").endswith(": " + g) or d.rstrip(".") == g
            first = article._plain(article._first_line(self.rows[aid], "en")).rstrip(".")
            if "Definition: " in d or (alone and g != first):
                bad.append((aid, d[:80]))
        self.assertEqual(bad[:5], [], "%d of %d descriptions read a gloss (%s)" % (len(bad), len(self.pages), OUT))

    def test_c_snip_entry_is_the_first_sense(self):
        s = snips()
        bad = []
        for aid in self.pages:
            if aid not in s["text"]:
                continue
            r = self.rows[aid]
            want = B.snippet_text(article._plain(article._first_line(r, "en")))
            if s["text"][aid] != want or aid in s["g"] or aid in s["q"]:
                bad.append((aid, s["text"][aid][:60], aid in s["g"], aid in s["q"]))
        self.assertEqual(bad[:5], [], "%d snip/ entries read a gloss (%s)" % (len(bad), OUT))

    def test_d_suggestion_is_the_set_phrase_box(self):
        s = snips()
        bad = []
        for aid in self.pages:
            if aid not in s["text"]:
                continue
            want = B.snippet_text(article._plain(article.first_idiom(self.rows[aid])))
            if s["d"].get(aid) != want:
                bad.append((aid, s["d"].get(aid), want))
        self.assertEqual(bad[:5], [], "%d suggestion texts are not the set-phrase box (%s)" % (len(bad), OUT))

    def test_e_not_in_the_english_index(self):
        # site decisions 200, its follow-up: a fixed expression is in the English index by its
        # set phrases only; its stored gloss is never a unit of it, and one with no set phrase
        # is not there at all
        en = english()
        if not en["a"]:
            self.skipTest("no English index in %s" % OUT)
        bad = []
        for aid in sorted(self.rows):
            phrases = [article._plain(x) for x in B.set_phrases(self.rows[aid])]
            if aid not in en["a"]:
                if aid in en["posted"]:
                    bad.append((aid, "posted, no article"))
                continue
            if not phrases or en["units"][aid] != phrases:
                bad.append((aid, en["units"][aid], phrases))
        self.assertEqual(bad[:10], [], "%d glossed expressions in the English index by more than "
                         "their set phrases (%s)" % (len(bad), OUT))

    def test_f_no_peek_reads_as_the_gloss(self):
        ids = sorted(self.rows)
        # quoted or not (the build writes the quotes a value needs none for without them: site
        # decisions 156), the classes in either name (part B: the build writes them short; every
        # page read here through `builtpage` would take minutes)
        from ordpar.sitegen import classes
        alt = lambda n: "(?:%s)" % "|".join(map(re.escape, classes.names(n)))
        link = re.compile(r'href="?/bm-en/(%s)/(?:"|(?=[\s>]))[^>]*>(?:(?!</a>).)*</a><span class="?%s(?=[\s">])[^>]*>(.*?)</span></span>'
                          % ("|".join(map(str, ids)), alt("ordbok-xpeek")), re.S)
        marks = re.compile(r'class="?[^">]*?\b%s(?=[\s">])|class="?[^">]*?\b%s(?=[\s">])' % (alt("ordpar-gq"), alt("ordpar-gexpl")))
        glosses = {aid: stored_gloss(self.rows[aid]) for aid in ids}
        bad, seen = [], 0
        for p in glob.glob(os.path.join(OUT, "bm-en", "*", "index.html")):
            with open(p, encoding="utf-8") as f:
                src = f.read()
            if "/bm-en/" not in src:
                continue
            for m in link.finditer(src):
                seen += 1
                aid, inner = int(m.group(1)), m.group(2)
                text = html.unescape(re.sub(r"<[^>]+>", "", inner))
                g = glosses[aid]
                if (" · " in g and text == g) or marks.search(inner):
                    bad.append((os.path.basename(os.path.dirname(p)), aid, text[:60]))
        self.assertGreater(seen, 0, "no links to a glossed expression found in %s" % OUT)
        self.assertEqual(bad[:5], [], "%d peeks read as an expression's gloss (%s)" % (len(bad), OUT))

    def test_g_i_gar_morges(self):
        p = _page(IGAR)
        if p is None:
            self.skipTest("no page %d in %s" % (IGAR, OUT))
        self.assertFalse('class="ordpar-gloss"' in p, "106736 shows a gloss line (%s)" % OUT)
        self.assertTrue('<span class="ordbok-idiom-eng">yesterday morning</span>' in p,
                        "106736 lost its Eng. phrase box (%s)" % OUT)
        self.assertNotIn("yesterday morning", _desc(p), OUT)
        # the page's own snippet and suggestion text (a History row drawn from the page)
        self.assertIn('data-snip="in the morning of the day before today"', p[:600], OUT)
        self.assertIn('data-drop="yesterday morning"', p[:600], OUT)
        s = snips()
        self.assertEqual(s["text"].get(IGAR), "in the morning of the day before today", OUT)
        self.assertEqual(s["d"].get(IGAR), "yesterday morning", OUT)
        self.assertNotIn(IGAR, s["g"], OUT)

    def test_h_the_control_keeps_its_gloss(self):
        p = _page(BORGERLIG)
        if p is None:
            self.skipTest("no page %d in %s" % (BORGERLIG, OUT))
        m = _GLOSS_LINE.search(p)
        self.assertTrue(m and "non-socialist" in m.group(1), OUT)
        self.assertIn("non-socialist", _desc(p))
        s = snips()
        self.assertTrue(s["text"].get(BORGERLIG, "").startswith("non-socialist"), OUT)
        self.assertIn(BORGERLIG, s["g"])
        self.assertNotIn(BORGERLIG, s["d"])
        en = english()
        if en["a"]:
            self.assertIn(BORGERLIG, en["a"])
        q = _page(BORGERLIG_MORAL)
        if q is None:
            self.skipTest("no page %d in %s" % (BORGERLIG_MORAL, OUT))
        m = re.search(r'href="/bm-en/%d/"[^>]*>(?:(?!</a>).)*</a><span class="ordbok-xpeek[^"]*"[^>]*>(.*?)</span></span>'
                      % BORGERLIG, q, re.S)
        self.assertTrue(m and "non-socialist" in m.group(1), OUT)


if __name__ == "__main__":
    unittest.main()
