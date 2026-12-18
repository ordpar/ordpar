# -*- coding: utf-8 -*-
"""Site decisions 205: the Norwegian half of every Norwegian-English pair on an article page
carries `data-nosnippet`, so that a search engine's preview built from the page quotes the
English. Over built pages (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names):

* *båt* 8608, translated (senses, examples, set phrases, an etymology): the Norwegian member of
  every definition-line pair and of the etymology's pair (in an `ordpar-pair`) carries the
  attribute; an example's quote with its translation beside it (`li>span[lang=nb]` beside
  `.ordbok-tr`) does not, since in a preview an example's English is of no use without its
  Norwegian; the headword, the set phrases' terms and the cross-reference links are not marked
  either; the page's text outside every `data-nosnippet` element (what a preview may quote)
  holds the headword, the set phrases' terms and the examples' Norwegian, and none of the
  Norwegian definition lines; the speaker icons' marks (`data-a`) are on the marked definition
  lines and on the examples;
* *var* III 66622, translated with an untranslated set phrase (`ordpar-untr`, *bli var*; *akt* 575
  until 2026-12-09, when its last phrase was translated): the phrase's Norwegian
  is not marked and stays in the text a preview may quote; the translated lines are marked as
  on *båt*;
* *agglomerasjon* 98307, untranslated (*absurdisme* 100 until 2026-12-15 and *akantus* 427 until
  2026-12-17, each when it was translated): nothing
  of its text is marked; all of it may be quoted;

  these two are fixtures since 2026-12-17 (`fixturepages`): no translated page of the build has had
  an untranslated set phrase since the library of 2026-12-11, and only four untranslated pages of
  the build of 2026-12-17 had three senses, examples and an etymology. Their pages are rendered here
  through the build's own renderer, *bli var* (106206, untranslated on 2026-12-09) and *agglomerasjon*
  withheld from the library, so each is drawn exactly as an article no batch has reached, and
  written as the build writes a page;
* the word page `/bm-en/båt/` and *båt*'s entry in the list view's `snip/` file: no article
  markup, nothing marked beyond the hidden copies 154 marks.

In the code: `article.fragment(site=True)` writes the attribute on the definition lines and the
etymology, never on an example (`_ex_item`), and `site=False` writes it nowhere; the
deck's fragment (`deck/render.py` `CardRenderer.fragment`, which drops the attribute) is the same
byte for byte with the attribute switched off in the producer; the audio's patterns match a
marked line and the deck's unmarked one alike.

The built pages' checks fail on the build before 205 (no marked member) and on 205's first
build (the examples marked). On the fixtures, re-checked 2026-12-17 against the code before 205
rendering them: *var* III's case fails there (its translated lines unmarked); *agglomerasjon*'s
passes there, as nothing was marked before 205 (it guards against marking an untranslated page).
Stdlib unittest.
"""
import html
import html.parser
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORDPAR = os.path.join(ROOT, "ordpar")
sys.path.insert(0, ROOT)
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")

from ordpar.sitegen import article, audio  # noqa: E402

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr"}
SKIP_TEXT = {"script", "style", "template", "noscript", "head"}
#: the hidden copies and labels 154 and 152 mark (not 205's)
LABELS = {"ordpar-l-nb", "ordpar-w-nb", "ordpar-cl-nb", "sr-only", "ordbok-xpeek",
          "ordpar-visually-hidden", "ordpar-nbsnip", "ordpar-level"}


class Node(object):
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    @property
    def cls(self):
        return set((self.attrs.get("class") or "").split())

    def ns(self):
        return "data-nosnippet" in self.attrs

    def text(self):
        return "".join(k if isinstance(k, str) else k.text() for k in self.kids)

    def open_text(self):
        """Its text outside any `data-nosnippet` descendant (a level box, a hover label)."""
        return "".join(k if isinstance(k, str) else ("" if k.ns() else k.open_text()) for k in self.kids)

    def walk(self):
        for k in self.kids:
            if isinstance(k, Node):
                yield k
                yield from k.walk()

    def ancestors(self):
        p = self.parent
        while p is not None:
            yield p
            p = p.parent

    def el_kids(self):
        return [k for k in self.kids if isinstance(k, Node)]


class _Tree(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def tree(text):
    t = _Tree()
    t.feed(text)
    t.close()
    return t.root


def norm(s):
    """The text with all its whitespace removed: a line break (`<br>`) or a span's edge moves
    spaces between the page and its parts, and the containment checks need only the letters."""
    return re.sub(r"\s+", "", html.unescape(s))


def quotable(node):
    """The text a preview may quote: every text outside `data-nosnippet`, script and style."""
    out = []

    def go(n):
        for k in n.kids:
            if isinstance(k, str):
                out.append(k)
            elif not (k.ns() or k.tag in SKIP_TEXT):
                go(k)
                if k.tag in ("br", "p", "div", "li", "h1", "h2", "h3", "section"):
                    out.append(" ")
    go(node)
    return norm("".join(out))


def members(art):
    """The Norwegian member of every pair: a span[lang=nb] in an `ordpar-pair` beside its
    span[lang=en], and an example's span[lang=nb] beside its translation (`.ordbok-tr`)."""
    got = []
    for n in art.walk():
        if n.tag != "span" or n.attrs.get("lang") != "nb" or n.parent is None:
            continue
        p = n.parent
        if "ordpar-pair" in p.cls and any(k.tag == "span" and k.attrs.get("lang") == "en"
                                          for k in p.el_kids()):
            got.append(("body" if "ordbok-body" in n.cls else "def", n))
        elif p.tag == "li" and p.parent is not None and "ordbok-ex-list" in p.parent.cls \
                and any("ordbok-tr" in k.cls for k in p.el_kids()):
            got.append(("ex", n))
    return got


def article_of(root):
    for n in root.walk():
        if n.tag == "div" and {"ordbok", "ordpar-article"} <= n.cls:
            return n
    return None


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)
import fixturepages  # noqa: E402  (the untranslated cases' pages, rendered for the test)

#: the fixtures (the docstring): the pages, and the articles withheld from the library
FIXTURE_PAGES = (66622, 98307)
UNTRANSLATED = (106206, 98307)
FIXTURE = []


def read_page(rel):
    aid = rel.rsplit("/", 1)[-1]
    if aid.isdigit() and int(aid) in FIXTURE_PAGES:
        if not FIXTURE:
            FIXTURE.append(fixturepages.render(__file__, FIXTURE_PAGES, UNTRANSLATED))
        return FIXTURE[0].html(int(aid))
    path = os.path.join(OUT, *rel.split("/"), "index.html")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return builtpage.full(f.read())


PAGES = {}


def page(rel):
    if rel not in PAGES:
        PAGES[rel] = read_page(rel)
    if PAGES[rel] is None:
        raise unittest.SkipTest("no built page %s under %s" % (rel, OUT))
    return PAGES[rel]


def body(rel):
    root = tree(page(rel))
    for n in root.walk():
        if n.tag == "body":
            return n
    return root


class TranslatedArticle(unittest.TestCase):
    """båt 8608."""

    @classmethod
    def setUpClass(cls):
        cls.body = body("bm-en/8608")
        cls.art = article_of(cls.body)
        cls.members = members(cls.art)

    def test_every_line_member_is_marked_and_no_example(self):
        kinds = {}
        for kind, n in self.members:
            kinds[kind] = kinds.get(kind, 0) + 1
        self.assertGreaterEqual(kinds.get("def", 0), 5, kinds)
        self.assertGreaterEqual(kinds.get("ex", 0), 3, kinds)
        self.assertEqual(kinds.get("body", 0), 1, kinds)     # the etymology
        unmarked = [norm(n.text())[:50] for k, n in self.members if k != "ex" and not n.ns()]
        self.assertEqual(unmarked, [], "Norwegian definition lines without data-nosnippet")
        marked_ex = [norm(n.text())[:50] for k, n in self.members if k == "ex" and n.ns()]
        self.assertEqual(marked_ex, [], "examples' quotes carrying data-nosnippet")
        for n in self.art.walk():
            if n.tag == "li" and any(a.tag == "ul" and "ordbok-ex-list" in a.cls for a in n.ancestors()):
                self.assertFalse(n.ns() or any(k.ns() for k in n.walk() if not (k.cls & LABELS)),
                                 norm(n.text())[:50])

    def test_nothing_else_newly_marked(self):
        """Every element carrying the attribute is a pair's Norwegian member or one of the hidden
        copies and labels marked before (152, 154); none is the headword, a set phrase's term, a
        cross-reference link or an English line."""
        mem = {id(n) for _k, n in self.members}
        other = [(n.tag, sorted(n.cls)) for n in self.body.walk()
                 if n.ns() and id(n) not in mem and not (n.cls & LABELS)]
        self.assertEqual(other, [])
        for n in self.art.walk():
            if n.cls & LABELS:
                continue
            if n.cls & {"ordpar-hw", "ordbok-expr-term", "ordbok-lemma"} or (
                    n.tag == "a" and "ordbok-xword" in n.cls) or n.attrs.get("lang") == "en":
                self.assertFalse(n.ns(), (n.tag, n.cls))
            if n.cls & {"ordpar-hw", "ordbok-expr-term"}:
                self.assertFalse(any(a.ns() for a in n.ancestors()), n.cls)

    def test_what_a_preview_may_quote(self):
        q = quotable(self.body)
        self.assertIn("båt", q)
        terms = [norm(n.open_text()) for n in self.art.walk() if "ordbok-expr-term" in n.cls]
        self.assertTrue(terms)
        for t in terms:
            self.assertIn(t, q)
        quoted = []
        for k, n in self.members:
            t = norm(n.text())
            if k != "ex" and len(t) >= 12 and t in q:
                quoted.append(t[:50])
        self.assertEqual(quoted, [], "Norwegian definition lines a preview may still quote")
        # the examples' Norwegian stays quotable, beside its English
        ex = [norm(n.open_text()) for k, n in self.members if k == "ex"]
        self.assertGreaterEqual(len(ex), 3)
        for t in ex:
            self.assertIn(t, q)
        # the English stays quotable
        en = [norm(n.open_text()) for n in self.art.walk()
              if n.tag == "span" and n.attrs.get("lang") == "en" and "ordpar-pair" in n.parent.cls]
        self.assertTrue(en)
        for t in en:
            self.assertIn(t, q)

    def test_the_audio_marks_on_the_marked_lines(self):
        text = page("bm-en/8608")
        # since site decisions 156 (P6) the script finds the voiced lines by structure and the page
        # marks only a line with no clip (`data-n`): the marked lines keep the shape it reads
        for pat in (r'<span class="ordbok-def" lang="nb" data-nosnippet(?: data-a="[01]+")?>',
                    r'<li><span lang="nb">'):
            self.assertTrue(re.search(pat, text), "no voiced line of the shape: %s" % pat)
        self.assertNotIn('<li><span lang="nb" data-nosnippet', text)
        marked_defs = [n for k, n in self.members if k == "def"]
        self.assertTrue(all("data-n" not in n.attrs for n in marked_defs[:3]), "the first lines lost their icons")
        exs = [n for k, n in self.members if k == "ex"]
        self.assertTrue(any("data-n" not in n.attrs for n in exs), "the examples lost their icons")


class UntranslatedPhrase(unittest.TestCase):
    """var III 66622: translated, one set phrase (bli var, 106206, no library row) untranslated;
    akt 575 until the library of 2026-12-09, which translated its last phrase."""

    def test_its_norwegian_stays_quotable(self):
        # a fixture (the docstring): since the library of 2026-12-11 no translated page of the
        # build shows an untranslated set phrase
        b = body("bm-en/66622")
        art = article_of(b)
        untr = [n for n in art.walk() if "ordpar-untr" in n.cls]
        self.assertTrue(untr)
        q = quotable(b)
        for u in untr:
            for n in u.walk():
                if n.ns():
                    self.assertTrue(n.cls & LABELS, (n.tag, n.cls))
            for n in u.walk():
                if "ordbok-def" in n.cls or "ordbok-expr-term" in n.cls:
                    t = norm(n.open_text())
                    if t:
                        self.assertIn(t, q)
        # the translated definition lines are marked; the examples are not
        lines = [n for k, n in members(art) if k != "ex"]
        self.assertTrue(lines)
        self.assertTrue(all(n.ns() for n in lines))
        self.assertFalse(any(n.ns() for k, n in members(art) if k == "ex"))


class UntranslatedArticle(unittest.TestCase):
    """agglomerasjon 98307: nothing of its text marked."""

    def test_all_of_it_quotable(self):
        # absurdisme 100 until 2026-12-15 and akantus 427 until 2026-12-17, each when it was
        # translated; agglomerasjon, a rare word with three senses, examples and an etymology, was the
        # untranslated page of that shape latest in the admission order on 2026-12-17 (four had it),
        # and is a fixture since (the docstring), which no batch can overtake
        b = body("bm-en/98307")
        art = article_of(b)
        self.assertEqual(art.attrs.get("lang"), "nb")
        self.assertEqual(members(art), [])
        for n in art.walk():
            if n.ns():
                self.assertTrue(n.cls & LABELS, (n.tag, n.cls))
        q = quotable(b)
        lines = [norm(n.open_text()) for n in art.walk()
                 if "ordbok-def" in n.cls or (n.tag == "span" and n.parent.tag == "li")]
        self.assertTrue(lines)
        for t in lines:
            if t:
                self.assertIn(t, q)


class WordPageAndSnip(unittest.TestCase):
    def test_word_page(self):
        b = body("bm-en/båt")
        for n in b.walk():
            if n.ns():
                self.assertTrue(n.cls & LABELS, (n.tag, n.cls))
        q = quotable(b)
        self.assertIn("båt", q)
        self.assertIn("boat", q)

    def test_snip_entry_is_plain_text(self):
        sys.path.insert(0, ORDPAR)
        import build_index
        key = build_index.snippet_key("båt")
        path = os.path.join(OUT, "index", "snip", key + ".json")
        if not os.path.isfile(path):
            self.skipTest("no snip file %s" % path)
        with open(path, encoding="utf-8") as f:
            entry = json.load(f)["8608"]
        self.assertNotIn("<", entry)
        self.assertNotIn("nosnippet", entry)


class TheProducerAndTheDeck(unittest.TestCase):
    def test_line_pair_and_example(self):
        try:
            article._SITE[0] = True
            self.assertEqual(article.line_pair("en båt", "a boat"),
                             '<span class="ordpar-pair"><span class="ordbok-def" lang="nb" data-nosnippet>'
                             'en båt</span>\n<span class="ordbok-def" lang="en">a boat</span></span>')
            # alone, with no English: not marked
            self.assertEqual(article.line_pair("en båt", ""), '<span class="ordbok-def" lang="nb">en båt</span>')
            # an example is never marked, with its translation or without
            self.assertIn('<li><span lang="nb">', article._ex_item("ro båt", "row a boat"))
            self.assertNotIn("nosnippet", article._ex_item("ro båt", "row a boat"))
            self.assertIn('<li><span lang="nb">', article._ex_item("ro båt", ""))
            self.assertNotIn("nosnippet", article._ex_item("ro båt", ""))
        finally:
            article._SITE[0] = False
        self.assertNotIn("nosnippet", article.line_pair("en båt", "a boat"))
        self.assertNotIn("nosnippet", article._ex_item("ro båt", "row a boat"))

    def test_the_audio_patterns(self):
        for tag in ('<span class="ordbok-def" lang="nb" data-nosnippet>', '<span class="ordbok-def" lang="nb">',
                    '<span class="ordbok-def">'):
            self.assertTrue(audio._DEF.fullmatch(tag), tag)
        for tag in ('<li><span lang="nb" data-nosnippet>', '<li><span lang="nb">', '<li><span>'):
            self.assertTrue(audio._LI.fullmatch(tag), tag)

    def test_the_decks_fragment_unchanged(self):
        # the deck's modules import each other by bare name (`tests/test_deck_audio.py`'s path)
        for d in (os.path.join(ROOT, "scripts"), os.path.join(ROOT, "deck")):
            if d not in sys.path:
                sys.path.insert(0, d)
        try:
            import render
        except Exception as e:      # pragma: no cover - the deck's modules absent
            self.skipTest("deck.render: %s" % e)
        if not os.path.isfile(os.path.join(ROOT, "articles.jsonl")):
            self.skipTest("no library")
        try:
            r = render.CardRenderer()
        except Exception as e:      # the mirror absent
            self.skipTest("CardRenderer: %s" % e)
        try:
            for aid in (8608, 66622, 100):
                got = r.fragment(aid)
                self.assertIsNotNone(got, aid)
                self.assertNotIn("data-nosnippet", got["html"], aid)
                saved = article.NB_NOSNIPPET
                article.NB_NOSNIPPET = ""
                try:
                    plain = r.fragment(aid)
                finally:
                    article.NB_NOSNIPPET = saved
                self.assertEqual(got["html"], plain["html"], aid)
        finally:
            r.close()


def tearDownModule():
    while FIXTURE:
        FIXTURE.pop().close()


if __name__ == "__main__":
    unittest.main()
