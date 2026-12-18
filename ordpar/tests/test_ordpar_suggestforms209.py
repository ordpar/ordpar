# -*- coding: utf-8 -*-
"""Site decisions 209 (Robin, 2026-12-07, his pick in the style lab `suggestforms.html`): inflected
forms in the Norwegian search's suggestions — the rows, their twin, their sections, their look and
History.

* **The rows** (`lookup.js` `suggest` / `addFormRows`, its twin `build_index.py` `Index.suggest` /
  `form_rows`), over a synthetic index (`build_index.write_index`) and, where there is a build,
  over the real one (`ordpar/out/index`) on the lab's examples:
  - **rule 1**: a text spelled as an inflected form and as no headword puts the form's row at the
    TOP (*gikk*, *menn*, *tær*, *hender*, *fingerspitzgefuhlen* through the accent fold to
    *fingerspitzgefühlen*, *gikk* with a trailing space), taking one of the 20 rows (*menn*: still 20);
  - **forms at the bottom**: the forms continuing the text after the headwords, in the rows left
    free only (*husen*, *gik*; never pushing a headword off: *hus* keeps its 20 headwords);
  - **the set phrases after the forms** when no space is typed (*bare*, *gå*), giving way where not
    all fit; a trailing space keeps today's order (the word, its phrases, the rest), the forms after;
  - **one row per article**: a one-article form row whose article already has a row is left out,
    rule 1's too (*tenk* beside *tenke*); a form spelled as a headword is never a form row (*hus*);
    a form of several articles keeps its row;
  - a form row is `{word, ids, translated, pos: '', form: 'top' | 'bottom', heads: [{w,
    translated}]}`, its headwords each once, by their first spelling, in the stored order;
  - the JavaScript and the Python give the same rows, on the examples and on up to 300 more prefixes.
* **The sections** (`suggestSections`): the rule-1 row first, the headword rows sectioned as before,
  the form rows their own section (`fstart`, `fend`), never in the "Norwegian only" one, the rows
  after them last.
* **The look** (`shell.js`, `shell.css`, the strings): the group named "Inflected forms" as the
  "Norwegian only" one is (no visible label or rule since site decisions 210); the side "inflected form of" and the
  headwords, semibold, in the accent where translated, joined by " · ", at most three, then
  " · …" (`formOf`), shared with the similar words' form row (`lookup.js` `formRow`) and History;
  the form's word in the text colour; a form row searches the form (`pickWord`).
* **History** (Robin approved the brief's item, 2026-12-07): a search that found only inflected
  forms is recorded as the form typed, `{q, n: 0}` (`recordSearch`); `personal.js` keeps such an
  entry (never an English one with `n` 0); its row drawn by `fillFormSide`.

The browser half is `test_ordpar_browser_suggestforms209.py`. `ORDPAR_TEST_ROOT` names another
copy of the repository (`git archive HEAD ordpar` unpacked) to show these failing on the code
before the change. Stdlib unittest; the JavaScript runs under bun (or node), skipped without one.
"""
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
REPO = os.path.dirname(os.path.dirname(HERE))
ROOT = os.environ.get("ORDPAR_TEST_ROOT") or REPO
ORDPAR = os.path.join(ROOT, "ordpar")
SITE = os.path.join(ORDPAR, "site")
sys.path.insert(0, ORDPAR)

import build_index as B  # noqa: E402

#: the real build's index (the lab's examples); `ORDPAR_TEST_OUT` names another built folder
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(REPO, "ordpar", "out")
INDEX = os.path.join(OUT, "index")
BUILT = os.path.exists(os.path.join(INDEX, "translated.json"))


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def _runner():
    r = shutil.which("bun") or shutil.which("node")
    if not r:
        raise unittest.SkipTest("no bun/node on PATH")
    return r


def _js(tmp, body):
    script = os.path.join(tmp, "run209.js")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(body)
    res = subprocess.run([_runner(), script], capture_output=True, timeout=300)
    if res.returncode != 0:
        raise AssertionError(res.stderr.decode("utf-8", "replace"))
    return json.loads(res.stdout.decode("utf-8"))


SUGGEST_JS = r"""const fs = require('fs'), path = require('path');
const L = require(%(lookup)s).ordparLookup;
L.setLoader(n => { const p = path.join(%(index)s, n); return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null; });
(async () => { const out = [];
  for (const [q, n] of %(qs)s) {
    const items = await L.suggest(q, n || undefined);
    out.push(items.map(s => [s.word, !!s.translated, s.form || '', (s.heads || []).map(h => [h.w, !!h.translated])]));
  }
  process.stdout.write(JSON.stringify(out)); })().catch(e => { console.error(e); process.exit(1); });
"""


def js_rows(tmp, index, qs):
    """`lookup.js` `suggest` for each (text, limit): [[word, translated, form, [[head, tr]]]]."""
    return _js(tmp, SUGGEST_JS % {"lookup": json.dumps(os.path.join(SITE, "lookup.js")),
                                  "index": json.dumps(index), "qs": json.dumps(qs, ensure_ascii=False)})


def py_rows(idx, qs):
    out = []
    for q, n in qs:
        rows = idx.suggest(q, n) if n else idx.suggest(q)
        out.append([[r["word"], bool(r["translated"]), r.get("form", ""),
                     [[h["w"], bool(h["translated"])] for h in r.get("heads", [])]] for r in rows])
    return out


def _art(aid, lemma, pos, hg=0, forms=()):
    return {"id": aid, "data": {"lemmas": [{
        "lemma": lemma, "hgno": hg,
        "paradigm_info": [{"tags": [pos], "inflection": [{"word_form": f} for f in forms]}]}]}}


ROWS = [
    _art(1, "gå", "VERB", forms=["gikk", "gått", "går"]),
    _art(2, "gåte", "NOUN", forms=["gåta", "gåtene"]),
    _art(3, "gås", "NOUN", forms=["gjess", "gåsa"]),
    _art(4, "gå på", "EXPR"),
    _art(5, "gå ut", "EXPR"),
    _art(6, "tå", "NOUN", forms=["tær", "tærne"]),
    _art(7, "tære", "VERB", forms=["tær", "tærte"]),
    _art(9, "hus", "NOUN", forms=["huset", "husene"]),
    _art(10, "huse", "VERB", forms=["hus", "huset", "husende"]),
    _art(12, "gjære", "VERB", forms=["gjærte", "gåret"]),
    _art(13, "tenke", "VERB", forms=["tenk", "tenkte"]),
    _art(14, "gründer", "NOUN", forms=["gründeren"]),
]
TRANSLATED = [1, 2, 4, 6, 9, 10, 12, 13]


def W(rows):
    return [r[0] for r in rows]


class Rows209(unittest.TestCase):
    """The rules over a synthetic index, the JavaScript and its Python twin alike."""

    CASES = [("gikk", 0), ("gikk ", 0), ("gåt", 0), ("gå", 0), ("gå", 5), ("gå", 3), ("gå ", 0),
             ("tær", 0), ("tær", 1), ("hus", 0), ("husen", 0), ("tenk", 0), ("grunderen", 0),
             ("gründeren", 0), ("t", 0), ("g", 0), ("gjæ", 0)]

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        mirror = os.path.join(cls.tmp, "mirror.jsonl")
        with open(mirror, "w", encoding="utf-8") as fh:
            for r in ROWS:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        heads, forms, words = B.build_tables(mirror, None, {})
        B.write_index(cls.tmp, heads, forms, words, TRANSLATED, {})
        cls.index = os.path.join(cls.tmp, "index")
        cls.py = dict(zip(cls.CASES, py_rows(B.Index(cls.index), cls.CASES)))
        try:
            cls.js = dict(zip(cls.CASES, js_rows(cls.tmp, cls.index, cls.CASES)))
        except unittest.SkipTest:
            cls.js = None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def both(self, q, n=0):
        got = [self.py[(q, n)]]
        if self.js is not None:
            got.append(self.js[(q, n)])
        return got

    def test_rule_1_the_form_at_the_top(self):
        for rows in self.both("gikk"):
            self.assertEqual(rows, [["gikk", True, "top", [["gå", True]]]])
        for rows in self.both("gikk "):                 # a trailing space: the same
            self.assertEqual(W(rows), ["gikk"])
            self.assertEqual(rows[0][2], "top")

    def test_rule_1_through_the_accent_fold(self):
        for rows in self.both("grunderen"):
            self.assertEqual(rows, [["gründeren", False, "top", [["gründer", False]]]])

    def test_a_form_of_several_articles_at_the_top_its_headwords_coloured_apart(self):
        for rows in self.both("tær"):
            self.assertEqual(rows[0], ["tær", True, "top", [["tå", True], ["tære", False]]])
            self.assertEqual(W(rows), ["tær", "tære", "tærne"])      # tærte: tære has a row
            self.assertEqual(rows[2][2], "bottom")

    def test_rule_1_takes_a_row_the_cap_holds(self):
        for rows in self.both("tær", 1):
            self.assertEqual(W(rows), ["tær"])

    def test_forms_at_the_bottom_in_free_rows(self):
        for rows in self.both("gåt"):
            # gåte's own forms are left out (it has a row); gått is gå's, which has none here
            self.assertEqual(rows, [["gåte", True, "", []], ["gått", True, "bottom", [["gå", True]]]])
        for rows in self.both("husen"):
            self.assertEqual([(r[0], r[2]) for r in rows], [("husene", "bottom"), ("husende", "bottom")])

    def test_set_phrases_after_the_forms(self):
        for rows in self.both("gå"):
            self.assertEqual(W(rows), ["gå", "gåte", "gås", "gåret", "gå på", "gå ut"])
            self.assertEqual([r[2] for r in rows], ["", "", "", "bottom", "", ""])

    def test_the_phrases_give_way_never_the_headwords(self):
        for rows in self.both("gå", 5):
            self.assertEqual(W(rows), ["gå", "gåte", "gås", "gåret", "gå på"])
        for rows in self.both("gå", 3):
            self.assertEqual(W(rows), ["gå", "gåte", "gås"])

    def test_a_trailing_space_keeps_todays_order_the_forms_after(self):
        for rows in self.both("gå "):
            self.assertEqual(W(rows), ["gå", "gå på", "gå ut", "gåte", "gås", "gåret"])

    def test_one_row_per_article_rule_1_too(self):
        for rows in self.both("tenk"):
            self.assertEqual(W(rows), ["tenke"])

    def test_a_form_spelled_as_a_headword_is_never_a_form_row(self):
        for rows in self.both("hus"):
            # *hus* is a form of *huse* and a headword: no form row; *huset* (two articles) is
            self.assertEqual([(r[0], r[2]) for r in rows], [("hus", ""), ("huse", ""), ("huset", "bottom")])
            self.assertEqual(rows[2][3], [["hus", True], ["huse", True]])

    def test_javascript_and_python_agree(self):
        if self.js is None:
            self.skipTest("no bun/node on PATH")
        for case in self.CASES:
            self.assertEqual(self.js[case], self.py[case], case)


class Sections209(unittest.TestCase):

    def sections(self, items, typed):
        tmp = tempfile.mkdtemp()
        try:
            return _js(tmp, """const L = require(%s).ordparLookup;
const r = L.suggestSections(%s, %s);
process.stdout.write(JSON.stringify({ rows: r.rows.map(x => x.word), start: r.start, end: r.end,
  fstart: r.fstart === undefined ? null : r.fstart, fend: r.fend === undefined ? null : r.fend }));""" % (
                json.dumps(os.path.join(SITE, "lookup.js")), json.dumps(items, ensure_ascii=False),
                json.dumps(typed, ensure_ascii=False)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def row(self, w, tr, form=None, n=1):
        r = {"word": w, "translated": tr, "ids": list(range(n))}
        if form:
            r["form"] = form
        return r

    def test_the_form_rows_their_own_section(self):
        items = [self.row("hend", True, "top"), self.row("hende", True), self.row("hendig", True),
                 self.row("hendt", False), self.row("hendel", False),
                 self.row("hender", True, "bottom"), self.row("henda", False, "bottom"),
                 self.row("hende seg", True)]
        got = self.sections(items, "hend")
        self.assertEqual(got["rows"], [r["word"] for r in items])
        self.assertEqual((got["start"], got["end"]), (3, 5))           # Norwegian only: hendt, hendel
        self.assertEqual((got["fstart"], got["fend"]), (5, 7))         # never in it: henda
        self.assertEqual(got["rows"][7], "hende seg")

    def test_no_form_rows_no_form_section(self):
        got = self.sections([self.row("hus", True), self.row("huske", True)], "hus")
        self.assertEqual((got["fstart"], got["fend"]), (None, None))

    def test_a_trailing_space_groups_the_headwords_only(self):
        items = [self.row("ha", True), self.row("ha bo", False), self.row("ha det", True),
                 self.row("hade", True, "bottom")]
        got = self.sections(items, "ha ")
        self.assertEqual(got["rows"], ["ha", "ha det", "ha bo", "hade"])
        self.assertEqual((got["fstart"], got["fend"]), (3, 4))


@unittest.skipUnless(BUILT, "no build (ordpar/out/index)")
class Examples209(unittest.TestCase):
    """The lab's examples over the real index (the build), the JavaScript and the Python."""

    EXAMPLES = ["gikk", "menn", "husen", "gik", "tær", "hus", "tenk", "grunderen", "bare", "hender",
                "gikk ", "fingerspitzgefuhlen"]

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.idx = B.Index(INDEX)
        # up to 300 more prefixes: 2 to 5 letters of forms drawn from 60 shards, fixed by the seed
        rnd = random.Random(209)
        names = sorted(n for n in os.listdir(INDEX) if n.endswith(".json") and n[0].isalpha()
                       and "-top" not in n and n not in ("translated.json", "labels.json", "random.json",
                                                          "random-en.json", "index.json"))
        more = set()
        for n in rnd.sample(names, 60):
            forms = sorted(json.loads(_read(INDEX, n)).get("forms", {}))
            for f in rnd.sample(forms, min(5, len(forms))):
                more.add(f[:rnd.randint(2, 5)])
        cls.more = sorted(more)[:300]
        cls.cases = [(q, 0) for q in cls.EXAMPLES + cls.more]
        cls.py = dict(zip(cls.cases, py_rows(cls.idx, cls.cases)))
        try:
            cls.js = dict(zip(cls.cases, js_rows(cls.tmp, INDEX, cls.cases)))
        except unittest.SkipTest:
            cls.js = None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def rows(self, q):
        return self.py[(q, 0)]

    def forms(self, rows, place):
        return [r for r in rows if r[2] == place]

    def test_gikk_and_gikk_with_a_space(self):
        for q in ("gikk", "gikk "):
            rows = self.rows(q)
            self.assertEqual(rows[0][:3], ["gikk", True, "top"], q)
            self.assertEqual(rows[0][3][0][0], "gå", q)

    def test_menn_rule_1_takes_the_last_row(self):
        rows = self.rows("menn")
        self.assertEqual(rows[0][:3], ["menn", True, "top"])
        self.assertEqual([h[0] for h in rows[0][3]], ["mann"])
        self.assertEqual(len(rows), 20)
        self.assertEqual(self.forms(rows, "bottom"), [])

    def test_husen_forms_only(self):
        rows = self.rows("husen")
        self.assertTrue(rows)
        self.assertTrue(all(r[2] == "bottom" for r in rows), rows)
        self.assertIn("husene", W(rows))

    def test_gik_the_form_after_the_headwords(self):
        rows = self.rows("gik")
        self.assertEqual(rows[-1][:3], ["gikk", True, "bottom"])
        self.assertTrue(all(r[2] == "" for r in rows[:-1]), rows)

    def test_taer_two_headwords(self):
        rows = self.rows("tær")
        self.assertEqual(rows[0][:3], ["tær", True, "top"])
        self.assertEqual(sorted(h[0] for h in rows[0][3]), ["tå", "tære"])

    def test_hus_and_tenk_no_form_row(self):
        for q in ("hus", "tenk"):
            rows = self.rows(q)
            self.assertEqual([r for r in rows if r[2]], [], q)
        self.assertEqual(len(self.rows("hus")), 20)

    def test_fingerspitzgefuhlen_through_the_accent_fold(self):
        # an untranslated form row through the accent fold: the lab's grunderen until the library of
        # 2026-12-09, when gründer was translated; then tekgrunderen until the library of 2026-12-15,
        # when tekgründer (136629) was translated; fingerspitzgefühl (128881), a rare loanword, has
        # no library row, is not on the admitted list and is cited by no article in the library
        self.assertEqual(self.rows("fingerspitzgefuhlen")[0][:3],
                         ["fingerspitzgefühlen", False, "top"])

    def test_bare_the_phrases_after_the_forms(self):
        rows = self.rows("bare")
        kinds = ["form" if r[2] else "phrase" if " " in r[0] else "head" for r in rows]
        self.assertIn("form", kinds)
        self.assertIn("phrase", kinds)
        last_form = max(i for i, k in enumerate(kinds) if k == "form")
        first_phrase = min(i for i, k in enumerate(kinds) if k == "phrase")
        self.assertLess(last_form, first_phrase, rows)
        self.assertLessEqual(len(rows), 20)

    def test_hender_at_the_top(self):
        rows = self.rows("hender")
        self.assertEqual(rows[0][:3], ["hender", True, "top"])
        self.assertEqual(sorted(h[0] for h in rows[0][3]), ["hende", "hånd"])

    def test_every_form_row_one_article_once(self):
        for (q, _), rows in self.py.items():
            seen = set()
            ids = {}
            for r in self.idx.suggest(q):
                if r.get("form") and len(r["ids"]) == 1:
                    self.assertNotIn(r["ids"][0], seen, q)
                    seen.add(r["ids"][0])
            self.assertLessEqual(len(rows), 20, q)

    def test_javascript_and_python_agree(self):
        if self.js is None:
            self.skipTest("no bun/node on PATH")
        bad = [c for c in self.cases if self.js[c] != self.py[c]]
        self.assertEqual(bad, [])
        self.assertGreater(sum(1 for c in self.cases if any(r[2] for r in self.py[c])), 40)


class Look209(unittest.TestCase):
    """What can be pinned outside a browser; the browser test draws it."""

    @classmethod
    def setUpClass(cls):
        cls.shell = _read(SITE, "shell.js")
        cls.css = _read(SITE, "shell.css")
        cls.lookup = _read(SITE, "lookup.js")
        cls.strings = json.loads(_read(SITE, "strings", "en.json"))

    def test_the_label(self):
        self.assertEqual(self.strings["suggest.forms"], "Inflected forms")
        # the group's name; visually hidden since site decisions 210
        self.assertIn("if (i === sec.fstart) { host = group('ordpar-option-forms', 'ordpar-option-formslabel', "
                      "t('suggest.forms')); }", self.shell)

    def test_one_formof_for_every_form_row(self):
        f = self.shell[self.shell.index("  function formOf("):self.shell.index("  function formHeads(")]
        self.assertIn("t('similar.formOf')", f)
        self.assertIn(r"'ordpar-gsep', ' \u00b7 '", f)
        self.assertIn("is-translated", f)
        self.assertIn("formOf(line, item.heads);", self.shell)           # the dropdown
        self.assertIn("S.formOf(text, heads);", self.lookup)              # the similar words
        self.assertNotIn("', \\u2026'", self.lookup[self.lookup.index("  function formRow("):])

    def test_the_colours_and_the_weight(self):
        self.assertRegex(self.css, r"\.ordpar-option-formhead \{ font-weight: 600; \}")
        self.assertRegex(self.css, r"\.ordpar-option-formhead\.is-translated \{ color: var\(--ordpar-accent\); \}")
        self.assertRegex(self.css, r"\.ordpar-option\.ordpar-option-form\.is-translated \.ordpar-option-word "
                                   r"\{ color: var\(--ordpar-text\); \}")

    def test_a_form_row_searches_the_form(self):
        # no line on a form row: `pickWord` gives its word, the form
        self.assertIn("function pickWord(item) { return item.line && item.line.length ? item.line[0].w : item.word; }",
                      self.shell)

    def test_the_class_names_are_mapped(self):
        cmap = json.loads(_read(ORDPAR, "sitegen", "classmap.json"))
        names = {m[0] for m in cmap["map"]} if isinstance(cmap, dict) else set()
        for n in ("ordpar-option-form", "ordpar-option-forms", "ordpar-option-formhead", "ordpar-option-formline"):
            self.assertIn(n, names)


class History209(unittest.TestCase):

    HARNESS = r"""const fs = require('fs'), path = require('path');
const store = {};
globalThis.localStorage = { getItem: k => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } };
const calls = [];
const P = require(%(personal)s);          // the real one, for its entries; the search sees a stand-in
globalThis.ordparPersonal = { recordSearch: (f, t) => { calls.push([f, t]); return true; } };
const M = require(%(lookup)s), L = M.ordparLookup, S = M.ordparSearch;
L.setLoader(name => { const p = path.join(%(index)s, name);
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null; });
(async () => {
  await S.recordSearch('gikk', await L.lookup('gikk'), null, 5);
  await S.recordSearch('gå', await L.lookup('gå'), null, 6);
  const kept = P.parseHistory(JSON.stringify([{q: 'gikk', n: 0, t: 3}, {q: 'go', n: 0, t: 2, en: true},
    {q: 'x', n: -1, t: 1}]));
  P.recordSearch({q: 'tær', n: 0}, 9);
  process.stdout.write(JSON.stringify({ calls, kept, stored: JSON.parse(store.history || '[]') }));
})().catch(e => { console.error(e); process.exit(1); });
"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        mirror = os.path.join(cls.tmp, "mirror.jsonl")
        with open(mirror, "w", encoding="utf-8") as fh:
            for r in ROWS:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        heads, forms, words = B.build_tables(mirror, None, {})
        B.write_index(cls.tmp, heads, forms, words, TRANSLATED, {})
        cls.out = _js(cls.tmp, cls.HARNESS % {
            "lookup": json.dumps(os.path.join(SITE, "lookup.js")),
            "personal": json.dumps(os.path.join(SITE, "personal.js")),
            "index": json.dumps(os.path.join(cls.tmp, "index"))})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_search_that_found_only_forms_is_recorded_as_the_form(self):
        self.assertEqual(self.out["calls"][0], [{"q": "gikk", "n": 0}, 5])
        self.assertEqual(self.out["calls"][1][0]["n"], 1)           # a headword search: as before

    def test_the_entry_is_kept_never_an_english_one(self):
        self.assertEqual(self.out["kept"], [{"q": "gikk", "n": 0, "t": 3}])
        self.assertEqual(self.out["stored"], [{"q": "tær", "n": 0, "t": 9}])

    def test_its_row_is_drawn_as_the_form_rows(self):
        js = _read(SITE, "shell.js")
        self.assertIn("if (e.n === 0) { return fillFormSide(side, e, again); }", js)
        f = js[js.index("  function fillFormSide("):js.index("  function plainSide(")]
        self.assertIn("formOf(g, heads);", f)


if __name__ == "__main__":
    unittest.main()
