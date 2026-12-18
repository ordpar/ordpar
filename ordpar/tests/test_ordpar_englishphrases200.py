# -*- coding: utf-8 -*-
"""Site decisions 200, its follow-up: the English search finds a fixed expression by its English
set phrases. A fixed expression shows no summary gloss on the site, so its set phrases (the
"Eng. phrase" boxes on its page, the library's `idiom` on a sense or a subsense) are its units
and its keys in the English index instead. The build side and the script.

Pinned:

* **the library pass** (`build_index.set_phrases`, `library_pass`): a fixed expression's set
  phrases in sense order, each sense's own before its subsenses', a repeated string once, as
  `phrases`; its stored summary gloss is not read (`en` absent, `gloss` false); an ordinary row
  keeps its gloss as `en` and has no `phrases`;
* **the index** (`english_index`, `english_files`, `english_tails`, `english_pool`): each set
  phrase is one unit and one equivalent, never cut at a comma or a semicolon; its key is made by
  the gloss's rules (a leading *to*, *a*, *an*, *the* dropped, brackets and their contents
  dropped, edge punctuation trimmed, "…" kept); its span is the whole unit; a key of two or more
  words is filed under each word's letter; a one-word key reaches the tails files; every key
  joins the English Random pool; the shard's shape is the gloss's (six elements an article,
  five an entry);
* **the script** (`lookup.js` `englishLookup` and `ordparSearch.englishGloss`, under bun or node
  with a stand-in document): a search for a comma phrase finds it whole and draws it as one
  bold span;
* **over the build** (`ordpar/out/`, or `ORDPAR_TEST_OUT`; skipped without an English index):
  every fixed expression the index reaches has as its units exactly its set phrases (so no
  stored summary gloss of one is a unit), every set phrase is a key that leads to it, the
  fixed expressions with no set phrase are not indexed, and *yesterday morning* finds
  *i går morges* (106736) and *lock, stock and barrel* finds its phrase whole.

Against the deploy clone of the live site (`ORDPAR_TEST_OUT` the clone, build 9b4044a087fa) the
build checks fail: no fixed expression is in the English index. Reads `articles.jsonl` for the set phrases. Stdlib unittest.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ordpar"))

import build_index as B  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
EN = os.path.join(OUT, "index", "en")
LIBRARY = os.path.join(ROOT, "articles.jsonl")
SITE = os.path.join(ROOT, "ordpar", "site")
RUNNER = shutil.which("bun") or shutil.which("node")

#: The build's examples: a query, the fixed expression it finds, its unit.
YESTERDAY = ("yesterday morning", 106736, "yesterday morning")
LOCK = ("lock, stock and barrel", "lock, stock and barrel")


def _sense(idiom=None, subs=()):
    return {"defn": "x", "no": ["x"], "en": ["x"], "idiom": idiom,
            "subs": [{"defn": "y", "no": ["y"], "en": ["y"], "idiom": s, "ex": [], "comp": []}
                     for s in subs], "ex": [], "comp": []}


FIXED = {"id": 1, "lemmas": [{"form": "med rubb og stubb"}], "pos_en": "fixed expression",
         "summary": {"gloss": ["completely, the lot"]},
         "senses": [_sense("lock, stock and barrel", ["the whole lot", "lock, stock and barrel"]),
                    _sense(None, ["root and branch"]), _sense("the whole lot")]}
PLAIN = {"id": 2, "lemmas": [{"form": "hus"}], "pos_en": "noun",
         "summary": {"gloss": ["house"]}, "senses": [_sense()]}
BARE = {"id": 3, "lemmas": [{"form": "i alt"}], "pos_en": "fixed expression",
        "senses": [_sense()]}

LIB = {
    1: {"phrases": ["lock, stock and barrel", "the whole lot", "root and branch"]},
    2: {"en": ["house, home"]},
    3: {"phrases": ["the more …, the more …"]},
    4: {"phrases": ["to have time for (someone)", "(only) just enough time"]},
    5: {"phrases": ["to let oneself be ..."]},
    6: {"phrases": ["goodbye"]},
    7: {"phrases": ["once bitten; twice shy"]},
}
WORDS = {1: ["med rubb og stubb", 0, "EXPR"], 2: ["hus", 0, "NOUN"], 3: ["jo … desto", 0, "EXPR"],
         4: ["ha tid til", 0, "EXPR"], 5: ["la seg", 0, "EXPR"], 6: ["ha det", 0, "EXPR"],
         7: ["brent barn", 0, "EXPR"]}
BANDS = {"hus": 11}


class TheLibraryPass(unittest.TestCase):

    def test_set_phrases_in_sense_order_once_each(self):
        self.assertEqual(B.set_phrases(FIXED),
                         ["lock, stock and barrel", "the whole lot", "root and branch"])
        self.assertEqual(B.set_phrases(BARE), [])
        self.assertEqual(B.set_phrases({}), [])

    def test_library_pass(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "articles.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                for r in (FIXED, PLAIN, BARE):
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            _ids, lite = B.library_pass(path)
        self.assertEqual(lite[1]["phrases"], B.set_phrases(FIXED))
        self.assertNotIn("en", lite[1])                 # the stored summary gloss is not read
        self.assertFalse(lite[1]["gloss"])              # nor counted (the Norwegian Random pool)
        self.assertEqual(lite[2]["en"], ["house"])
        self.assertNotIn("phrases", lite[2])
        self.assertNotIn("phrases", lite[3])            # no set phrase: nothing to index
        self.assertNotIn("en", lite[3])


class TheIndex(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.idx = B.english_index(LIB, WORDS, BANDS, list(LIB))

    def test_one_unit_one_equivalent_each(self):
        a, k = self.idx["a"], self.idx["k"]
        self.assertEqual(a[1][5], ["lock, stock and barrel", "the whole lot", "root and branch"])
        self.assertEqual(k["lock, stock and barrel"], [[1, 1, 1, 0, 22]])
        self.assertEqual(k["whole lot"], [[1, 2, 1, 0, 13]])
        self.assertEqual(k["root and branch"], [[1, 3, 1, 0, 15]])
        self.assertNotIn("lock", k)                      # never cut at a comma
        self.assertNotIn("stock and barrel", k)
        self.assertEqual(k["once bitten; twice shy"], [[7, 1, 1, 0, 22]])   # nor at a semicolon
        self.assertNotIn("twice shy", k)
        # the gloss's own units are still cut
        self.assertEqual(sorted(e for e in k if e in ("house", "home")), ["home", "house"])

    def test_keys_by_the_gloss_rules(self):
        k = self.idx["k"]
        self.assertIn("more …, the more …", k)           # "the" dropped, "…" kept
        self.assertIn("have time for", k)                # "to" and the bracket dropped
        self.assertEqual(k["have time for"], [[4, 1, 1, 0, 26]])   # the span is the whole unit
        self.assertIn("just enough time", k)             # a leading bracket dropped
        self.assertIn("let oneself be", k)               # the trailing dots trimmed
        self.assertEqual(self.idx["a"][4][5],
                         ["to have time for (someone)", "(only) just enough time"])

    def test_files_tails_pool(self):
        files = B.english_files(self.idx, 100)
        for L in ("l", "s", "a", "b"):                   # every word's letter
            self.assertIn("lock, stock and barrel", files[L]["e"], L)
        self.assertEqual(files["l"]["c"], 7)
        tails = B.english_tails(self.idx)
        self.assertTrue(any("goodbye" in t["e"] for t in tails.values()))
        self.assertFalse(any("lock, stock and barrel" in t["e"] for t in tails.values()))
        pool = [w for ws in B.english_pool(self.idx).values() for w in ws]
        for w in ("lock, stock and barrel", "whole lot", "goodbye", "have time for"):
            self.assertIn(w, pool)
        self.assertEqual(self.idx["stats"]["phrased"], 6)
        self.assertEqual(self.idx["stats"]["phrase_units"], 9)
        self.assertEqual(self.idx["stats"]["glossed"], 1)

    def test_the_shape_is_the_gloss_shape(self):
        for sh in B.english_files(self.idx, 100).values():
            for v in sh["a"].values():
                self.assertEqual(len(v), 6, v)
                self.assertIsInstance(v[5], list)
            for es in sh["e"].values():
                for e in es:
                    self.assertEqual(len(e), 5, e)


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

HIT = '<span class="ordpar-en-hit">%s</span>'
SEP = '<span class="ordpar-gsep"> · </span>'


class TheScript(unittest.TestCase):

    def test_a_comma_phrase_found_whole_and_drawn_bold(self):
        if not RUNNER:
            self.skipTest("no bun or node on PATH")
        files = B.english_files(B.english_index(LIB, WORDS, BANDS, list(LIB)), 100)
        tmp = tempfile.mkdtemp()
        try:
            script = os.path.join(tmp, "run200en.js")
            with open(script, "w", encoding="utf-8") as fh:
                fh.write(_STUB + """
const M = require(%s), L = M.ordparLookup, S = M.ordparSearch;
const SHARDS = %s;
L.setLoader(name => { const m = /^en\\/([^/]+)\\.json$/.exec(name); return m && SHARDS[m[1]] ? JSON.parse(JSON.stringify(SHARDS[m[1]])) : null; });
const draw = (units, spans, marks) => { const r = new N('root'); S.englishGloss(r, units, spans, marks); return r.html; };
(async () => {
  const got = [];
  for (const q of ['lock, stock and barrel', 'whole lot', 'lock']) {
    const res = await L.englishLookup(q);
    got.push(res.matches.map(m => [m.id, draw(m.article.units, m.spans, m.article.marks)]));
  }
  process.stdout.write(JSON.stringify(got));
})().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
""" % (json.dumps(os.path.join(SITE, "lookup.js")), json.dumps(files)))
            res = subprocess.run([RUNNER, script], capture_output=True, timeout=120)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(res.returncode, 0, res.stderr.decode("utf-8", "replace"))
        got = json.loads(res.stdout.decode("utf-8"))
        row = HIT % "lock, stock and barrel" + SEP + "the whole lot" + SEP + "root and branch"
        self.assertEqual(got[0], [[1, row]])
        self.assertEqual(got[1], [[1, "lock, stock and barrel" + SEP + HIT % "the whole lot"
                                   + SEP + "root and branch"]])
        self.assertEqual(got[2], [])                      # one word of the phrase is not a key


# --- over the build -------------------------------------------------------------------------

def _fixed_rows():
    rows = {}
    with open(LIBRARY, encoding="utf-8") as fh:
        for line in fh:
            if '"fixed expression"' not in line:
                continue
            r = json.loads(line)
            if r.get("pos_en") == "fixed expression":
                rows[r["id"]] = r
    return rows


class OverTheBuild(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.isdir(EN):
            raise unittest.SkipTest("no English index in %s" % OUT)
        if not os.path.exists(LIBRARY):
            raise unittest.SkipTest("no library")
        cls.shards, cls.arts = {}, {}
        for name in sorted(os.listdir(EN)):
            if name.endswith(".json"):
                with open(os.path.join(EN, name), encoding="utf-8") as fh:
                    sh = json.load(fh)
                cls.shards[name[:-5]] = sh
                for k, v in sh["a"].items():
                    cls.arts.setdefault(int(k), v)
        with open(os.path.join(OUT, "index", "translated.json"), encoding="utf-8") as fh:
            tr = json.load(fh)
        cls.translated = set(tr["ids"] if isinstance(tr, dict) else tr)
        cls.fixed = _fixed_rows()

    def test_every_reachable_fixed_expression_by_every_phrase(self):
        reach = {i: B.set_phrases(r) for i, r in self.fixed.items()
                 if i in self.translated and B.set_phrases(r)}
        missing = sorted(i for i in reach if i not in self.arts)
        self.assertLess(len(missing), 5, "%d of %d translated fixed expressions with a set phrase "
                        "not in the English index of %s, the first %s"
                        % (len(missing), len(reach), OUT, missing[:10]))
        wrong = []
        for i, phrases in sorted(reach.items()):
            if i not in self.arts:
                continue
            for p in phrases:
                k, kind = B.en_key_of(p)
                sh = self.shards.get(B.en_letter(k)) or {}
                if kind != "eq" or i not in [e[0] for e in sh.get("e", {}).get(k, [])]:
                    wrong.append((i, p, k))
        self.assertEqual(wrong[:10], [], "%d set phrases that are no key to their row" % len(wrong))

    def test_units_are_the_set_phrases_and_never_the_gloss(self):
        wrong = []
        for i, r in self.fixed.items():
            a = self.arts.get(i)
            if a is None:
                continue
            if a[5] != [" ".join(p.split()).strip() for p in B.set_phrases(r)]:
                wrong.append((i, a[5], B.set_phrases(r), (r.get("summary") or {}).get("gloss")))
        self.assertEqual(wrong[:10], [], "%d fixed expressions whose units are not their set "
                         "phrases" % len(wrong))

    def test_no_set_phrase_not_indexed(self):
        bare = [i for i, r in self.fixed.items() if not B.set_phrases(r) and i in self.arts]
        self.assertEqual(bare[:10], [])

    def test_the_examples(self):
        sh = B.EnglishIndex(os.path.join(OUT, "index"))
        q, aid, unit = YESTERDAY
        got = {m["id"]: m for m in sh.matches(q)}
        self.assertIn(aid, got, "%s: %s in %s" % (q, sorted(got), OUT))
        u = self.arts[aid][5][got[aid]["unit"] - 1]
        self.assertEqual(u, unit)
        self.assertIn([got[aid]["unit"], 0, len(unit)], got[aid]["spans"])
        q, unit = LOCK
        ms = sh.matches(q)
        self.assertTrue(ms, "%s: nothing in %s" % (q, OUT))
        for m in ms:
            self.assertIn(unit, self.arts[m["id"]][5])


if __name__ == "__main__":
    unittest.main()
