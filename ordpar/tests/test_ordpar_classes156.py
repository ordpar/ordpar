# -*- coding: utf-8 -*-
"""The savings package's part B (site decisions 156, P1): every class name the site publishes in a
short form, by the one committed map (`ordpar/sitegen/classmap.json`, `ordpar/sitegen/classes.py`),
applied at write time.

Pins, in code:
* **The map**: every short name one or two letters, used once, never a long name; the names kept
  long (`ordpar`, `mini`, the ids, keys and setting values that are also classes, the families
  `theme.js` and `inflection.js` build from a value) mapped by nobody; `ordbok`, `sr-only` and
  `ordpar-main` (also an id, `ids_too`) mapped; the first names as they were first published (a
  name keeps its short form for good); `next_free` gives the next unused name.
* **A page** (`classes.page`): each `class` token renamed, quoted or bare; an id, a `#` link, a
  `data-` value and the text left alone; an inline script and style renamed as a script and a
  sheet; a link to a script or sheet under `/site/` made a link to its short copy (`/site/c/…`)
  with that copy's `?v=`; idempotent; a class in no map, and an id that is a mapped class, fail.
* **A script** (`classes.js`): a whole token inside a string, a template or a regular expression
  renamed; an identifier, `#x`, `data-ordpar-x` and `ordpar-x-` (a part of a longer name) not; a
  literal prefix completed by the code (`'ordpar-row-' + v`) and an id lookup of a mapped class
  fail; a reviewed prefix (`not_classes`) and a kept family pass.
* **A sheet** (`classes.css`): every `.name` of a selector (`a.x`, `html.x .y`, `:not(.x)`)
  renamed; a declaration, a `url(…)`, a string and an `@media` line not; a class in no map fails.
* **The readers**: `builtpage.full` and `classes.long_page` give the long names back;
  `wordpages.patch_article` reads a page in short names.

Pins, on the build (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names; skipped without it), each
failing on a build from before part B (the deploy clone of 2026-12-06, or the build of part A):
every class token of a sample of article, word, form and shell pages short or kept; every
script and sheet a page links is `/site/c/<file>?v=<the first ten hex digits of its SHA-1>`;
`out/site/c/` holds a short copy of every script and sheet of `out/site/`, the long copies stay;
no selector of a short sheet names a mapped long name; `out/site/classmap.json` is the map; the
offline copy holds the short copies and not the long ones.
"""
import glob
import hashlib
import json
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
sys.path.insert(0, ROOT)

from ordpar.sitegen import classes, slim, wordpages  # noqa: E402
sys.path.insert(0, HERE)
import builtpage  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")
C = classes.current()
S = C.map


def hashes(_url):
    return "0123456789"


class TheMap(unittest.TestCase):
    def test_short_names(self):
        shorts = list(S.values())
        self.assertEqual(len(shorts), len(set(shorts)))
        for s in shorts:
            self.assertRegex(s, r"\A[A-Za-z][A-Za-z0-9]?\Z")
            self.assertNotIn(s, S)
            self.assertFalse(C.kept(s))

    def test_kept_long(self):
        for name in ("ordpar", "mini", "nightMode", "ordpar-personal", "ordpar-emph-no", "ordpar-exeye-on",
                     "ordpar-nbo", "ordpar-labels-no",
                     "ordpar-popup", "ordpar-offline", "ordpar-defs-en", "ordpar-exlimit-3", "ordpar-infl--wide",
                     "ordpar-nbo-btn", "ordpar-ety-no", "ordpar-formulas-both", "ordpar-minifetch-page"):
            self.assertTrue(C.kept(name), name)
            self.assertNotIn(name, S)
        for name in ("ordbok", "sr-only", "ordpar-main"):
            self.assertIn(name, S)
        self.assertEqual(C.ids_too, {"ordpar-main"})

    def test_first_names_for_good(self):
        # as first published (2026-12-06): a later build may add names, never move these
        pinned = {"ordpar-l-en": "a", "ordpar-l-nb": "b", "ordpar-visually-hidden": "c", "ordbok-def": "d",
                  "ordbok-xref": "e", "ordbok-xword": "f", "ordbok-sec": "g", "ordpar-card-foot": S.get("ordpar-card-foot")}
        for long_name, short in pinned.items():
            self.assertEqual(S[long_name], short, long_name)
        with open(classes.MAP_PATH, encoding="utf-8") as f:
            data = json.load(f)
        order = [s for _l, s in data["map"]]
        self.assertEqual(order[:52], [classes.short_name(i) for i in range(52)])

    def test_next_free(self):
        nxt = C.next_free(2)
        self.assertEqual(len(nxt), 2)
        for s in nxt:
            self.assertNotIn(s, C.long)
        self.assertEqual(classes.short_name(0), "a")
        self.assertEqual(classes.short_name(52), "aa")
        self.assertEqual(classes.short_name(52 + 62), "ba")


class APage(unittest.TestCase):
    PAGE = ('<!doctype html>\n<html lang=en><head><script src="/site/theme.js?v=aaaaaaaaaa"></script>'
            '<link rel=stylesheet href="/site/ordpar.css?v=bbbbbbbbbb"><style>.ordbok-def{color:red}</style>'
            '<body class=ordpar>\n<main id="ordpar-main" class="ordpar-main ordpar-main--cards">'
            '<a class=ordpar-skip href=#ordpar-main>Skip</a>'
            '<div class="ordbok ordpar-article" data-x="ordbok-def"><span class=ordbok-def>ordbok-def text</span>'
            '<span class=\'sr-only\'>x</span></div>'
            '<script>document.querySelector(".ordbok-def");var ordbokDef = 1;</script>'
            '<script type=application/json id="ordpar-paradigm">["ordbok-def"]</script>'
            '<script src="/site/mini.js" defer></script></main>\n')

    def test_renamed(self):
        got = classes.page(self.PAGE, hashes)
        self.assertIn("<body class=ordpar>", got)
        self.assertIn('class="%s %s"' % (S["ordpar-main"], S["ordpar-main--cards"]), got)
        self.assertIn('id="ordpar-main"', got)
        self.assertIn("href=#ordpar-main", got)
        self.assertIn('<div class="%s %s" data-x="ordbok-def">' % (S["ordbok"], S["ordpar-article"]), got)
        self.assertIn("<span class=%s>ordbok-def text</span>" % S["ordbok-def"], got)
        self.assertIn("<span class='%s'>" % S["sr-only"], got)
        self.assertIn('<style>.%s{color:red}</style>' % S["ordbok-def"], got)
        self.assertIn('document.querySelector(".%s");var ordbokDef = 1;' % S["ordbok-def"], got)
        self.assertIn('["ordbok-def"]</script>', got)            # a JSON island is data
        self.assertIn('<script src="/site/c/theme.js?v=0123456789">', got)
        self.assertIn('href="/site/c/ordpar.css?v=0123456789"', got)
        self.assertIn('<script src="/site/c/mini.js" defer>', got)

    def test_idempotent(self):
        once = classes.page(self.PAGE, hashes)
        self.assertEqual(classes.page(once, hashes), once)

    def test_long_again(self):
        once = classes.page(self.PAGE, hashes)
        back = classes.long_page(once)
        self.assertIn('class="ordpar-main ordpar-main--cards"', back)
        self.assertIn("<span class=ordbok-def>", back)
        full = builtpage.full(once)
        self.assertIn('<span class="ordbok-def">ordbok-def text</span>', full)
        self.assertIn('<script src="/site/theme.js?v=0123456789"></script>', full)

    def test_unknown_class_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.page('<p class="ordpar-no-such-class">x</p>', hashes)

    def test_mapped_id_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.page('<p id="ordbok-def">x</p>', hashes)


class AScript(unittest.TestCase):
    def test_literals(self):
        src = ("var ordbok = 1; el.classList.add('ordpar-open'); q('.ordbok-def, a.ordbok-xword');\n"
               "var h = `<span class=\"ordpar-l-en\">${x}</span>`; var r = /<footer class=\"?ordpar-card-foot\"?>/;\n"
               "a.setAttribute('data-ordpar-eyecue', ''); location.hash = '#ordbok-def'; var k = 'mini';\n")
        got = classes.js(src)
        self.assertIn("var ordbok = 1;", got)
        self.assertIn("classList.add('%s')" % S["ordpar-open"], got)
        self.assertIn("q('.%s, a.%s')" % (S["ordbok-def"], S["ordbok-xword"]), got)
        self.assertIn('`<span class="%s">${x}</span>`' % S["ordpar-l-en"], got)
        self.assertIn('/<footer class="?%s"?>/' % S["ordpar-card-foot"], got)
        self.assertIn("'data-ordpar-eyecue'", got)
        self.assertIn("'#ordbok-def'", got)
        self.assertIn("var k = 'mini';", got)

    def test_assembled_name_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.js("el.className = 'ordpar-row-' + kind;")
        classes.js("li.id = 'ordpar-option-' + i;")            # an id
        classes.js("c.add('ordpar-defs-' + v);")                # a family kept long
        classes.js("return 'ordpar-' + date + '.txt';")          # reviewed: not a class

    def test_pattern_over_names_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.js("if (/^ordpar-(row|level)/.test(c)) r.push(c);")
        # the page script's signature of the settings' <html> classes: every family it names kept long
        classes.js("if(/^ordpar-(exeye|defs-|examples|nbo|formulas|ety|subsen|layout|exlimit|exmore|emph|labels)/.test(C[i]))r.push(C[i]);")

    def test_id_lookup_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.js("document.getElementById('ordbok-def');")
        got = classes.js("document.getElementById('ordpar-main'); q('.ordpar-main');")    # ids_too
        self.assertEqual(got, "document.getElementById('ordpar-main'); q('.%s');" % S["ordpar-main"])

    def test_unknown_class_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.js("el.classList.add('ordpar-no-such-class');")
        classes.js("el.classList.add('ordpar-no-such-class');", strict=False)

    def test_links(self):
        got = classes.js("var u = '/site/offline.js?v=abcdef0123', s = '/site/strings/', "
                         "m = '/site/classmap.json';", hashes)
        self.assertIn("'/site/c/offline.js?v=0123456789'", got)
        self.assertIn("'/site/strings/'", got)
        self.assertIn("'/site/classmap.json'", got)               # not a script: stays


class ASheet(unittest.TestCase):
    def test_selectors(self):
        src = ("html.ordpar-js .ordbok-def,a.ordbok-xword:not(.ordpar-open)>span{color:red;"
               "background:url(/site/icons/x.svg)}\n@media (min-width:40.5em){.ordbok-sec{margin:.5em}}\n"
               ".nightMode .ordbok-def::before{content:\".ordbok-def\"}\n@keyframes x{from{opacity:0}to{opacity:1}}\n"
               "[class*=\"ordpar-exlimit-\"] .ordbok-def{display:none}")
        got = classes.css(src)
        self.assertIn("html.%s .%s,a.%s:not(.%s)>span{color:red;background:url(/site/icons/x.svg)}"
                      % (S["ordpar-js"], S["ordbok-def"], S["ordbok-xword"], S["ordpar-open"]), got)
        self.assertIn("@media (min-width:40.5em){.%s{margin:.5em}}" % S["ordbok-sec"], got)
        self.assertIn('.nightMode .%s::before{content:".ordbok-def"}' % S["ordbok-def"], got)
        self.assertIn("@keyframes x{from{opacity:0}to{opacity:1}}", got)
        self.assertIn('[class*="ordpar-exlimit-"] .%s' % S["ordbok-def"], got)

    def test_unknown_fails(self):
        with self.assertRaises(classes.ClassMapError):
            classes.css(".ordpar-no-such-class{color:red}")


class TheReaders(unittest.TestCase):
    def test_patch_article_short(self):
        page = ('<!doctype html>\n<html lang=en><head><link rel=canonical href=https://ordpar.no/bm-en/9/>'
                '<meta property="og:url" content="https://ordpar.no/bm-en/9/"><body class=ordpar>\n'
                '<p class=ordpar-viewline><span class="ordpar-section-title ordpar-dict-title">Article view</span>'
                '<a href="/bm-en/#q=hus">2 more entries for hus</a></p>\n')
        short = classes.page(slim.pack(page), hashes)
        self.assertIn("<p class=%s>" % S["ordpar-viewline"], short)
        got = wordpages.patch_article(short, 9, "/bm-en/9/", lambda fq: fq == "hus")
        self.assertIsNotNone(got)
        self.assertIn('href=/bm-en/hus/>2 more', got)

    def test_no_nested_nosnippet_in_a_short_mini(self):
        page = ('<div data-nosnippet><span class="%s"><span data-nosnippet>x</span></span></div>'
                % S["ordbok-xmini"])
        self.assertEqual(slim.drop_nested_nosnippet(page), page)


def built(*p):
    return os.path.join(OUT, *p)


SKIP_BUILD = None if os.path.isdir(built("bm-en")) else "no build at %s" % OUT


def sample_pages(n=150, seed=156):
    pages = [built("index.html"), built("bm-en", "index.html"), built("404.html")]
    for sub in ("about", "help", "settings", "favourites", "history", "privacy", "changes", "more"):
        if os.path.exists(built(sub, "index.html")):
            pages.append(built(sub, "index.html"))
    names = os.listdir(built("bm-en"))
    rnd = random.Random(seed)
    arts = [n for n in names if n.isdigit()]
    words = [n for n in names if not n.isdigit() and os.path.exists(built("bm-en", n, "index.html"))]
    for n in rnd.sample(arts, min(n, len(arts))) + rnd.sample(words, min(n // 3, len(words))) + ["24627", "21740"]:
        pages.append(built("bm-en", n, "index.html"))
    return pages


_LINK = re.compile(r"""\s(?:src|href)=(?:"([^"]*)"|([^\s>"']+))""")


@unittest.skipIf(SKIP_BUILD, SKIP_BUILD or "")
class TheBuild(unittest.TestCase):
    def test_pages_short(self):
        for p in sample_pages():
            with open(p, encoding="utf-8") as f:
                t = f.read()
            for tok in classes.class_tokens(t):
                self.assertTrue(tok in C.long or C.kept(tok), "%s: class %r" % (p, tok))

    def test_pages_link_short_copies(self):
        seen = 0
        for p in sample_pages(40):
            with open(p, encoding="utf-8") as f:
                t = f.read()
            for m in _LINK.finditer(t):
                v = m.group(1) or m.group(2)
                if not re.match(r"/site/.*\.(?:js|css)(?:\?|$)", v):
                    continue
                seen += 1
                mm = re.match(r"/site/c/([\w./-]+\.(?:js|css))\?v=([0-9a-f]{10})\Z", v)
                self.assertTrue(mm, "%s links %s" % (p, v))
                with open(built("site", "c", mm.group(1)), "rb") as f:
                    self.assertEqual(hashlib.sha1(f.read()).hexdigest()[:10], mm.group(2), v)
        self.assertGreater(seen, 40)

    def test_short_copies(self):
        longs = [os.path.relpath(f, built("site")).replace(os.sep, "/")
                 for f in glob.glob(built("site", "**", "*.*"), recursive=True)
                 if f.endswith((".js", ".css")) and not os.path.relpath(f, built("site")).startswith("c" + os.sep)]
        self.assertGreater(len(longs), 15)
        for rel in longs:
            self.assertTrue(os.path.exists(built("site", "c", rel)), rel)
        with open(built("site", "c", "ordpar.css"), encoding="utf-8") as f:
            sheet = f.read()
        mapped = classes.css_classes(sheet) & set(S)
        self.assertEqual(mapped, set(), "a short sheet names long classes")
        with open(built("site", "ordpar.css"), encoding="utf-8") as f:
            self.assertIn(".ordbok-def", f.read())                # the long copy stays as it was
        with open(built("site", "c", "ordpar.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn("var FOOT_CLASS = '%s';" % S["ordpar-card-foot"], js)
        self.assertNotIn("'ordpar-card-foot'", js)

    def test_published_map(self):
        with open(built("site", "classmap.json"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["map"], S)
        self.assertEqual(data["ids_too"], sorted(C.ids_too))

    def test_offline_copy(self):
        p = built("offline", "manifest.json")
        if not os.path.exists(p):
            self.skipTest("no offline copy built")
        with open(p, encoding="utf-8") as f:
            files = json.load(f)["files"]
        self.assertIn("/site/c/ordpar.js", files)
        self.assertNotIn("/site/ordpar.js", files)
        self.assertIn("/site/classmap.json", files)


if __name__ == "__main__":
    unittest.main()
