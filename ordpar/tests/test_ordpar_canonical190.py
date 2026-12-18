"""Site decisions 190 (Robin, 2026-11-17): the article pages are search engines' main version.

Amends decisions 117's canonical. Two parts:

* **unit** (`build_index.write_word_pages` over a small fixture in a temporary folder): a word
  page whose word has ONE article (*hus*) has that article's page `/bm-en/<id>/` as its
  canonical and `og:url`; so do both spellings of a one-article word (*bru*, *bro*); a word page
  with SEVERAL articles (*så*) and a form page (*tær*) keep their own; every article page looked
  at is patched to its own canonical, also one an earlier build had sent to its word page; the
  sitemap lists the site pages and every translated article, no word page and (since site
  decisions 214, which amended 190's sitemap) no form page.
  The fixture's plan also carries decisions 117's `canonical` / `article_canonical` maps (as
  `page_plan` made them before 190), so that the same fixture runs on the code before the change
  and shows it failing; the code after 190 does not read them.
* **built** (over `ordpar/out/`, or `ORDPAR_TEST_OUT`; skipped when its `index.html` is absent):
  every article page `out/bm-en/<digits>/` without `noindex` is its own canonical (and `og:url`)
  and is in `out/sitemap.xml`; no word page (a page carrying `data-ordpar-word=` that is not a
  form page) is in the sitemap; every one-article word page's canonical is an existing, indexed
  article page that is its own canonical; a several-article word page and a form page are their
  own canonical; no form page is in the sitemap (214; until then every one); every sitemap
  address is a built page with
  no `noindex` that is its own canonical; every canonical target exists. A full pass, not a
  sample: the first 6,000 bytes of every page, read in eight threads (about 20 seconds).
"""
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
sys.path.insert(0, ROOT)

from ordpar import build_index as BI  # noqa: E402
from ordpar.sitegen import wordpages as W  # noqa: E402
from ordpar.sitegen import head as H  # noqa: E402
from ordpar.sitegen import sitemap as SM  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
SITE = "https://ordpar.no"
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]*)">')
OGURL_RE = re.compile(r'<meta property="og:url" content="([^"]*)">')


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def head(t):
    return t[:t.find("</head>")] if "</head>" in t else t


def canon(t):
    m = CANON_RE.search(head(t))
    return m.group(1) if m else None


def ogurl(t):
    m = OGURL_RE.search(head(t))
    return m.group(1) if m else None


def is_form_page(t):
    """A form page: inflected-form rows and no headword rows (test_ordpar_wordpages117 `kind`)."""
    return 'class="ordpar-row"' not in t and "ordpar-inflected" in t


# --- the unit: write_word_pages over a fixture ---------------------------------------------

def _article(aid, word, canonical_path=None, noindex=False):
    c = SITE + (canonical_path or "/bm-en/%d/" % aid)
    return ('<!doctype html>\n<html lang="en">\n<head>\n<title>%s (noun) — Norwegian–English dictionary</title>\n'
            '<link rel="canonical" href="%s">\n<meta name="description" content="%s: a gloss.">\n'
            '%s<meta property="og:url" content="%s">\n</head>\n<body>'
            '<p class="ordpar-viewline"><a href="/">Home</a><a href="/bm-en/#q=%s">1 more entry for %s</a></p>'
            '</body></html>\n' % (word, c, word, H.ROBOTS_NOINDEX + "\n" if noindex else "", c, word, word))


def _a(aid, word, translated=True):
    return {"id": aid, "hw": word, "pos": "NOUN", "translated": translated}


class Unit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ordpar-190-")
        out = cls.out = os.path.join(cls.tmp, "out")
        bm = os.path.join(out, "bm-en")
        pages = {
            1: _article(1, "hus", "/bm-en/hus/"),     # sent to its word page by a 117-era build
            2: _article(2, "bru", "/bm-en/bru/"),
            3: _article(3, "så"), 4: _article(4, "så"),
            5: _article(5, "tå"),
            6: _article(6, "sås", noindex=True),      # untranslated: not in the sitemap
        }
        for aid, t in pages.items():
            os.makedirs(os.path.join(bm, str(aid)))
            with open(os.path.join(bm, str(aid), "index.html"), "w", encoding="utf-8", newline="\n") as f:
                f.write(t)
        os.makedirs(os.path.join(out, "site"))
        for n in ("theme.js", "ordpar.css", "ordpar.js"):         # the assets' hashes
            with open(os.path.join(out, "site", n), "w", encoding="utf-8") as f:
                f.write("/* %s */" % n)
        # a word page an earlier build left, which the plan no longer has
        os.makedirs(os.path.join(bm, "gammel"))
        with open(os.path.join(bm, "gammel", "index.html"), "w", encoding="utf-8") as f:
            f.write('<main data-ordpar-word="gammel"></main>')
        cls.sitemap_articles = os.path.join(cls.tmp, "sitemap-articles.json")
        with open(cls.sitemap_articles, "w", encoding="utf-8") as f:
            json.dump([1, 2, 3, 4, 5], f)
        hus, bru = _a(1, "hus"), _a(2, "bru")
        sa3, sa4, ta = _a(3, "så"), _a(4, "så"), _a(5, "tå")
        ta_row = dict(ta, label="plural indefinite", label_nb="ubestemt form flertall", keys=frozenset())
        plan = {
            "words": {"hus": {"form": "hus", "arts": [hus], "count": 1, "rows": []},
                      "bru": {"form": "bru", "arts": [bru], "count": 1, "rows": []},
                      "bro": {"form": "bro", "arts": [bru], "count": 1, "rows": []},
                      "så": {"form": "så", "arts": [sa3, sa4], "count": 2, "rows": []}},
            "forms": {"tær": {"form": "tær", "arts": [], "count": 1, "rows": [("tær", [ta_row])], "freq": 500}},
            # decisions 117's maps, as page_plan made them before 190 (the code after 190 ignores them)
            "canonical": {"hus": "hus", "bru": "bru", "bro": "bru", "så": "så", "tær": "tær"},
            "article_canonical": {1: "hus", 2: "bru"},
        }
        saved = BI.SITEMAP_ARTICLES_PATH
        BI.SITEMAP_ARTICLES_PATH = cls.sitemap_articles
        try:
            cls.got = BI.write_word_pages(out, plan, {}, headwords_of={6: ["sås"]})
        finally:
            BI.SITEMAP_ARTICLES_PATH = saved
        # site decisions 156: through the sitemap index
        cls.locs = SM.read_locs(SM.from_folder(out))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def page(self, path):
        with open(os.path.join(self.out, unquote(path).strip("/"), "index.html"), encoding="utf-8") as f:
            return builtpage.full(f.read())          # written packed (site decisions 156)

    def test_a_one_article_word_page_points_to_the_article(self):
        t = self.page("/bm-en/hus/")
        self.assertEqual(canon(t), SITE + "/bm-en/1/")
        self.assertEqual(ogurl(t), SITE + "/bm-en/1/")
        self.assertNotIn(H.ROBOTS_NOINDEX, head(t))
        self.assertIn("<title>hus (noun) — Norwegian–English dictionary</title>", t)   # unchanged

    def test_b_both_spellings_point_to_the_article(self):
        for w in ("bru", "bro"):
            self.assertEqual(canon(self.page("/bm-en/%s/" % w)), SITE + "/bm-en/2/", w)

    def test_c_several_and_form_pages_keep_their_own(self):
        self.assertEqual(canon(self.page(W.word_path("så"))), SITE + W.word_path("så"))
        self.assertEqual(canon(self.page(W.word_path("tær"))), SITE + W.word_path("tær"))

    def test_d_every_article_page_its_own_canonical(self):
        for aid in (1, 2, 3, 4, 5, 6):
            t = self.page("/bm-en/%d/" % aid)
            self.assertEqual(canon(t), SITE + "/bm-en/%d/" % aid, aid)
            self.assertEqual(ogurl(t), SITE + "/bm-en/%d/" % aid, aid)
        # the "N more entries" link still goes to the word's page
        self.assertIn('<a href="/bm-en/hus/">1 more entry', self.page("/bm-en/1/"))

    def test_e_sitemap(self):
        self.assertEqual(len(self.locs), len(set(self.locs)))
        for aid in (1, 2, 3, 4, 5):
            self.assertIn(SITE + "/bm-en/%d/" % aid, self.locs)
        self.assertNotIn(SITE + "/bm-en/6/", self.locs)
        self.assertNotIn(SITE + W.word_path("tær"), self.locs)    # site decisions 214: no form page
        for w in ("hus", "bru", "bro", "så"):
            self.assertNotIn(SITE + W.word_path(w), self.locs, w)
        self.assertEqual(self.locs[:len(W.INDEXED_OTHER)], [SITE + p for p in W.INDEXED_OTHER])
        self.assertEqual(len(self.locs), len(W.INDEXED_OTHER) + 5)
        self.assertEqual(self.got["sitemap_word_pages"], 0)
        self.assertEqual(self.got["sitemap_articles"], 5)
        self.assertFalse(os.path.exists(os.path.join(self.out, "bm-en", "gammel")))


# --- the built site ------------------------------------------------------------------------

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
                # written packed (site decisions 156): read in full
                return name, builtpage.full(f.read(6000 if name.isdigit() else 200000))
        with ThreadPoolExecutor(8) as ex:
            got = dict(ex.map(read, names, chunksize=512))
        cls.articles = {n: t for n, t in got.items() if n.isdigit() and t is not None}
        cls.words, cls.forms = {}, {}
        for n, t in got.items():
            if n.isdigit() or t is None or "data-ordpar-word=" not in t:
                continue
            (cls.forms if is_form_page(t) else cls.words)[n] = t
        # site decisions 156: through the sitemap index, file by file
        cls.files = SM.read_files(SM.from_folder(OUT))
        cls.locs = [u for _n, _t, urls in cls.files for u in urls]
        cls.locset = set(cls.locs)

    def url(self, name):
        return SITE + W.word_path(name) if not name.isdigit() else "%s/bm-en/%s/" % (SITE, name)

    def test_a_every_indexed_article_its_own_canonical_and_listed(self):
        self.assertGreater(len(self.articles), 20000)
        bad, unlisted = [], []
        for n, t in self.articles.items():
            if H.ROBOTS_NOINDEX in head(t):
                continue
            me = self.url(n)
            if canon(t) != me or ogurl(t) != me:
                bad.append((n, canon(t)))
            if me not in self.locset:
                unlisted.append(n)
        self.assertEqual(len(bad), 0, "%d article pages not their own canonical: %r" % (len(bad), bad[:10]))
        self.assertEqual(len(unlisted), 0, "%d indexed article pages not in the sitemap: %r" % (len(unlisted), unlisted[:10]))

    def test_b_no_word_page_in_the_sitemap(self):
        self.assertGreater(len(self.words), 20000)
        listed = [n for n in self.words if self.url(n) in self.locset]
        self.assertEqual(len(listed), 0, "%d word pages in the sitemap: %r" % (len(listed), sorted(listed)[:10]))

    def test_c_one_article_word_pages_point_to_their_article(self):
        bad = []
        for n, t in self.words.items():
            ids = re.findall(r'<div class="ordpar-row" data-id="(\d+)"', t)
            c = canon(t)
            if len(ids) == 1:
                a = self.articles.get(ids[0])
                if c != "%s/bm-en/%s/" % (SITE, ids[0]) or a is None or canon(a) != c \
                        or H.ROBOTS_NOINDEX in head(a) or ogurl(t) != c:
                    bad.append((n, c))
            elif c != self.url(n):
                bad.append((n, c, "several, not its own"))
        self.assertEqual(len(bad), 0, "%d word pages: %r" % (len(bad), bad[:10]))

    def test_d_form_pages_their_own_and_unlisted(self):
        # site decisions 214: no form page in the sitemap (from 117 to 214 every one listed)
        self.assertGreater(len(self.forms), 1500)
        bad = [n for n, t in self.forms.items() if canon(t) != self.url(n) or self.url(n) in self.locset]
        self.assertEqual(len(bad), 0, "%d form pages: %r" % (len(bad), sorted(bad)[:10]))

    def test_e_every_canonical_target_exists(self):
        bad = []
        for group in (self.articles, self.words, self.forms):
            for n, t in group.items():
                c = canon(t)
                if not c or not c.startswith(SITE + "/bm-en/"):
                    bad.append((n, c))
                    continue
                target = unquote(c[len(SITE + "/bm-en/"):].rstrip("/"))
                if target not in self.articles and target not in self.words and target not in self.forms:
                    bad.append((n, c))
        self.assertEqual(len(bad), 0, "%d canonicals name a missing page: %r" % (len(bad), bad[:10]))

    def test_f_every_sitemap_address_an_indexed_canonical_page(self):
        self.assertEqual(len(self.locs), len(self.locset))
        for name, _t, urls in self.files:        # site decisions 156: the limit is per file
            self.assertLessEqual(len(urls), BI.SITEMAP_MAX, name)
        bad = []
        for u in self.locs:
            m = re.match(re.escape(SITE) + r"/bm-en/([^/]+)/$", u)
            if not m:
                continue
            n = unquote(m.group(1))
            t = self.articles.get(n) or self.forms.get(n) or self.words.get(n)
            if t is None or canon(t) != u or H.ROBOTS_NOINDEX in head(t):
                bad.append(u)
        self.assertEqual(len(bad), 0, "%d sitemap addresses not an indexed page that is its own canonical: %r"
                         % (len(bad), bad[:10]))


if __name__ == "__main__":
    unittest.main()
