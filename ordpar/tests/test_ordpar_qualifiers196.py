# -*- coding: utf-8 -*-
"""Site decisions 196: the summary gloss's qualifiers in normal weight, its explanation entries
plain and upright, its mentions in italics — in the article head, the list rows, the suggestions
and the hover peeks alike. The build side.

Pinned:

* **the module** (`sitegen/glossmarks.py`): the head's markup of an entry is the old expansion
  with spans added, never a word more (over every glossed row of the library); the marks of a
  gloss fall on its brackets, explanation entries and mentions; a cut clips them and never
  breaks them; `marked_html` draws them, and `lookup.js` `appendGlossText` draws them the same
  (under bun or node);
* **the peek** (`face._link`, `face.SiteFace.target_english`): a peek that reads exactly as its
  target's summary gloss gets the markup; any other peek is left as it was;
* **over a build** (`ordpar/out/`, or `ORDPAR_TEST_OUT`; a missing page or file skips its
  test): the head of *hold* II (24043) has each qualifier in `ordpar-gq` between two `ordpar-gb`
  brackets; *alkekonge* (804) both variety labels; *a* (8, "particle used only in exclamations,
  before *meg*") its explanation entry in `ordpar-gexpl` with *meg* an `em`, and *a* (7) its
  explanation entry; the `snip/` files carry the marks (`"_q"`) for those three, on the right
  characters of the unchanged snippet; the peek of *hold* II on *kosthold* (31817) and of
  *alkekonge* on *konge* (31175, a Norwegian-only page) carry the markup; and what stays plain text
  stays as it was: the meta descriptions of 24043, 804, 8 and 7, the snippets' text, and the English
  index's units and matches for "stitch", "dovekie" and "particle".

*hold* II stands where *vel* (67402) stood until 2026-11-29, when *vel*'s summary gloss was
re-authored without qualifiers: a long headline of three entries, the first and the last with a
qualifier in brackets, so that the snippet's cut falls before the second (`VEL` below, the module's
stub, keeps *vel*'s old entries). *borgerlig* (7049) stood there from 2026-11-29 to 2026-12-09, when
its gloss was rewritten with its second entry qualified and the whole short enough for the cut to
keep both qualifiers.

Against the live snapshot of 2026-11-27 (`ORDPAR_TEST_OUT` the deploy clone) the build checks fail
(no spans, no `"_q"`), the plain-text ones pass. Stdlib unittest.
"""
import html
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

from ordpar.sitegen import deck, face as face_mod, glossmarks as gm  # noqa: E402
import build_index as B  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")

VEL = [{"syn": ["probably", "I suppose"], "qual": "unstressed, marks an assumption", "kind": "other"},
       {"syn": ["well"], "qual": "interjection", "kind": "grammar"}]
AUK = [{"syn": [{"text": "little auk", "qual": "British", "kind": "variety"},
                {"text": "dovekie", "qual": "US", "kind": "variety"}]}]
A8 = [{"syn": ["particle used only in exclamations, before {meg}"], "expl": True}]

#: The meta descriptions as the live build of 2026-11-27 has them (the deploy clone, snapshot
#: 542e5f14fbb7): plain text, which 196 does not touch. 24043's from the build of 2026-12-09 (it
#: replaced 7049, which had replaced 67402; see the module's docstring).
DESCRIPTIONS = {
    24043: "hold II: quarter, side (source of information or action) · range, distance · stitch (pain "
           "in the side). Definition: 1. the act of holding …",
    804: "alkekonge: little auk (British), dovekie (US). Definition: small auk with an almost black "
         "upper side and a white underside, Plautus alle",
    8: "a: particle used only in exclamations, before meg. Definition: only in exclamations",
    7: "a IV: preposition meaning &#x27;with&#x27;, &#x27;in&#x27;, &#x27;on&#x27; or &#x27;for&#x27;, "
       "found only in phrases borrowed from other languages. Definition: with, in, on …",
}
#: The English index's units for the three, and its matches, as on the same build.
EN_UNITS = {
    ("stitch", 24043): ["quarter, side (source of information or action)", "range, distance",
                        "stitch (pain in the side)"],
    ("dovekie", 804): ["little auk (British), dovekie (US)"],
    ("particle", 8): ["particle used only in exclamations, before meg"],
}
#: "stitch": *sting* (57240) before *sy* (58880) since the levels of 2026-12-15 (*sting* B2 to B1,
#: *sy* A2 to B1), which the order weighs with the entry number (site decisions 207); the other
#: way round until then
EN_MATCHES = {"stitch": [57240, 58880, 37223, 24043],
              "dovekie": [804], "little auk": [804], "particle": [44277, 49161]}


def _plain(entries):
    return deck.markup.HEADLINE_SEP.join(deck.gloss.render_entry(e) for e in entries) \
        .replace("{", "").replace("}", "")


class TheModule(unittest.TestCase):

    def test_head_markup(self):
        h = gm.entry_html(VEL[0], lambda t: deck.markup.expand(t, norwegian=False))
        self.assertEqual(h, 'probably, I suppose <span class="ordpar-gb">(</span><span class="ordpar-gq">'
                            'unstressed, marks an assumption</span><span class="ordpar-gb">)</span>')
        h = gm.entry_html(AUK[0], gm.mentions_html)
        self.assertEqual(h.count('<span class="ordpar-gq">'), 2)
        self.assertIn('<span class="ordpar-gq">British</span>', h)
        self.assertIn('<span class="ordpar-gq">US</span>', h)
        h = gm.entry_html(A8[0], lambda t: deck.markup.expand(t, norwegian=False))
        self.assertEqual(h, '<span class="ordpar-gexpl">particle used only in exclamations, before '
                            '<em>meg</em></span>')
        # the JOIN: the last synonym's own qualifier and the entry's in one span, one bracket
        j = {"syn": ["current", {"text": "breath", "qual": "of wind", "kind": "domain"}],
             "qual": "of air", "kind": "domain"}
        self.assertEqual(gm.entry_html(j, html.escape),
                         'current, breath <span class="ordpar-gb">(</span><span class="ordpar-gq">'
                         'of wind, of air</span><span class="ordpar-gb">)</span>')

    def test_head_markup_adds_no_word_over_the_library(self):
        import store
        path = os.path.join(ROOT, "articles.jsonl")
        if not os.path.exists(path):
            self.skipTest("no articles.jsonl")
        span = re.compile(r'<span class="ordpar-g(?:q|b|expl)">|</span>')
        n = 0
        for r in store.read_jsonl(path):
            for e in deck.gloss.headline(deck.gloss.block_of(r)):
                old = deck.markup.expand(deck.gloss.render_entry(e), norwegian=False)
                new = gm.entry_html(e, lambda t: deck.markup.expand(t, norwegian=False))
                self.assertEqual(span.sub("", new), old, r["id"])
                n += 1
        self.assertGreater(n, 20000)

    def test_marks(self):
        text = _plain(VEL)
        marks = gm.plain_marks(VEL, text)
        self.assertEqual([m[0] for m in marks], ["p", "p"])
        for k, s, e in marks:
            self.assertEqual(text[s], "(")
            self.assertEqual(text[e - 1], ")")
        self.assertEqual(text[marks[0][1] + 1:marks[0][2] - 1], "unstressed, marks an assumption")
        text = _plain(A8)
        marks = gm.plain_marks(A8, text)
        self.assertEqual(marks, [("x", 0, len(text)), ("m", len(text) - 3, len(text))])
        self.assertEqual(gm.plain_marks(AUK, _plain(AUK)), [("p", 11, 20), ("p", 30, 34)])
        # a text the pieces do not give: no marks, the gloss drawn as before
        self.assertEqual(gm.plain_marks(VEL, text + " "), [])

    def test_the_cut_never_breaks_the_markup(self):
        text = _plain(VEL)
        marks = gm.encode(gm.plain_marks(VEL, text))
        cut = B.snippet_text(text, 36)              # "probably, I suppose (unstressed…"
        self.assertTrue(cut.endswith("…"))
        clipped = gm.clip(marks, text, cut)
        self.assertEqual(clipped, "p20-%d" % (len(cut) - 1))
        h = gm.marked_html(cut, clipped, " · ")
        self.assertEqual(html.unescape(re.sub(r"<[^>]+>", "", h)), cut)
        self.assertEqual(h.count("<span"), h.count("</span>"))
        self.assertIn('<span class="ordpar-gq">unstressed</span>…', h)
        self.assertEqual(gm.clip(marks, text, text), marks)
        self.assertEqual(gm.clip(marks, text, B.snippet_text(text, 12)), "")   # before every mark

    def test_marked_html_escapes(self):
        h = gm.marked_html("a <b> (x & y)", "p6-13")
        self.assertEqual(h, 'a &lt;b&gt; <span class="ordpar-gb">(</span><span class="ordpar-gq">x &amp; y'
                            '</span><span class="ordpar-gb">)</span>')
        self.assertEqual(gm.marked_html("a · b", "", " · "), 'a<span class="ordpar-gsep"> · </span>b')


class TheScript(unittest.TestCase):
    """`lookup.js` `appendGlossText` draws a snippet's marks as `glossmarks.marked_html` does (the
    same elements, classes and text), under bun or node with a stand-in document."""

    def test_js_draws_as_python(self):
        import shutil
        import subprocess
        import tempfile
        run = shutil.which("bun") or shutil.which("node")
        if not run:
            self.skipTest("no bun or node")
        cases = []
        for entries in (VEL, AUK, A8, VEL + A8):
            text = _plain(entries)
            marks = gm.encode(gm.plain_marks(entries, text))
            for cut in (text, B.snippet_text(text, 36), B.snippet_text(text, 60)):
                cases.append((cut, gm.clip(marks, text, cut)))
        cases.append(("a <b> (x & y)", "p6-13 m0-1"))
        cases.append(("x (y", "p2-9"))
        js = r"""
const L = require(%s).ordparLookup;
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
class N { constructor(t, x) { this.tag = t; this.kids = []; this.className = ''; this.ownerDocument = doc; if (x != null) this.data = x; }
  appendChild(k) { this.kids.push(k); return k; }
  get html() { if (this.tag === '#text') return esc(this.data);
    const inner = this.kids.map(k => k.html).join('');
    return this.tag === 'root' ? inner : '<' + this.tag + (this.className ? ' class="' + this.className + '"' : '') + (this.lang ? ' lang="' + this.lang + '"' : '') + '>' + inner + '</' + this.tag + '>'; } }
const doc = { createElement: t => new N(t), createTextNode: t => new N('#text', t) };
const cases = %s;
console.log(JSON.stringify(cases.map(c => { const r = new N('root'); L.appendGlossText(r, c[0], c[1]); return r.html; })));
""" % (json.dumps(os.path.join(ROOT, "ordpar", "site", "lookup.js")), json.dumps(cases))
        tmp = tempfile.mkdtemp()
        try:
            p = os.path.join(tmp, "t.js")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(js)
            out = subprocess.run([run, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout.strip().splitlines()[-1])
        for (text, marks), h in zip(cases, got):
            self.assertEqual(h, gm.marked_html(text, marks, " · "), (text, marks))


class StubStore(object):
    library = {67402: {"id": 67402, "summary": {"gloss": VEL}},
               8: {"id": 8, "summary": {"gloss": A8}}}


class ThePeek(unittest.TestCase):

    def setUp(self):
        self.saved = face_mod._FACE[0]
        f = face_mod.SiteFace.__new__(face_mod.SiteFace)
        f.store, f._peek_html = StubStore(), {}
        face_mod._FACE[0] = f

    def tearDown(self):
        face_mod._FACE[0] = self.saved

    def test_a_peek_that_is_the_gloss_gets_the_markup(self):
        peek = html.escape(_plain(VEL), quote=False)
        out = face_mod._link("/bm-en/67402/", "<em>vel</em>", peek, "en")
        self.assertIn('<span class="ordpar-gq">interjection</span>', out)
        out = face_mod._link("/bm-en/8/", "<em>a</em>", "particle used only in exclamations, before {meg}", "en")
        self.assertIn('<span class="ordpar-gexpl">particle used only in exclamations, before <em lang="nb">meg</em></span>', out)

    def test_any_other_peek_is_left(self):
        out = face_mod._link("/bm-en/67402/", "<em>vel</em>", "probably (unstressed)", "en")
        self.assertIn(">probably (unstressed)</span>", out)
        self.assertNotIn("ordpar-gq", out)
        out = face_mod._link("/bm-en/67402/#def2", "vel", "probably (unstressed)", "nb")
        self.assertNotIn("ordpar-gq", out)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def _page(aid):
    p = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(p):
        raise unittest.SkipTest("no page %s in %s" % (aid, OUT))
    with open(p, encoding="utf-8") as f:
        return builtpage.full(f.read())


def _head_gloss(aid):
    m = re.search(r'<p class="ordpar-gloss"[^>]*>(.*?)</p>', _page(aid), re.S)
    return m.group(1) if m else ""


def _snips(form):
    p = os.path.join(OUT, "index", "snip", B.snippet_key(form) + ".json")
    if not os.path.exists(p):
        raise unittest.SkipTest("no snip file for %s in %s" % (form, OUT))
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _peek(page_id, target):
    m = re.search(r'href="/bm-en/%d/"[^>]*>.*?</a><span class="ordbok-xpeek[^"]*"[^>]*>(.*?)</span></span>'
                  % target, _page(page_id), re.S)
    return m.group(1) if m else ""


class OverTheBuild(unittest.TestCase):

    def test_head(self):
        h = _head_gloss(24043)
        for q in ("source of information or action", "pain in the side"):
            self.assertIn('<span class="ordpar-gb">(</span><span class="ordpar-gq">%s</span>'
                          '<span class="ordpar-gb">)</span>' % html.escape(q, quote=False), h, OUT)
        self.assertIn("quarter, side <span", h)       # the equivalents outside every span
        h = _head_gloss(804)
        self.assertIn('little auk <span class="ordpar-gb">(</span><span class="ordpar-gq">British</span>', h, OUT)
        self.assertIn('dovekie <span class="ordpar-gb">(</span><span class="ordpar-gq">US</span>', h, OUT)
        self.assertEqual(_head_gloss(8), '<span class="ordpar-gexpl">particle used only in exclamations, '
                                         'before <em lang="nb">meg</em></span>', OUT)
        self.assertTrue(_head_gloss(7).startswith('<span class="ordpar-gexpl">preposition meaning'), OUT)

    def test_snip_marks(self):
        # hold II's snippet is cut at 80 characters, before its second qualifier: one mark kept
        for form, aid, want in (("hold", 24043, ["source of information or action"]),
                                ("alkekonge", 804, ["British", "US"]),
                                ("a", 8, None)):
            f = _snips(form)
            text = f.get(str(aid))
            self.assertTrue(text, (form, aid))
            q = (f.get("_q") or {}).get(str(aid))
            self.assertTrue(q, "%s %d: no marks in its snip/ file (%s)" % (form, aid, OUT))
            marks = gm.decode(q)
            if want:
                got = [text[s + 1:e - 1] if text[e - 1] == ")" else text[s + 1:e] for k, s, e in marks if k == "p"]
                self.assertEqual(got, want, text)
                self.assertTrue(all(text[s] == "(" for k, s, e in marks if k == "p"))
            else:
                self.assertEqual(marks, [("x", 0, len(text)), ("m", len(text) - 3, len(text))])
                self.assertEqual(text[-3:], "meg")

    def test_peeks(self):
        p = _peek(31817, 24043)
        self.assertIn('<span class="ordpar-gq">source of information or action</span>', p, OUT)
        self.assertIn('<span class="ordpar-gq">pain in the side</span>', p, OUT)
        p = _peek(31175, 804)
        self.assertIn('<span class="ordpar-gq">British</span>', p, OUT)
        self.assertIn('<span class="ordpar-gq">US</span>', p, OUT)

    def test_plain_text_unchanged(self):
        for aid, want in DESCRIPTIONS.items():
            m = re.search(r'<meta name="description" content="([^"]*)"', _page(aid))
            self.assertEqual(m.group(1), want, aid)
        self.assertEqual(_snips("hold")["24043"], B.snippet_text(" · ".join(EN_UNITS[("stitch", 24043)])))
        self.assertEqual(_snips("alkekonge")["804"], "little auk (British), dovekie (US)")
        self.assertEqual(_snips("a")["8"], "particle used only in exclamations, before meg")
        index = os.path.join(OUT, "index")
        if not os.path.exists(os.path.join(index, "en")):
            self.skipTest("no English index in %s" % OUT)
        E = B.EnglishIndex(index)
        for q, ids in EN_MATCHES.items():
            self.assertEqual([m["id"] for m in E.matches(q)], ids, q)
        for (q, aid), units in EN_UNITS.items():
            sh = E.shard(B.en_letter(B.en_norm(q)))
            self.assertEqual(sh["a"][str(aid)][5], units, q)


if __name__ == "__main__":
    unittest.main()
