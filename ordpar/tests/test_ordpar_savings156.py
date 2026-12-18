# -*- coding: utf-8 -*-
"""The savings package's part A (site decisions 156): the bytes a page can lose with nothing a
reader, a search engine or a link preview gets changing — `ordpar/sitegen/slim.py` `pack`, applied
by the builds at write time — and the audio's marks by structure and names in order
(`ordpar/sitegen/audio.py` `mark_ordered`, `write_ordered`).

Pins, in code:
* **P2, the quotes**: a value HTML reads the same unquoted loses its quotes; one with a space, a
  quote, `=` (the `?v=` tokens), `<`, `>` or a backtick, an empty one and one before `/>` keeps
  them; every `og:` and `twitter:` tag and the meta description stay exactly as written (Signal's
  parser needs the double quotes); the attributes and tags the scripts read from a fetched page as
  text (`KEEP_QUOTED_ATTRS`, `KEEP_QUOTED_TAGS`) stay quoted; nothing inside `<script>` changes.
* **P3, P4, P5**: the head's line breaks, the optional `</head>`, `</body>`, `</html>`, an input's
  `type="text"` and a form's `method="get"`.
* **N1**: `data-nosnippet` dropped inside a `span`, `div` or `section` that has it, kept on the
  outer one and on anything outside; a page whose tags do not nest is left as it is.
* **The same page**: the start tags with their attributes, the text and the comments, read by
  Python's HTML tokenizer, are the same before and after `pack` (white space in the head aside);
  `pack` is idempotent.
* **P6, P7** on a synthetic page: no mark where a text has a clip, `data-n` where it has none,
  `data-a="10"` on a line one of whose two segments has one; the values in the elements' order,
  a line's segments in turn, then the tables' keys; the text-keyed entry exactly `mark`'s; the
  segments split as `audio.js` splits them (a `;<br>` inside a peek is not a split);
  `write_ordered` writes `audio/o/<k>.<hash>.json` (named by its content since the files Worker,
  `test_ordpar_files156.py` pins the rest).
* **The readers**: `wordpages.patch_article` reads and writes a packed page; `lookup.js`
  `scopeArticle` takes `id`, `for`, `data-*` and `href` quoted or not.

Pins, on the build (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names; skipped without it), each
failing on a build from before the package (the deploy clone of 2026-12-06): article, word, form
and shell pages carry no `class="x"` of one token, no `</head>`/`</body>`/`</html>`, no line
break between head elements, no `type="text"`, no `method="get"`, no nested `data-nosnippet` in a
level box, no bare `data-a`; their preview tags all double-quoted; `out/audio/o/` holds the names
in order, and for a sample of pages the values at each place are the clips the text-keyed files
give the same texts (re-marked from the built page).
"""
import html.parser
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
sys.path.insert(0, ROOT)

from ordpar.sitegen import audio, slim, wordpages  # noqa: E402
sys.path.insert(0, HERE)
import builtpage  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")
NAMES_FILE = os.environ.get("ORDPAR_TEST_AUDIO_NAMES") or os.path.join(ROOT, ".cache", "ordpar-audio-names.tsv")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class Tokens(html.parser.HTMLParser):
    """What a parser reads from a page, end tags and the head's white space aside: start tags
    with their attributes (as a dict), text, comments."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.in_head = [], False

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        if tag == "body":
            self.in_head = False
        self.out.append(("<", tag, tuple(sorted((k, v if v is not None else "") for k, v in attrs))))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        pass                    # the head's white space runs to `<body>` (the tree builder's rule)

    def handle_data(self, data):
        if self.in_head and not data.strip():
            return
        if self.out and self.out[-1][0] == "t":
            self.out[-1] = ("t", self.out[-1][1] + data)
        else:
            self.out.append(("t", data))

    def handle_comment(self, data):
        self.out.append(("!", data))


def tokens(page):
    t = Tokens()
    t.feed(page)
    t.close()
    # the white space the parser puts in the body either way (after `</body>`), at the very end
    if t.out and t.out[-1][0] == "t" and not t.out[-1][1].strip():
        t.out.pop()
    return t.out


PAGE = """<!doctype html>
<html lang="en" data-article-id="5" data-snip="hus" data-lemma="hus">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>hus (noun) — Norwegian–English dictionary</title>
<link rel="canonical" href="https://ordpar.no/bm-en/5/">
<meta name="description" content="hus: house">
<meta name="robots" content="noindex">
<meta property="og:type" content="website">
<meta property="og:url" content="https://ordpar.no/bm-en/5/">
<meta name="twitter:card" content="summary_large_image">
<script src="/site/theme.js?v=d5a4baff67"></script>
<link rel="stylesheet" href="/site/ordpar.css?v=a331410c77">
</head>
<body class="ordpar">
<form class="ordpar-search" role="search" action="/bm-en/" method="get">
<label class="ordpar-visually-hidden" for="ordpar-q">Search</label>
<input id="ordpar-q" type="text" lang="nb" placeholder="Search a word">
</form>
<main id="ordpar-main" class="ordpar-main ordpar-main--cards" tabindex="-1">
<p class="ordpar-viewline"><a href="/bm-en/hus/"><span class="ordpar-l-en">2 more</span><span class="ordpar-l-nb" lang="nb" data-nosnippet>2 til</span></a></p>
<article class="ordpar-card ordpar-entry">
<div class="ordbok ordpar-article" lang="en">
<h1 class="ordpar-hw" lang="nb"><span class="ordbok-lemma">hus</span><span class="ordpar-level" data-level="A1" lang="en" data-nosnippet><span class="ordpar-level-txt" aria-hidden="true" title="A1 · beginner">A1</span><span class="sr-only" data-nosnippet>, level A1</span></span></h1>
<section class="ordbok-inline"><h3 lang="en">Etymology</h3><span class="ordbok-def" lang="nb" data-nosnippet>bygning<span class="ordbok-xpeek" data-nosnippet>a building</span></span></section>
<svg viewBox="0 0 24 24"><path d="M3 9h4" fill="currentColor"/></svg>
<script type="application/json" id="ordpar-paradigm">[["hus",["s1","hus"]]]</script>
<script>var x = '<a class="b">';</script>
<a href="/bm-en/5/#def1" data-x="">x</a>
</div>
<footer class="ordpar-card-foot"></footer>
<p class="ordpar-caption">Norwegian only</p>
</article>
</main>
<script src="/site/ordpar.js?v=bf2dde9839" defer></script>
</body>
</html>
"""


class Pack(unittest.TestCase):
    def setUp(self):
        self.p = slim.pack(PAGE)

    def test_quotes(self):
        p = self.p
        for got in ('<body class=ordpar>', 'class=ordbok-lemma', 'tabindex=-1', 'href=/bm-en/hus/',
                    '<link rel=canonical href=https://ordpar.no/bm-en/5/>',
                    '<meta name=robots content=noindex>', 'lang=nb', 'role=search action=/bm-en/'):
            self.assertIn(got, p)
        # a space, `=`, an empty value, a value before `/>`
        for kept in ('class="ordpar-main ordpar-main--cards"', 'src="/site/theme.js?v=d5a4baff67"',
                     'href="/site/ordpar.css?v=a331410c77"', 'data-x=""', 'fill="currentColor"/>',
                     'content="width=device-width, initial-scale=1"', 'placeholder="Search a word"'):
            self.assertIn(kept, p)

    def test_preview_and_description_tags_exactly(self):
        for line in PAGE.splitlines():
            if line.startswith(("<meta property=", '<meta name="twitter:', '<meta name="description"')):
                self.assertIn(line, self.p)

    def test_what_the_scripts_read_as_text(self):
        for kept in ('id="ordpar-main"', 'for="ordpar-q"', 'id="ordpar-paradigm"', 'data-snip="hus"',
                     '<h3 lang="en">', '<div class="ordbok ordpar-article"'):
            self.assertIn(kept, self.p)
        # the tags found by a class are bare since part B (its class names short: no script from
        # before could read a new page whatever the quotes; today's read both forms)
        for bare in ('<footer class=ordpar-card-foot>', '<p class=ordpar-caption>', '<h1 class=ordpar-hw lang=nb>'):
            self.assertIn(bare, self.p)
        self.assertIn("var x = '<a class=\"b\">';", self.p)       # a script's text untouched
        self.assertIn('type=application/json', self.p)

    def test_head_end_tags_defaults(self):
        p = self.p
        head = p[p.index("<head>"):p.index("<body")]
        self.assertNotIn("\n<", head.replace("<head>\n", "<head>"))
        for t in ("</head>", "</body>", "</html>"):
            self.assertNotIn(t, p)
        self.assertNotIn("type=text", p)
        self.assertNotIn('type="text"', p)
        self.assertNotIn("method=", p)
        self.assertIn("</article>\n</main>", p)

    def test_nested_nosnippet(self):
        p = self.p
        self.assertIn("<span class=sr-only>, level A1</span>", p)
        self.assertIn("<span class=ordbok-xpeek>a building</span>", p)
        self.assertIn("data-level=A1 lang=en data-nosnippet>", p)
        self.assertIn('<span class=ordpar-l-nb lang=nb data-nosnippet>', p)
        self.assertIn('<span class=ordbok-def lang=nb data-nosnippet>', p)
        bad = "<div><p><div data-nosnippet><span data-nosnippet>x</span></div></p></div>"
        self.assertEqual(slim.drop_nested_nosnippet(bad), bad)      # a p closed by a div: left alone
        ok = "<p data-nosnippet><span data-nosnippet>x</span></p>"
        self.assertEqual(slim.drop_nested_nosnippet(ok), ok)        # a p is not a host Google reads

    def test_same_page_to_a_parser(self):
        want = tokens(PAGE)
        got = tokens(self.p)
        # N1 and P5 take attributes away on purpose: put them back for the comparison
        fixed = []
        for t in got:
            if t[0] == "<":
                d = dict(t[2])
                if t[1] == "span" and d.get("class") in ("sr-only", "ordbok-xpeek"):
                    d["data-nosnippet"] = ""
                if t[1] == "input":
                    d["type"] = "text"
                if t[1] == "form":
                    d["method"] = "get"
                t = ("<", t[1], tuple(sorted(d.items())))
            fixed.append(t)
        self.assertEqual(want, fixed)

    def test_idempotent(self):
        self.assertEqual(slim.pack(self.p), self.p)


class Readers(unittest.TestCase):
    def test_patch_article_reads_and_writes_packed(self):
        p = slim.pack(PAGE.replace('<a href="/bm-en/hus/">', '<a href="/bm-en/#q=hus">'))
        new = wordpages.patch_article(p, 5, "/bm-en/5/", lambda fq: fq == "hus")
        self.assertIsNotNone(new)
        self.assertIn("<a href=/bm-en/hus/>", new)
        self.assertIn("<link rel=canonical href=https://ordpar.no/bm-en/5/>", new)
        self.assertIn('<meta property="og:url" content="https://ordpar.no/bm-en/5/">', new)
        self.assertIsNone(wordpages.patch_article(new, 5, "/bm-en/5/", lambda fq: fq == "hus"))
        back = wordpages.patch_article(new, 5, "/bm-en/5/", lambda fq: False)
        self.assertIn('<a href="/bm-en/#q=hus">', back)

    def test_scope_article_takes_both(self):
        src = read(ORDPAR, "site", "lookup.js")
        self.assertIn("(id|for|data-for|data-paradigm)=(?:\"([^\"]*)\"|([^\\s\"'=<>`]+))", src)
        self.assertIn("href=(?:\"([^\"]*)\"|([^\\s\"'=<>`]+))", src)
        exe = shutil.which("bun") or shutil.which("node")
        if not exe:
            self.skipTest("no bun or node")
        i = src.index("  function scopeArticle(html, id, level) {")
        j = src.index("\n  }\n", i) + 4
        code = src[i:j] + """
var a = scopeArticle('<div><span id=def1 for=x>a</span><a href=/bm-en/7/#def1>s</a><a href="/bm-en/7/#def2">t</a><div data-paradigm=ordpar-paradigm></div></div>', 7, 3);
console.log(JSON.stringify(a));
"""
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "t.js")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(code)
            out = json.loads(subprocess.run([exe, f], capture_output=True, text=True, encoding="utf-8").stdout)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        for want in ('id="r7-def1"', 'for="r7-x"', 'href="#r7-def1"', 'href="#r7-def2"',
                     'data-paradigm="r7-ordpar-paradigm"'):
            self.assertIn(want, out)


H = {"hus": "0f0ec0761c965550", "a": "1111111111111111", "b": "2222222222222222",
     "c": "3333333333333333", "et": "6666666666666666"}
NAMES_TSV = "\n".join([
    audio.HEADER_V2 + " · test",
    "hus\t-\t*\t%s\t-" % H["hus"],
    "bygning\t-\t*\t%s\t%s" % (H["a"], H["b"]),
    "bo i et hus\t-\t*\t%s\t-" % H["c"],
    "et hus\t-\t*\t%s\t-" % H["et"],
    "fullt hus\t-\t*\t%s\t-" % H["b"],
    "andre\t-\t*\t%s\t-" % H["a"],
]) + "\n"

APAGE = (
    '<html><body><div class="ordbok ordpar-article" lang="en">\n'
    '<div class="ordbok-head"><h1 class="ordpar-hw" lang="nb"><span class="ordbok-lemma">hus</span></h1></div>\n'
    '<ol class="ordbok-senses"><li id="def1">\n'
    '<span class="ordpar-pair"><span class="ordbok-def" lang="nb"><span class="ordbok-xref">'
    '<a class="ordbok-xword" href="/bm-en/9/">bygning</a><span class="ordbok-xpeek" lang="en" data-nosnippet>'
    'a building;<br>x</span></span>;<br>ukjent tekst</span>\n'
    '<span class="ordbok-def">a building;<br>unknown</span></span>\n'
    '<span class="ordbok-def" lang="nb">andre;<br>tredje</span>\n'
    '<span class="ordbok-def" lang="nb">ingen</span>\n'
    '<ul class="ordbok-ex-list">\n<li><span lang="nb"><em>bo i et hus</em> <span class="ordbok-exexpl">– forklaring</span></span></li>\n'
    '<li><span lang="nb"><em>ingen lyd her</em></span></li></ul>\n'
    '</li></ol>\n'
    '<div class="ordbok-expr">\n<span class="ordbok-expr-term" lang="nb">fullt hus</span></div>\n'
    '<div class="ordpar-inflection-island"><script type="application/json" id="ordpar-paradigm">'
    '[["hus",["s1","hus","huset"]]]</script></div>\n'
    '</div><footer class="ordpar-card-foot"></footer></body></html>\n')


class Ordered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        p = os.path.join(cls.tmp, "names.tsv")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(NAMES_TSV)
        cls.names = audio.Names.read(p)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_marks_and_order(self):
        page, entry, ordered, c = audio.mark_ordered(APAGE, 24627, self.names)
        # P6: nothing on a text with a clip, data-n on one with none, the partial line's bits
        self.assertIn('<span class="ordbok-lemma">hus</span>', page)
        self.assertIn('<span class="ordbok-def" lang="nb" data-a="10">', page)       # bygning / ukjent
        self.assertIn('<span class="ordbok-def" lang="nb" data-a="10">andre', page)
        self.assertIn('<span class="ordbok-def" lang="nb" data-n>ingen', page)
        self.assertIn('<li><span lang="nb" data-n><em>ingen lyd', page)
        self.assertIn('<li><span lang="nb"><em>bo i et hus', page)
        self.assertIn('<span class="ordbok-expr-term" lang="nb">fullt hus', page)
        self.assertNotIn(' data-a>', page)
        self.assertNotIn(' data-a ', page)
        # P7: the head, the two lines' first segments, the example, the term; then the tables
        self.assertEqual(ordered[:-1], [H["hus"], "%s,%s" % (H["a"], H["b"]), H["a"], H["c"], H["b"]])
        self.assertEqual(ordered[-1], {"hus": H["hus"], "et hus": H["et"]})
        self.assertIn('data-a-cells="x"', page.replace('data-a-cells="9"', 'data-a-cells="x"'))
        # the text-keyed entry is `mark`'s
        _p, old, _c = audio.mark(APAGE, 24627, self.names, both=True)
        self.assertEqual(entry, old)

    def test_segments(self):
        segs = audio.def_segments('<span class="x">a;<br>b</span>;<br>c &amp;<br>d;\n<br>e')
        self.assertEqual(len(segs), 3)
        self.assertEqual(audio._seg_text(segs[0]), "a;b")
        self.assertEqual(audio._seg_text(segs[1]), "c &d")        # "&amp;" is no ";": one segment
        self.assertEqual(audio._seg_text(segs[2]), "e")

    def test_write_ordered(self):
        out = os.path.join(self.tmp, "out")
        got = audio.write_ordered(out, {24627: ["a", {"t": "b"}], 2: []}, replace=True)
        with open(audio.ordered_path(out, 49), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"24627": ["a", {"t": "b"}]})
        self.assertIsNone(audio.ordered_path(out, 0))
        self.assertEqual((got["files"], got["articles"], got["names"]), (1, 1, 2))


def _pages(kind):
    bm = os.path.join(OUT, "bm-en")
    if kind == "article":
        return [os.path.join(bm, i, "index.html") for i in ("24627", "7663", "1", "21740", "13")]
    if kind == "word":
        return [os.path.join(bm, w, "index.html") for w in ("bru", "så") if os.path.isdir(os.path.join(bm, w))]
    if kind == "form":
        return [os.path.join(bm, w, "index.html") for w in ("tær", "huset") if os.path.isdir(os.path.join(bm, w))]
    return [os.path.join(OUT, p) for p in ("index.html", "404.html", os.path.join("bm-en", "index.html"),
                                           os.path.join("settings", "index.html"), os.path.join("about", "index.html"))]


@unittest.skipUnless(os.path.exists(os.path.join(OUT, "bm-en", "24627", "index.html")), "no built site")
class Built(unittest.TestCase):
    def test_pages_packed(self):
        one_token = re.compile(r'<[a-z][^>]*\sclass="[^"\s=<>`\']+"[^>]*>')
        for kind in ("article", "word", "form", "shell"):
            ps = [p for p in _pages(kind) if os.path.exists(p)]
            self.assertTrue(ps, kind)
            for p in ps:
                t = read(p)
                bad = [m.group(0) for m in one_token.finditer(t) if not m.group(0).startswith(slim.KEEP_QUOTED_TAGS)]
                self.assertEqual(bad, [], p)
                for tag in ("</head>", "</body>", "</html>", 'type="text"', 'method="get"'):
                    self.assertNotIn(tag, t, p)
                head = t[t.index("<head>"):t.index("<body")]
                self.assertNotIn(">\n<", head, p)
                for m in re.finditer(r"<meta [^>]*(?:property=\"?og:|name=\"?twitter:)[^>]*>", t):
                    self.assertRegex(m.group(0), r'^<meta (?:property|name)="[^"]+" content="[^"]*">$', p)

    def test_no_nested_nosnippet(self):
        t = read(OUT, "bm-en", "24627", "index.html")
        full = builtpage.full(t)                # the class names long again (part B)
        self.assertIn("ordpar-level", full)
        self.assertNotRegex(full, r'<span class="sr-only" data-nosnippet>, level')
        self.assertEqual(slim.drop_nested_nosnippet(t), t)

    def test_marks_by_structure(self):
        for p in _pages("article"):
            t = read(p)
            self.assertNotRegex(t, r"\sdata-a(?=[\s>])", p)

    def test_names_in_order(self):
        if not os.path.exists(NAMES_FILE):
            self.skipTest("no names file")
        self.assertTrue(os.path.isdir(os.path.join(OUT, "audio", audio.ORDERED)))
        names = audio.Names.read(NAMES_FILE)
        bm = os.path.join(OUT, "bm-en")
        ids = sorted(int(x) for x in os.listdir(bm) if x.isdigit())
        random.seed(156)
        sample = [24627, 7663, 21740] + random.sample(ids, 200)
        # a part-voiced line's mark is written unquoted in a packed page (`data-a=10`), quoted
        # only in a page written in full; until 2026-12-15 only the quoted one was taken off, and
        # no sampled page had such a line until the library of that date drew 112260 (fast uttrykk)
        unmark = re.compile(r'\sdata-(?:n|a=(?:"[01]+"|[01]+))(?=[\s>])|\sdata-a-cells=(?:"[^"]*"|[^\s>]+)')
        files = {}
        for aid in sample:
            t = read(bm, str(aid), "index.html")
            k = audio.file_of(aid)
            if k not in files:
                p = audio.ordered_path(OUT, k)       # `<k>.<hash>.json` (the files Worker, 156)
                files[k] = json.loads(read(p)) if p else {}
            built = files[k].get(str(aid), [])
            # the built page, its marks taken off and its quotes put back where `mark` reads them
            raw = builtpage.full(unmark.sub("", t))
            page, entry, ordered, _c = audio.mark_ordered(raw, aid, names)
            slots = [v for v in built if not isinstance(v, dict)]
            want = [v for v in ordered if not isinstance(v, dict)]
            self.assertEqual(len(slots), len(want), aid)
            # each place holds the clip the same text has (the set phrases' own fixes aside)
            same = sum(1 for a, b in zip(slots, want) if a == b)
            self.assertGreaterEqual(same, len(want) - 2, aid)


if __name__ == "__main__":
    unittest.main()
