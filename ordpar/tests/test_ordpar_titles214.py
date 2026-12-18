"""Site decisions 214: the English equivalent in an article page's title, and the form pages
out of search engines' index.

Amends decisions 128's title and 190's sitemap. Two rules:

* **The title.** A translated article page whose head shows a summary gloss is titled
  "bru, bro (noun): bridge — Norwegian–English dictionary": 128's first half (the headword
  line, with or without its numerals, then the class where there is one), ": ", the FIRST
  summary gloss item as plain text, " — " and the dictionary's name. An item that ends in a
  qualifier, as the gloss marks it (the page's `.ordpar-gb` brackets), loses it ("bridge (of a
  ship)" -> "bridge"), unless nothing would be left; a bracket that is part of the English
  ("to smell (of)") stays; a comma inside the item stays; nothing else is cut (`describe.title_gloss`). A
  translated page with NO summary gloss (mostly set phrases) names its list-view snippet
  instead, uncut, by the same rule ("fra A til Å: from beginning to end — …"); a headword found
  only in set phrases, a page whose snippet is empty or Norwegian, and an untranslated page
  keep 128's title (`build_site.title_english`).
* **The form pages** carry `noindex` (links still followed) and are not in any sitemap file;
  their canonical stays their own.

Two parts:

* **unit**: `describe.page_title` and `describe.title_gloss` on the rules' rows;
  `build_site.title_english` (the summary gloss first, else the snippet; none for an "only in
  set phrases" headword, an empty or Norwegian snippet, an untranslated page);
  `wordpages.render` for a form page; `build_index.write_word_pages` over the fixture of
  `test_ordpar_canonical190.py` (its `_article`, `_a`), whose sitemap must hold no form page
  and whose form page carries `noindex`.
* **built** (over `ordpar/out/`, or `ORDPAR_TEST_OUT`; skipped when its `index.html` is
  absent): every translated article page the sitemap lists whose head shows a summary gloss
  (`<p class="ordpar-gloss">` in the head) has a title of the new shape, its gloss the rule's
  reading of that line's first item; where the head shows none, the title names the page's
  snippet as the article build recorded it (`ordpar/.build/build-snippets.json`, uncut; only on
  the repository's own build), and an "only in set phrases" page names nothing;
  `og:title` equals `<title>` on every article page; *bru, bro* (7663) reads exactly "bru, bro
  (noun): bridge — Norwegian–English dictionary", *fra A til Å* (100583) "fra A til Å: from
  beginning to end — Norwegian–English dictionary";
  every form page carries `noindex`; no form page is in any sitemap file; every sitemap address
  is a built page without `noindex`. A full pass, not a sample: the first 12,000 bytes of every
  article page and the whole of every word and form page, read in eight threads (a few
  minutes).
"""
import html
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from ordpar import build_index as BI  # noqa: E402
from ordpar.sitegen import describe as D  # noqa: E402
from ordpar.sitegen import wordpages as W  # noqa: E402
from ordpar.sitegen import head as H  # noqa: E402
from ordpar.sitegen import sitemap as SM  # noqa: E402
from ordpar.sitegen import chrome  # noqa: E402
from ordpar.sitegen.strings import EN  # noqa: E402
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)
from test_ordpar_canonical190 import _article, _a, head, is_form_page  # noqa: E402  (the fixture)

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
SITE = "https://ordpar.no"
DICT = " — " + EN["dictionary_name"]
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
OGTITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)">')
#: the summary gloss line in the article's head: after the headline, before the head block ends
GLOSS_RE = re.compile(r'<h1 class="ordpar-hw".*?</h1>(.*?)</div>', re.S)
GLOSS_P = re.compile(r'<p class="ordpar-gloss"[^>]*>(.*?)</p>', re.S)
TAG = re.compile(r"<[^>]+>")


def L(*forms):
    """Headline lemmas as `build_site.head_lemmas` gives them: ("skip", "II") or "bru"."""
    return [{"form": f, "homograph": None} if isinstance(f, str) else {"form": f[0], "homograph": f[1]}
            for f in forms]


# --- the unit ----------------------------------------------------------------------------------

class Title(unittest.TestCase):

    def test_a_with_a_class(self):
        self.assertEqual(D.page_title(L("bru", "bro"), "noun", False, EN, gloss="bridge"),
                         "bru, bro (noun): bridge — Norwegian–English dictionary")

    def test_b_without_a_class(self):
        self.assertEqual(D.page_title(L("fra A til Å"), None, False, EN, gloss="from beginning to end"),
                         "fra A til Å: from beginning to end — Norwegian–English dictionary")

    def test_c_with_the_numeral(self):
        self.assertEqual(D.page_title(L(("skip", "II")), "noun", True, EN, gloss="ship"),
                         "skip II (noun): ship — Norwegian–English dictionary")

    def test_d_the_qualifier_dropped(self):
        # a qualifier is known by its mark (`glossmarks`: "p" from "(" to ")"), never its wording
        self.assertEqual(D.title_gloss("bridge (of a ship)", [("p", 7, 18)]), "bridge")
        self.assertEqual(D.page_title(L("bru"), "noun", False, EN, gloss="bridge (of a ship)",
                                      gloss_marks=[("p", 7, 18)]),
                         "bru (noun): bridge — Norwegian–English dictionary")
        # a bracket within the qualifier goes with it
        t = "chock-, completely (intensifying (before full))"
        self.assertEqual(D.title_gloss(t, [("p", 19, len(t))]), "chock-, completely")
        # the optional element is English, the qualifier after it goes: "to smell (of) (literary)"
        t = "to smell (of) (literary)"
        self.assertEqual(D.title_gloss(t, [("p", 14, len(t))]), "to smell (of)")
        # a synonym's own variety qualifier ends the item: marked, so dropped
        t = "retirement flat (British), retirement apartment (US)"
        self.assertEqual(D.title_gloss(t, [("p", 16, 25), ("p", 48, len(t))]),
                         "retirement flat (British), retirement apartment")
        # a qualifier not at the end stays
        self.assertEqual(D.title_gloss("(be) able", [("p", 0, 4)]), "(be) able")

    def test_d2_a_bracket_that_is_english_kept(self):
        # no mark: the bracket is part of the English (an optional element), kept
        for t in ("to smell (of)", "to tidy (up)", "bridge (of a ship)", "active (voice)"):
            self.assertEqual(D.title_gloss(t), t)
            self.assertEqual(D.title_gloss(t, [("m", 0, 2)]), t)
        self.assertEqual(D.page_title(L("rydde"), "verb", False, EN, gloss="to tidy (up)"),
                         "rydde (verb): to tidy (up) — Norwegian–English dictionary")

    def test_e_only_a_bracket_kept_whole(self):
        self.assertEqual(D.title_gloss("(as a participle)", [("p", 0, 17)]), "(as a participle)")
        self.assertEqual(D.page_title(L("brent"), "adjective", False, EN, gloss="(as a participle)",
                                      gloss_marks=[("p", 0, 17)]),
                         "brent (adjective): (as a participle) — Norwegian–English dictionary")

    def test_f_a_comma_kept(self):
        self.assertEqual(D.title_gloss("type, kind"), "type, kind")
        self.assertEqual(D.page_title(L("forresten"), "adverb", False, EN, gloss="by the way, incidentally"),
                         "forresten (adverb): by the way, incidentally — Norwegian–English dictionary")

    def test_g_no_summary_gloss_unchanged(self):
        for g in (None, ""):
            self.assertEqual(D.page_title(L("bru", "bro"), "noun", False, EN, gloss=g),
                             "bru, bro (noun) — Norwegian–English dictionary")
        self.assertEqual(D.page_title(L("bru", "bro"), "noun", False, EN),
                         "bru, bro (noun) — Norwegian–English dictionary")

    def test_h_the_dictionary_name_is_the_pairs(self):
        s = dict(EN, dictionary_name="Norsk–tysk ordbok")
        self.assertEqual(D.page_title(L("bru"), "noun", False, s, gloss="Brücke"),
                         "bru (noun): Brücke — Norsk–tysk ordbok")


class English(unittest.TestCase):
    """Which English the title names (`build_site.title_english`)."""

    @classmethod
    def setUpClass(cls):
        from ordpar import build_site
        cls.f = staticmethod(build_site.title_english)

    ROW = {"senses": [{"en": ["x"]}]}
    SET_ONLY = {"senses": [], "exprs": [1, 2]}

    def test_a_the_summary_gloss_first(self):
        self.assertEqual(self.f("en", self.ROW, ["bridge", "jetty"], "bridge · jetty", "en"),
                         ("bridge", "summary"))

    def test_b_a_set_phrase_without_a_summary_gloss_takes_its_snippet(self):
        self.assertEqual(self.f("en", self.ROW, [], "from beginning to end", "en"),
                         ("from beginning to end", "snippet"))
        self.assertEqual(D.page_title(L("fra A til Å"), None, False, EN,
                                      gloss=self.f("en", self.ROW, [], "from beginning to end", "en")[0]),
                         "fra A til Å: from beginning to end — Norwegian–English dictionary")

    def test_c_only_in_set_phrases_none(self):
        self.assertEqual(self.f("en", self.SET_ONLY, ["only in set phrases"], "only in set phrases", "en"),
                         (None, None))
        # the label as a snippet, an empty one, a Norwegian one: none
        for snip, lang in (("only in set phrases", "en"), ("", "en"), ("  ", "en"), ("et hus", "nb")):
            self.assertEqual(self.f("en", self.ROW, [], snip, lang), (None, None), (snip, lang))

    def test_d_untranslated_none(self):
        self.assertEqual(self.f("no", None, [], "et hus", "nb"), (None, None))


class Page(unittest.TestCase):
    """The article page renders the title it is given the gloss for, and an untranslated page
    keeps 128's title (`page.render`, through the build's own call)."""

    def render(self, translated, gloss):
        from ordpar.sitegen import page as P
        return P.render(aid=7663, lemmas=L("bru", "bro"), article="<div class=\"ordbok\"></div>",
                        translated=translated, other_entries=0, strings=EN, stamp="",
                        description="bru: bridge.", mk=None, pos_class="noun", numerals=False,
                        gloss=gloss)

    def test_a_translated(self):
        t = builtpage.full(self.render(True, "bridge"))
        self.assertIn("<title>bru, bro (noun): bridge — Norwegian–English dictionary</title>", t)
        self.assertIn('<meta property="og:title" content="bru, bro (noun): bridge — Norwegian–English dictionary">', t)

    def test_b_untranslated_unchanged(self):
        # the build never passes a gloss for an untranslated page; the page ignores one if it did
        t = builtpage.full(self.render(False, "bridge"))
        self.assertIn("<title>bru, bro (noun) — Norwegian–English dictionary</title>", t)
        self.assertIn(H.ROBOTS_NOINDEX, t)


class FormPages(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ordpar-214-")
        out = cls.out = os.path.join(cls.tmp, "out")
        bm = os.path.join(out, "bm-en")
        for aid, word in ((1, "hus"), (2, "så"), (3, "så"), (5, "tå")):
            os.makedirs(os.path.join(bm, str(aid)))
            with open(os.path.join(bm, str(aid), "index.html"), "w", encoding="utf-8", newline="\n") as f:
                f.write(_article(aid, word))
        os.makedirs(os.path.join(out, "site"))
        for n in ("theme.js", "ordpar.css", "ordpar.js"):
            with open(os.path.join(out, "site", n), "w", encoding="utf-8") as f:
                f.write("/* %s */" % n)
        arts = os.path.join(cls.tmp, "sitemap-articles.json")
        with open(arts, "w", encoding="utf-8") as f:
            json.dump([1, 2, 3, 5], f)
        ta = _a(5, "tå")
        ta_row = dict(ta, label="plural indefinite", label_nb="ubestemt form flertall", keys=frozenset())
        plan = {"words": {"hus": {"form": "hus", "arts": [_a(1, "hus")], "count": 1, "rows": []},
                          "så": {"form": "så", "arts": [_a(2, "så"), _a(3, "så")], "count": 2, "rows": []}},
                "forms": {"tær": {"form": "tær", "arts": [], "count": 1, "rows": [("tær", [ta_row])],
                                  "freq": 500}}}
        saved = BI.SITEMAP_ARTICLES_PATH
        BI.SITEMAP_ARTICLES_PATH = arts
        try:
            cls.got = BI.write_word_pages(out, plan, {})
        finally:
            BI.SITEMAP_ARTICLES_PATH = saved
        cls.locs = SM.read_locs(SM.from_folder(out))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def page(self, word):
        with open(os.path.join(self.out, "bm-en", word, "index.html"), encoding="utf-8") as f:
            return builtpage.full(f.read())

    def test_a_render_noindex(self):
        s = chrome.strings("en")
        t = W.render(fq="tær", word="tær", title=W.several_title("tær", s), description="tær: …",
                     canonical=W.word_path("tær"), s=s,
                     assets={H.THEME_JS_HREF: "/site/theme.js", "/site/ordpar.css": "/site/ordpar.css",
                             "/site/ordpar.js": "/site/ordpar.js"},
                     snip=lambda a: ("", False, "", ""),
                     page={"count": 1, "arts": [], "forms": [("tær", [dict(_a(5, "tå"), label="plural indefinite",
                                                                             label_nb="", keys=frozenset())])]})
        self.assertIn(H.ROBOTS_NOINDEX, t)

    def test_b_the_built_form_page(self):
        t = self.page("tær")
        self.assertIn(H.ROBOTS_NOINDEX, head(t))
        self.assertIn('<link rel="canonical" href="%s%s">' % (SITE, W.word_path("tær")), t)
        self.assertIn("<title>tær — Norwegian–English dictionary</title>", t)
        # a word page is unchanged: indexed (its canonical decides)
        self.assertNotIn(H.ROBOTS_NOINDEX, head(self.page("så")))
        self.assertNotIn(H.ROBOTS_NOINDEX, head(self.page("hus")))

    def test_c_no_form_page_in_the_sitemap(self):
        self.assertNotIn(SITE + W.word_path("tær"), self.locs)
        self.assertEqual(self.locs[:len(W.INDEXED_OTHER)], [SITE + p for p in W.INDEXED_OTHER])
        self.assertEqual(len(self.locs), len(W.INDEXED_OTHER) + 4)
        self.assertEqual(self.got["sitemap_form_pages"], 0)
        self.assertEqual(self.got["form_pages_noindex"], 1)


# --- the built site ----------------------------------------------------------------------------

def gloss_line(t):
    """The plain text of the head's summary gloss line, or None where the head shows none."""
    m = GLOSS_RE.search(t)
    g = GLOSS_P.search(m.group(1)) if m else None
    return " ".join(html.unescape(TAG.sub("", g.group(1))).split()) if g else None


SEP_SPAN = re.compile(r'<span class="ordpar-gsep"[^>]*>.*?</span>', re.S)
QOPEN = '<span class="ordpar-gb">(</span>'
QCLOSE = '<span class="ordpar-gb">)</span>'
EXPL_OPEN = '<span class="ordpar-gexpl">'


def _plain(fragment):
    return " ".join(html.unescape(TAG.sub("", fragment)).split())


def title_english_from_page(t):
    """The English the title should name, read from the page as drawn: the head's first summary
    item, without a closing qualifier where the page draws one (its brackets in
    `.ordpar-gb`); None where the head shows no gloss line."""
    m = GLOSS_RE.search(t)
    g = GLOSS_P.search(m.group(1)) if m else None
    if not g:
        return None
    first = SEP_SPAN.split(g.group(1))[0].rstrip()
    # an explanation entry is drawn whole in `.ordpar-gexpl`, its qualifier inside it
    if first.startswith(EXPL_OPEN) and first.endswith("</span>"):
        first = first[len(EXPL_OPEN):-len("</span>")].rstrip()
    whole = _plain(first)
    if first.endswith(QCLOSE) and QOPEN in first:
        i = first.rfind(QOPEN)
        before = _plain(first[:i])
        if before and first[:i].endswith(" "):
            return before
    return whole


@unittest.skipUnless(os.path.isfile(os.path.join(OUT, "index.html")),
                     "no built site: %s has no index.html (build the site to run these)" % OUT)
class Built(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        bm = os.path.join(OUT, "bm-en")
        names = [e.name for e in os.scandir(bm) if e.is_dir()]

        def read(name):
            p = os.path.join(bm, name, "index.html")
            if not os.path.isfile(p):
                return name, None
            with open(p, encoding="utf-8") as f:
                return name, builtpage.full(f.read(12000 if name.isdigit() else 200000))
        with ThreadPoolExecutor(8) as ex:
            got = dict(ex.map(read, names, chunksize=512))
        cls.articles = {n: t for n, t in got.items() if n.isdigit() and t is not None}
        cls.forms, cls.words = {}, {}
        for n, t in got.items():
            if n.isdigit() or t is None or "data-ordpar-word=" not in t:
                continue
            (cls.forms if is_form_page(t) else cls.words)[n] = t
        cls.locs = [u for _n, _t, urls in SM.read_files(SM.from_folder(OUT)) for u in urls]
        cls.locset = set(cls.locs)

    @staticmethod
    def title(t):
        m = TITLE_RE.search(t)
        return html.unescape(m.group(1)) if m else None

    def test_a_bru_bro(self):
        self.assertEqual(self.title(self.articles["7663"]),
                         "bru, bro (noun): bridge — Norwegian–English dictionary")

    def test_a2_fra_a_til_aa(self):
        self.assertEqual(self.title(self.articles["100583"]),
                         "fra A til Å: from beginning to end — Norwegian–English dictionary")

    def test_b2_pages_without_a_summary_gloss_name_their_snippet(self):
        path = os.path.join(ROOT, "ordpar", ".build", "build-snippets.json")
        if os.environ.get("ORDPAR_TEST_OUT") or not os.path.isfile(path):
            self.skipTest("no build-snippets.json for this build")
        with open(path, encoding="utf-8") as f:
            snips = json.load(f)
        bad, n, label = [], 0, 0
        for u in self.locs:
            m = re.match(re.escape(SITE) + r"/bm-en/(\d+)/$", u)
            if not m or m.group(1) not in self.articles:
                continue
            t = self.articles[m.group(1)]
            if gloss_line(t) is not None:
                continue
            ttl = self.title(t) or ""
            got = snips.get(m.group(1)) or ["", "nb"]
            text = (got[0] or "").strip()
            if got[1] == "en" and text and text != "only in set phrases":
                n += 1
                want = ": " + D.title_gloss(text) + DICT
                if not ttl.endswith(want) or len(ttl) == len(want):
                    bad.append((m.group(1), ttl, want))
            elif "only in set phrases" in ttl or not ttl.endswith(DICT):
                bad.append((m.group(1), ttl, "no English"))
            else:
                label += 1
        self.assertGreater(n, 5000)
        self.assertEqual(len(bad), 0, "%d pages without a summary gloss: %r" % (len(bad), bad[:10]))

    def test_b_every_glossed_page_in_the_sitemap_has_the_new_title(self):
        bad, n = [], 0
        for u in self.locs:
            m = re.match(re.escape(SITE) + r"/bm-en/(\d+)/$", u)
            if not m or m.group(1) not in self.articles:
                continue
            t = self.articles[m.group(1)]
            line = gloss_line(t)
            if line is None:
                continue
            n += 1
            want = ": " + title_english_from_page(t) + DICT
            ttl = self.title(t) or ""
            if not ttl.endswith(want) or len(ttl) == len(want):
                bad.append((m.group(1), ttl, want))
        self.assertGreater(n, 30000)
        self.assertEqual(len(bad), 0, "%d glossed pages without the new title: %r" % (len(bad), bad[:10]))

    def test_c_og_title_is_the_title(self):
        bad = []
        for n, t in self.articles.items():
            m = OGTITLE_RE.search(t)
            if not m or html.unescape(m.group(1)) != self.title(t):
                bad.append(n)
        self.assertEqual(len(bad), 0, "%d article pages whose og:title is not the title: %r" % (len(bad), bad[:10]))

    def test_d_every_form_page_noindex(self):
        self.assertGreater(len(self.forms), 1500)
        bad = sorted(n for n, t in self.forms.items() if H.ROBOTS_NOINDEX not in head(t))
        self.assertEqual(len(bad), 0, "%d form pages without noindex: %r" % (len(bad), bad[:10]))

    def test_e_no_form_page_in_the_sitemap(self):
        listed = sorted(n for n in self.forms if SITE + W.word_path(n) in self.locset)
        self.assertEqual(len(listed), 0, "%d form pages in the sitemap: %r" % (len(listed), listed[:10]))

    def test_f_every_sitemap_address_exists_and_is_indexed(self):
        bad = []
        for u in self.locs:
            m = re.match(re.escape(SITE) + r"/bm-en/([^/]+)/$", u)
            if m:
                n = unquote(m.group(1))
                t = self.articles.get(n) or self.forms.get(n) or self.words.get(n)
            else:
                p = os.path.join(OUT, u[len(SITE):].strip("/"), "index.html")
                t = builtpage.full(open(p, encoding="utf-8").read()) if os.path.isfile(p) else None
            if t is None or H.ROBOTS_NOINDEX in head(t):
                bad.append(u)
        self.assertEqual(len(bad), 0, "%d sitemap addresses missing or noindex: %r" % (len(bad), bad[:10]))


if __name__ == "__main__":
    unittest.main()
