# -*- coding: utf-8 -*-
"""Site decisions 196 in the English search's result rows: a Norwegian word a summary gloss names
(a `{…}` mention) is in italics there too. The build side and the script.

Pinned:

* **the index** (`build_index.english_index`, `english_files`, `en_piece_mentions`): an article
  whose units name a Norwegian word carries a seventh element, `{"<unit number>": marks}` for
  those units only, in the `snip/` files' notation (`glossmarks.encode`, `m` ranges alone), each
  range on the mention's word in the unit's text; an article with none keeps six elements; the
  units, keys, spans, tails files and everything else in the shards are byte for byte what they
  are with the marks left out; a piece whose text with its braces dropped is not the drawn text
  gets no mark;
* **the script** (`lookup.js` `englishLookup`, `enArticle`, `ordparSearch.englishGloss`, under bun
  or node with a stand-in document): with no marks (a file built without them, or a unit that
  names nothing) the drawing is the old one, text and `ordpar-en-hit` spans; with marks each
  mention is an `em` with `lang="nb"`, inside the match's bold span where a match holds it, split
  at a match's edge where the two overlap, beside it where they touch, so neither is lost;
* **over the build** (`ordpar/out/`, or `ORDPAR_TEST_OUT`; skipped without an English index): for
  every article in `index/en/`, the mentions its units and marks give are exactly the `em`s of
  the summary gloss in its article head; and the browser test's first example, *all*, finds
  *alle* (846: "all · everything (as alt) · everyone, everybody (as alle)") among others, its two
  mentions marked.

Against the live snapshot of 2026-12-03 (`ORDPAR_TEST_OUT` the deploy clone,
9b4044a087fa) the build checks fail: no shard carries marks. Stdlib unittest.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

from ordpar.sitegen import glossmarks as gm  # noqa: E402
import build_index as B  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
EN = os.path.join(OUT, "index", "en")
SITE = os.path.join(ROOT, "ordpar", "site")
RUNNER = shutil.which("bun") or shutil.which("node")

LIB = {
    1: {"en": ["to bend", "to bow (as {bøye seg})"]},
    2: {"en": ["house"]},
    3: {"en": ["teeny, very (intensifier before {liten}, {små} and {litt})"]},
    4: {"en": ["remainder, rest", "leftovers (in plural as {rester})"]},
    5: {"en": ["to be {glad} of", "glad"]},
}
WORDS = {1: ["bøye", 0, "VERB"], 2: ["hus", 0, "NOUN"], 3: ["bitte", 0, "ADV"],
         4: ["rest", 0, "NOUN"], 5: ["glede", 0, "VERB"]}
BANDS = {"bøye": 9, "hus": 11, "bitte": 7, "rest": 10, "glede": 9}

#: The browser test's example over the build: the query, the article and its mention.
EXAMPLE = ("all", 846, ["alt", "alle"])


def _index(marks=True):
    if marks:
        return B.english_index(LIB, WORDS, BANDS, list(LIB))
    saved = B.en_piece_mentions
    B.en_piece_mentions = lambda piece, shown: []
    try:
        return B.english_index(LIB, WORDS, BANDS, list(LIB))
    finally:
        B.en_piece_mentions = saved


def _mentions(units, marks):
    out = []
    for ui, u in enumerate(units, 1):
        for k, s, e in gm.decode((marks or {}).get(str(ui), "")):
            out.append(u[s:e])
    return out


class TheIndex(unittest.TestCase):

    def test_the_marks(self):
        a = _index()["a"]
        self.assertEqual(a[1][5], ["to bend", "to bow (as bøye seg)"])
        self.assertEqual(a[1][6], {"2": "m11-19"})
        self.assertEqual(_mentions(a[1][5], a[1][6]), ["bøye seg"])
        self.assertEqual(a[3][6], {"1": "m32-37 m39-42 m47-51"})
        self.assertEqual(_mentions(a[3][5], a[3][6]), ["liten", "små", "litt"])
        self.assertEqual(_mentions(a[4][5], a[4][6]), ["rester"])
        self.assertEqual(list(a[4][6]), ["2"])                  # unit 1 names nothing: no entry
        self.assertEqual(_mentions(a[5][5], a[5][6]), ["glad"])
        self.assertEqual(len(a[2]), 6)                          # no mention: no seventh element
        self.assertEqual(_index()["stats"]["units_with_mentions"], 4)

    def test_nothing_else_changes(self):
        with_m, without = _index(), _index(marks=False)
        files = B.english_files(with_m, 100)
        plain = B.english_files(without, 100)
        for sh in files.values():
            for v in sh["a"].values():
                del v[6:]
        self.assertEqual({L: B.dump(sh) for L, sh in files.items()},
                         {L: B.dump(sh) for L, sh in plain.items()})
        self.assertEqual(B.english_tails(with_m), B.english_tails(without))
        self.assertEqual(with_m["k"], without["k"])

    def test_a_piece_that_does_not_read_as_drawn_gets_no_mark(self):
        self.assertEqual(B.en_piece_mentions("before {meg}", "before meg"), [(7, 10)])
        self.assertEqual(B.en_piece_mentions("  before {meg}", "before meg"), [(7, 10)])
        self.assertEqual(B.en_piece_mentions("before {meg}", "before me"), [])
        self.assertEqual(B.en_piece_mentions("house", "house"), [])
        self.assertEqual(B.en_piece_mentions("see [hus](/x)", "see hus"), [])


_STUB = r"""
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
class N { constructor(t, x) { this.tag = t; this.kids = []; this.className = ''; this.lang = ''; this.ownerDocument = doc; if (x != null) this.data = x; }
  appendChild(k) { this.kids.push(k); return k; }
  set textContent(v) { this.kids = [new N('#text', v)]; }
  get html() { if (this.tag === '#text') return esc(this.data);
    const inner = this.kids.map(k => k.html).join('');
    return this.tag === 'root' ? inner : '<' + this.tag + (this.className ? ' class="' + this.className + '"' : '')
      + (this.lang ? ' lang="' + this.lang + '"' : '') + '>' + inner + '</' + this.tag + '>'; } }
const doc = { createElement: t => new N(t), createTextNode: t => new N('#text', t) };
globalThis.document = doc;
"""


def _js(body, shards):
    """Run `body` under bun or node with lookup.js loaded, a stand-in document and the English
    files `shards` ({letter: shard}) as the loader's; -> the JSON it prints."""
    if not RUNNER:
        raise unittest.SkipTest("no bun or node on PATH")
    tmp = tempfile.mkdtemp()
    try:
        script = os.path.join(tmp, "run196en.js")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write(_STUB + """
const M = require(%s), L = M.ordparLookup, S = M.ordparSearch;
const SHARDS = %s;
L.setLoader(name => { const m = /^en\\/([^/]+)\\.json$/.exec(name); return m && SHARDS[m[1]] ? JSON.parse(JSON.stringify(SHARDS[m[1]])) : null; });
const draw = (units, spans, marks) => { const r = new N('root'); S.englishGloss(r, units, spans, marks); return r.html; };
const out = x => process.stdout.write(JSON.stringify(x));
(async () => { %s })().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
""" % (json.dumps(os.path.join(SITE, "lookup.js")), json.dumps(shards), body))
        res = subprocess.run([RUNNER, script], capture_output=True, timeout=120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if res.returncode != 0:
        raise AssertionError(res.stderr.decode("utf-8", "replace"))
    return json.loads(res.stdout.decode("utf-8"))


HIT = '<span class="ordpar-en-hit">%s</span>'
SEP = '<span class="ordpar-gsep"> · </span>'
EM = '<em lang="nb">%s</em>'


class TheScript(unittest.TestCase):

    def test_drawing(self):
        cases = [
            # no marks: the old drawing
            (["to go, to travel"], [[1, 0, 5], [1, 7, 16]], None),
            (["all", "everything (as alt)"], [[1, 0, 3]], None),
            # a match beside a mention in a later unit
            (["all", "everything (as alt)"], [[1, 0, 3]], {"2": "m15-18"}),
            # a match that holds the mention
            (["be glad of meg"], [[1, 0, 14]], {"1": "m11-14"}),
            # crossing: the match ends inside the mention
            (["abc def"], [[1, 0, 5]], {"1": "m4-7"}),
            # touching: the mention starts where the match ends
            (["abcdef"], [[1, 0, 3]], {"1": "m3-6"}),
            # two matches side by side stay two spans, a mention across both
            (["abcdef"], [[1, 0, 3], [1, 3, 6]], {"1": "m2-4"}),
            # a mark past the text, and a kind these units never carry, are left out
            (["abc"], [], {"1": "m1-2 p0-3 m5-9"}),
        ]
        got = _js("out(%s.map(c => draw(c[0], c[1], c[2])));" % json.dumps(cases), {})
        self.assertEqual(got, [
            HIT % "to go" + ", " + HIT % "to travel",
            HIT % "all" + SEP + "everything (as alt)",
            HIT % "all" + SEP + "everything (as " + EM % "alt" + ")",
            HIT % ("be glad of " + EM % "meg"),
            HIT % ("abc " + EM % "d") + EM % "ef",
            HIT % "abc" + EM % "def",
            HIT % ("ab" + EM % "c") + HIT % (EM % "d" + "ef"),
            "a" + EM % "b" + "c",
        ])

    def test_both_kinds_of_file(self):
        idx = _index()
        files = B.english_files(idx, 100)
        old = json.loads(json.dumps(files))
        for sh in old.values():
            for v in sh["a"].values():
                del v[6:]
        body = """
const res = await L.englishLookup('rest');
const m = res.matches[0];
out([m.id, m.article.marks, draw(m.article.units, m.spans, m.article.marks)]);"""
        self.assertEqual(_js(body, files), [
            4, {"2": "m24-30"},
            "remainder, " + HIT % "rest" + SEP + "leftovers (in plural as " + EM % "rester" + ")"])
        # a file built before the marks: no marks, drawn upright as before
        self.assertEqual(_js(body, old), [
            4, None, "remainder, " + HIT % "rest" + SEP + "leftovers (in plural as rester)"])


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def _head_mentions(aid):
    p = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        page = builtpage.full(fh.read())
    m = re.search(r'<p class="ordpar-gloss"[^>]*>(.*?)</p>', page, re.S)
    if not m:
        return []
    return [html.unescape(x) for x in re.findall(r'<em(?: lang="nb")?>(.*?)</em>', m.group(1), re.S)]


class OverTheBuild(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.isdir(EN):
            raise unittest.SkipTest("no English index in %s" % OUT)
        cls.arts = {}
        for name in sorted(os.listdir(EN)):
            if name.endswith(".json"):
                with open(os.path.join(EN, name), encoding="utf-8") as fh:
                    for k, v in json.load(fh)["a"].items():
                        cls.arts.setdefault(int(k), v)

    def test_every_article_as_its_head(self):
        marked = missing = 0
        wrong = []
        for aid, a in sorted(self.arts.items()):
            head = _head_mentions(aid)
            if head is None:
                missing += 1
                continue
            got = _mentions(a[5], a[6] if len(a) > 6 else None)
            marked += bool(got)
            if got != head:
                wrong.append((aid, head, got))
        self.assertEqual(wrong[:10], [], "%d articles whose index mentions differ from the head (%s)"
                         % (len(wrong), OUT))
        self.assertLess(missing, 5, OUT)
        self.assertGreater(marked, 50, "only %d articles with marks in %s" % (marked, OUT))

    def test_the_example(self):
        q, aid, word = EXAMPLE
        sh = B.EnglishIndex(os.path.join(OUT, "index"))
        ids = [m["id"] for m in sh.matches(q)]
        self.assertIn(aid, ids)
        self.assertGreater(len(ids), 1)
        a = self.arts[aid]
        self.assertGreater(len(a), 6, "%s %d: no marks (%s)" % (q, aid, OUT))
        self.assertEqual(_mentions(a[5], a[6]), word)


if __name__ == "__main__":
    unittest.main()
