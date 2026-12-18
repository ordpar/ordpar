# -*- coding: utf-8 -*-
"""Site decisions 219 (2026-12-15): the heading over a search's inflected-form section.

* **"also"**: a section reads "*{q}* is also an inflected form of:" when an article is listed
  above it on the same page: a headword's article (the results' own section), or an earlier
  inflected-form section; else "*{q}* is an inflected form of:" as before. An empty dictionary
  heading (a form-only search) does not count.
* **Italics**: the searched word in that heading is `<i class="ordpar-searched" lang="nb">`, with
  no quotation marks; every other sentence that quotes the searched word keeps its marks
  ("Could not find “bufer”.", the English search's miss), and the form pages' description stays
  plain text.
* **Two form sections that differ only in capitals** (*Essen* / *essen*): the section spelled as
  typed first; the other after it with only the articles not already listed, dropped when none
  are left; neither spelled as typed (*ESSEN*): both, in the index's order, each article in the
  first section that holds it. The count counts each article once (*a-en* listed one article
  twice and counted it twice).

Pinned over synthetic rows (`build_index.Index.lookup` and `result_count`, and `lookup.js`
`lookup` under bun, which must agree), over `wordpages.main_html` in memory, over the strings,
and, where a build is there (`ordpar/out/` or `ORDPAR_TEST_OUT`), over the built index and pages.
The drawing in the browser: `test_ordpar_browser_inflhead219.py`."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "ordpar"))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import build_index as B  # noqa: E402
from ordpar.sitegen import chrome, wordpages  # noqa: E402

EN = chrome.strings("en")
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
BUILT = os.path.isfile(os.path.join(OUT, "index", "index.json"))
I_RE = r'<i class="ordpar-searched" lang="nb">%s</i>'


def _lemma(w, forms, pos="NOUN"):
    return {"lemma": w, "hgno": 0,
            "paradigm_info": [{"tags": [pos], "inflection": [{"word_form": f} for f in forms]}]}


def _row(aid, lemmas):
    return {"id": aid, "data": {"lemmas": lemmas}}


ROWS = [
    _row(1, [_lemma("ess", ["essen"]), _lemma("Ess", ["Essen"])]),
    _row(2, [_lemma("esse", ["essen"])]),
    _row(3, [_lemma("buffer", ["bufferen"])]),
    _row(4, [_lemma("buff", ["buffer"])]),
    _row(5, [_lemma("gå", ["gikk"], "VERB")]),
    _row(6, [_lemma("NATO-land", ["NATO-landa"]), _lemma("Nato-land", ["Nato-landa"])]),
    _row(7, [_lemma("Nato-land", ["Nato-landa"])]),
    _row(8, [_lemma("A", ["A-en"]), _lemma("a", ["a-en"])]),
]


def groups(res, key="forms"):
    return [(g["form"], sorted(a["id"] for a in g["articles"])) for g in res[key]]


class Synthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="idx219-")
        mirror = os.path.join(cls.tmp, "mirror.jsonl")
        with open(mirror, "w", encoding="utf-8") as fh:
            for r in ROWS:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        stats = {}
        heads, forms, words = B.build_tables(mirror, None, stats)
        B.write_index(cls.tmp, heads, forms, words, [1, 2, 3, 4, 5], stats)
        cls.dir = os.path.join(cls.tmp, "index")
        cls.idx = B.Index(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_typed_small_one_section(self):
        # *essen*: one section (esse, ess I / Ess), no repeat
        self.assertEqual(groups(self.idx.lookup("essen")), [("essen", [1, 2])])
        self.assertEqual(B.result_count(self.idx.lookup("essen")), 2)

    def test_b_typed_capital_first_then_the_rest(self):
        # *Essen*: "Essen" (ess I / Ess) first, then "essen" with esse only
        self.assertEqual(groups(self.idx.lookup("Essen")), [("Essen", [1]), ("essen", [2])])
        self.assertEqual(B.result_count(self.idx.lookup("Essen")), 2)

    def test_c_neither_spelled_as_typed(self):
        # *ESSEN*: both, in the index's order, each article once
        self.assertEqual(groups(self.idx.lookup("ESSEN")), [("Essen", [1]), ("essen", [2])])
        # *nato-landa*: both spellings capitalised; NATO-landa first (the index's order)
        self.assertEqual(groups(self.idx.lookup("nato-landa")),
                         [("NATO-landa", [6]), ("Nato-landa", [7])])
        self.assertEqual(B.result_count(self.idx.lookup("nato-landa")), 2)
        self.assertEqual(groups(self.idx.lookup("Nato-landa")), [("Nato-landa", [6, 7])])

    def test_d_second_section_dropped_and_count_once(self):
        # *a-en*: the one article A / a listed once and counted once (it was twice)
        self.assertEqual(groups(self.idx.lookup("a-en")), [("a-en", [8])])
        self.assertEqual(groups(self.idx.lookup("A-en")), [("A-en", [8])])
        self.assertEqual(B.result_count(self.idx.lookup("a-en")), 1)

    def test_e_headword_and_form_unchanged(self):
        res = self.idx.lookup("buffer")
        self.assertEqual(groups(res, "heads"), [("buffer", [3])])
        self.assertEqual(groups(res), [("buffer", [4])])
        self.assertEqual(B.result_count(res), 2)

    def test_f_lookup_js_agrees(self):
        runner = shutil.which("bun") or shutil.which("node")
        if not runner:
            self.skipTest("no bun/node on PATH")
        queries = ["essen", "Essen", "ESSEN", "nato-landa", "Nato-landa", "NATO-landa", "a-en",
                   "A-en", "buffer", "gikk", " Essen "]
        script = os.path.join(self.tmp, "run.js")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write("""
const fs = require('fs'), path = require('path');
const L = require(%s).ordparLookup;
const dir = %s;
L.setLoader(n => { const p = path.join(dir, n); return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null; });
(async () => { const out = {};
  for (const q of %s) { const r = await L.lookup(q);
    const g = k => r[k].map(x => [x.form, x.articles.map(a => a.id).sort((a, b) => a - b)]);
    out[q] = [g('heads'), g('forms'), r.count]; }
  process.stdout.write(JSON.stringify(out)); })();
""" % (json.dumps(os.path.join(ROOT, "ordpar", "site", "lookup.js")), json.dumps(self.dir),
                json.dumps(queries, ensure_ascii=False)))
        res = subprocess.run([runner, script], capture_output=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr.decode("utf-8", "replace"))
        js = json.loads(res.stdout.decode("utf-8"))
        for q in queries:
            r = self.idx.lookup(q)
            py = [[list(x) for x in groups(r, "heads")], [list(x) for x in groups(r)], B.result_count(r)]
            self.assertEqual(js[q], py, q)


def _art(aid, word, pos="NOUN", translated=True):
    return {"id": aid, "word": word, "hg": 0, "pos": pos, "translated": translated}


class Heading(unittest.TestCase):
    def html(self, page, word="buffer"):
        return wordpages.main_html(word, page, EN, None)

    def headings(self, t):
        return re.findall(r'<section class="ordpar-inflected"><h2 class="ordpar-section-title">(.*?)</h2>', t)

    def test_a_also_under_a_headword(self):
        page = {"count": 2, "arts": [_art(3, "buffer")], "forms": [("buffer", [_art(4, "buff")])]}
        self.assertEqual(self.headings(self.html(page)),
                         [(I_RE % "buffer") + " is also an inflected form of:"])

    def test_b_no_also_without_one(self):
        page = {"count": 1, "arts": [], "forms": [("gikk", [_art(5, "gå", "VERB")])]}
        self.assertEqual(self.headings(self.html(page, "gikk")),
                         [(I_RE % "gikk") + " is an inflected form of:"])

    def test_c_also_on_a_second_section(self):
        page = {"count": 2, "arts": [], "forms": [("Essen", [_art(1, "ess")]), ("essen", [_art(2, "esse")])]}
        self.assertEqual(self.headings(self.html(page, "Essen")),
                         [(I_RE % "Essen") + " is an inflected form of:",
                          (I_RE % "essen") + " is also an inflected form of:"])

    def test_d_no_quotation_marks_in_the_heading(self):
        page = {"count": 2, "arts": [_art(3, "buffer")], "forms": [("buffer", [_art(4, "buff")])]}
        for h in self.headings(self.html(page)):
            self.assertNotIn("“", h)
            self.assertNotIn("”", h)
            self.assertNotIn("&ldquo;", h)

    def test_e_the_word_escaped(self):
        page = {"count": 1, "arts": [], "forms": [("a<b", [_art(5, "gå", "VERB")])]}
        self.assertIn(I_RE % "a&lt;b", self.html(page, "a<b"))


class Strings(unittest.TestCase):
    def test_a_the_heading_strings(self):
        self.assertEqual(EN["results.inflected"], "{q} is an inflected form of:")
        self.assertEqual(EN["results.inflectedAlso"], "{q} is also an inflected form of:")

    def test_b_other_sentences_keep_their_marks(self):
        self.assertEqual(EN["results.none"].replace("{q}", "bufer"), "Could not find “bufer”.")
        self.assertTrue(EN["results.noneEn"].startswith("“{q}”"), EN["results.noneEn"])
        self.assertIn("“{q}”", EN["results.liveHits"])

    def test_c_the_description_stays_plain(self):
        rows = [dict(_art(5, "gå", "VERB"), label="past")]
        self.assertEqual(wordpages.form_description("gikk", rows, lambda a: "to go", EN, word=True),
                         "gikk: an inflected form of gå, verb (past): to go.")
        # the plain branch (not called by the build) keeps its quotation marks
        self.assertTrue(wordpages.form_description("gikk", rows, lambda a: "to go", EN)
                        .startswith("“gikk” is an inflected form of: gå"))


@unittest.skipUnless(BUILT, "no built index in %s" % OUT)
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = B.Index(os.path.join(OUT, "index"))

    def look(self, q):
        r = self.idx.lookup(q)
        return [(g["form"], [a["word"] for a in g["articles"]]) for g in r["forms"]], B.result_count(r)

    def test_a_essen(self):
        forms, n = self.look("essen")
        self.assertEqual([f for f, _ in forms], ["essen"])
        forms, n2 = self.look("Essen")
        self.assertEqual([f for f, _ in forms], ["Essen", "essen"])
        ids_first = forms[0][1]
        self.assertFalse(set(ids_first) & set(forms[1][1]), forms)
        self.assertEqual(n, n2)

    def test_b_a_en_counted_once(self):
        r = self.idx.lookup("a-en")
        ids = [a["id"] for g in r["forms"] for a in g["articles"]]
        self.assertEqual(len(ids), len(set(ids)), r["forms"])
        self.assertEqual(B.result_count(r), len(set(ids)))

    def test_c_built_pages(self):
        import builtpage
        p = os.path.join(OUT, "bm-en", "buffer", "index.html")
        if not os.path.isfile(p):
            self.skipTest("no /bm-en/buffer/ page")
        with open(p, encoding="utf-8") as f:
            t = builtpage.text(p, f.read())
        self.assertIn((I_RE % "buffer") + " is also an inflected form of:", t)
        p = os.path.join(OUT, "bm-en", "gikk", "index.html")
        with open(p, encoding="utf-8") as f:
            t = builtpage.text(p, f.read())
        self.assertIn((I_RE % "gikk") + " is an inflected form of:", t)
        self.assertNotIn("“gikk”", t)


if __name__ == "__main__":
    unittest.main()
