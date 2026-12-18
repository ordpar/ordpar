#!/usr/bin/env python3
"""Site decisions 208: a Norwegian search's results by CEFR level, A1 first, under the setting that
orders the set phrases (`phraseorder`, "Order of set phrases and search results") — the source
side and the build.

The order (`build_index.py` `shown_order` and its twin `lookup.js` `drawnOrder`): by default the order
the search always had (the translated first, then ordbokene.no's homograph order; an inflected
form's rows in their stored order); with the level boxes on and the setting at "By CEFR level"
(`lookup.js` `levelOrder`) the translated results, the untranslated results and each inflected-form
group's rows are each ordered by the articles' level steps (A1 0, A2 1, B1 2, B2 3, C 4, no level
5), a tie in the order they have by default.

Pins:

* **the shards' data** — `nb_level_digits`: one digit per article of `words`, in the order of the
  ids as numbers (12 after 9), 5 for no level, "" where none has one (the shard then has no `l`);
* **the order on a small shard** — *fly* (fly I, II, IV untranslated at C; III translated A1;
  *fly, flyge* the translated verb at A2): by default *fly, flyge*, III, I, II, IV; by level III,
  *fly, flyge*, I, II, IV; an untranslated A1 article still after the translated; an inflected
  form's rows by level, ties in their stored order; Python and lookup.js agree;
* **the switch** — `levelOrder` true only with `levels` on and `phraseorder` level;
* **compatible both ways** — a newer script reading a shard without `l` keeps the default order
  under either choice; an older script (lookup.js with `nbSteps` blind to `l`, and lookup.js as it
  was at cc03f1f2c where git has it) reading the new shard orders as before;
* **the words** — the setting's title, choices and hint, the presets' line, the Help sentences;
* **over the build** (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names; skipped without one):
  every shard carries `l`, one digit per article of `words`, each the step of `ordpar/levels.tsv`;
  *fly* and *så* by default and by level, and *var*'s inflected-form rows; lookup.js agreeing with
  the Python twin over a set of searches under both choices.

Against today's live build (the deploy clone, through `ORDPAR_TEST_OUT`) the build checks fail: its
shards carry no levels, so the order by level is the default order. The browser side:
`test_ordpar_browser_nborder208.py`. Stdlib unittest; the JavaScript runs under bun (or node),
skipped when neither is on PATH.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORDPAR = os.path.join(ROOT, "ordpar")
SITE = os.path.join(ORDPAR, "site")
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")
INDEX = os.path.join(OUT, "index")
sys.path.insert(0, ROOT)
sys.path.insert(0, ORDPAR)

from ordpar import build_index as B  # noqa: E402
from ordpar.sitegen import levels as levels_mod  # noqa: E402

BUILT = os.path.exists(os.path.join(INDEX, "f-l.json"))
RUNNER = shutil.which("bun") or shutil.which("node")
#: the commit whose lookup.js is the last before the levels reached the shards
OLD_COMMIT = "cc03f1f2c"

#: over the build: search -> (the default order, the order by level), as article ids: the results,
#: then each "is an inflected form of" group's rows.
#: fly: fly I 15540 C, II 15541 C, III 15542 A1, IV 15543 C, fly V / flyge 15544 A2, all translated
#: since 2026-12-09 (until then only III and V, which came first by default as translated).
#: så: så VI 59445 (verb, B2), I 59443 C, II 59444 C, III 114629 A1, IV 115166 A2, V 59446 A1, all
#: translated (II untranslated, and so last by default, until 2026-12-09); its form row se (A1).
#: var: its results do not
#: move (var I, II and III, all C and all translated since 2026-12-11, so in homograph order; until
#: then var III, the one translated, came first); its form rows være (A1), vare IV 66637 (C), vare I
#: 66638 (A2), vade 66098 (C) — by level vare I before vare IV
BUILD_ORDERS = {
    "fly": ({"results": [15544, 15540, 15541, 15542, 15543], "forms": []},
            {"results": [15542, 15544, 15540, 15541, 15543], "forms": []}),
    "så": ({"results": [59445, 59443, 59444, 114629, 115166, 59446], "forms": [["så", [50315]]]},
           {"results": [114629, 59446, 115166, 59445, 59443, 59444], "forms": [["så", [50315]]]}),
    "var": ({"results": [66620, 66621, 66622], "forms": [["var", [69211, 66637, 66638, 66098]]]},
            {"results": [66620, 66621, 66622], "forms": [["var", [69211, 66638, 66637, 66098]]]}),
}
#: searches lookup.js and the Python twin must agree on, under both choices
AGREE = ["fly", "så", "var", "fløy", "by", "to", "finner", "hus", "en", "stille", "fange", "bomber", "rett", "kafe"]


def _js(body, index, lookup=None, settings=None):
    """Run `body` under bun with lookup.js (or `lookup`) loaded, its loader reading `index`, and a
    stand-in `ordparShell` answering `settings`; -> the JSON it prints."""
    if not RUNNER:
        raise unittest.SkipTest("no bun/node on PATH")
    tmp = tempfile.mkdtemp()
    try:
        script = os.path.join(tmp, "run208.js")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write("""const fs = require('fs'), path = require('path');
const L = require(%s).ordparLookup;
const IDX = %s, S = %s;
globalThis.ordparShell = { getSetting: k => S[k] };
L.setLoader(name => { const p = path.join(IDX, name);
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null; });
const out = x => process.stdout.write(JSON.stringify(x));
const ids = list => list.map(a => a.id);
const drawn = (res, lv) => { const d = L.drawnOrder(res, lv);
  return { results: ids(d.done.concat(d.todo)), forms: d.forms.map(g => [g.form, ids(g.articles)]) }; };
(async () => { %s })().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
""" % (json.dumps(lookup or os.path.join(SITE, "lookup.js")), json.dumps(index),
       json.dumps(settings or {}), body))
        res = subprocess.run([RUNNER, script], capture_output=True, timeout=180)
        if res.returncode != 0:
            raise AssertionError(res.stderr.decode("utf-8", "replace"))
        return json.loads(res.stdout.decode("utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _py(idx, q, by_level):
    d = B.shown_order(idx.lookup(q), by_level)
    return {"results": [a["id"] for a in d["done"] + d["todo"]],
            "forms": [[g["form"], [a["id"] for a in g["articles"]]] for g in d["forms"]]}


def _blind_lookup(tmp):
    """lookup.js with `nbSteps` blind to `l` (what a script from before the levels does with a new
    shard: it ignores the key), written to `tmp`; -> its path."""
    with open(os.path.join(SITE, "lookup.js"), encoding="utf-8") as fh:
        src = fh.read()
    head = "  function nbSteps(shard) {"
    assert head in src
    p = os.path.join(tmp, "lookup-blind.js")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(src.replace(head, head + " return null;", 1))
    return p


def _old_lookup(tmp):
    """lookup.js as it was at `OLD_COMMIT`, or None where git does not have it (an export)."""
    try:
        res = subprocess.run(["git", "-C", ROOT, "show", OLD_COMMIT + ":ordpar/site/lookup.js"],
                             capture_output=True, timeout=60)
    except OSError:
        return None
    if res.returncode != 0:
        return None
    p = os.path.join(tmp, "lookup-old.js")
    with open(p, "wb") as fh:
        fh.write(res.stdout)
    return p


# --------------------------------------------------------------------------- a small shard

WORDS = {1: ["fly", 1, "NOUN"], 2: ["fly", 2, "NOUN"], 3: ["fly", 3, "NOUN"], 4: ["fly", 4, "ADV"],
         5: ["fly / flyge", [5, 0], "VERB"], 6: ["flyre", 0, "VERB"], 7: ["flyr", 0, "NOUN"],
         12: ["flyrs", 0, "NOUN"]}
LEVELS = {1: "C", 2: "C", 3: "A1", 4: "C", 5: "A2", 6: "A1", 7: "A1", 12: "B1", 99: "A1"}
TRANSLATED = [3, 5, 6, 12]
#: `flyr` heads 7 (A1, untranslated); it is also a form of 5 (A2), 6 (A1) and 12 (B1), stored in
#: the order 12, 5, 6 (as by frequency)
SHARD = {"k": "f-l", "heads": {"fly": [1, 2, 3, 4, 5], "flyr": [7]},
         "forms": {"flyr": [12, 5, 6]},
         "words": {str(i): WORDS[i] for i in sorted(WORDS)}}


def _write(root, shard):
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "f-l.json"), "wb") as fh:
        fh.write(B.dump(shard))
    with open(os.path.join(root, "translated.json"), "w", encoding="utf-8") as fh:
        json.dump(TRANSLATED, fh)


class TheShards(unittest.TestCase):

    def test_one_digit_per_article_by_id_as_a_number(self):
        # ids 1, 2, 3, 4, 5, 6, 7, 12: C C A1 C A2 A1 A1 B1
        self.assertEqual(B.nb_level_digits(SHARD["words"], LEVELS), "44041002")
        self.assertEqual(B.nb_level_digits({"9": [], "12": [], "10": []}, {9: "A2", 12: "B2"}), "153")

    def test_none_levelled_no_digits(self):
        self.assertEqual(B.nb_level_digits(SHARD["words"], {}), "")
        self.assertEqual(B.nb_level_digits(SHARD["words"], {99: "A1"}), "")

    def test_read_back(self):
        sh = dict(SHARD, l="44041002")
        self.assertEqual(B.nb_steps(sh), {1: 4, 2: 4, 3: 0, 4: 4, 5: 1, 6: 0, 7: 0, 12: 2})
        self.assertIsNone(B.nb_steps(dict(SHARD)))


class TheOrder(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.new = os.path.join(cls.tmp, "new")
        cls.old = os.path.join(cls.tmp, "old")
        _write(cls.new, dict(SHARD, l=B.nb_level_digits(SHARD["words"], LEVELS)))
        _write(cls.old, SHARD)
        cls.N = B.Index(cls.new)
        cls.O = B.Index(cls.old)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_fly(self):
        self.assertEqual(_py(self.N, "fly", False)["results"], [5, 3, 1, 2, 4])
        self.assertEqual(_py(self.N, "fly", True)["results"], [3, 5, 1, 2, 4])

    def test_b_the_translated_still_first(self):
        # flyr heads 7 (A1, untranslated): one result, after nothing; its form rows 12 (B1),
        # 5 (A2), 6 (A1) stored, by level 6, 5, 12
        got = _py(self.N, "flyr", True)
        self.assertEqual(got["results"], [7])
        self.assertEqual(got["forms"], [["flyr", [6, 5, 12]]])
        self.assertEqual(_py(self.N, "flyr", False)["forms"], [["flyr", [12, 5, 6]]])

    def test_c_ties_keep_the_default_order(self):
        arts = [{"id": 1, "step": 4}, {"id": 2, "step": 4}, {"id": 3, "step": 0}, {"id": 4}]
        self.assertEqual([a["id"] for a in B.level_sorted(arts)], [3, 1, 2, 4])

    def test_d_python_and_js_agree(self):
        got = _js("""const r = []; for (const q of ['fly', 'flyr']) { const x = await L.lookup(q);
  r.push([drawn(x, false), drawn(x, true)]); } out(r);""", self.new)
        want = [[_py(self.N, q, False), _py(self.N, q, True)] for q in ("fly", "flyr")]
        self.assertEqual(got, want)
        self.assertEqual(got[0][1]["results"], [3, 5, 1, 2, 4])

    def test_e_the_switch(self):
        cases = [({}, False), ({"levels": "on"}, False), ({"phraseorder": "level"}, False),
                 ({"levels": "off", "phraseorder": "level"}, False),
                 ({"levels": "on", "phraseorder": "alpha"}, False),
                 ({"levels": "on", "phraseorder": "level"}, True)]
        for settings, want in cases:
            self.assertEqual(_js("out(L.levelOrder());", self.new, settings=settings), want, settings)

    def test_f_a_newer_script_on_an_older_shard(self):
        for by in (False, True):
            self.assertEqual(_py(self.O, "fly", by)["results"], [5, 3, 1, 2, 4])
            self.assertEqual(_py(self.O, "flyr", by)["forms"], [["flyr", [12, 5, 6]]])
        got = _js("const x = await L.lookup('fly'); out([drawn(x, false), drawn(x, true)]);", self.old)
        self.assertEqual([g["results"] for g in got], [[5, 3, 1, 2, 4]] * 2)

    def test_g_an_older_script_on_a_newer_shard(self):
        tmp = tempfile.mkdtemp()
        try:
            got = _js("""const x = await L.lookup('fly'), y = await L.lookup('flyr');
  out([drawn(x, true).results, drawn(y, true).forms]);""", self.new, _blind_lookup(tmp))
            self.assertEqual(got, [[5, 3, 1, 2, 4], [["flyr", [12, 5, 6]]]])
            old = _old_lookup(tmp)
            if old:          # the script before the levels: lookup and shownOrder as it drew them
                got = _js("""const x = await L.lookup('fly'), o = L.shownOrder(x);
  out(o.done.concat(o.todo).map(a => a.id));""", self.new, old)
                self.assertEqual(got, [5, 3, 1, 2, 4])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- the words

def _strings():
    with open(os.path.join(SITE, "strings", "en.json"), encoding="utf-8") as fh:
        return json.load(fh)


class TheWords(unittest.TestCase):

    def test_a_the_setting(self):
        s = _strings()
        self.assertEqual(s["settings.phraseorder"], "Order of set phrases and search results")
        self.assertEqual(s["settings.phraseorder.alpha"], "Same order as ordbokene.no")
        self.assertEqual(s["settings.phraseorder.level"], "By CEFR level, A1 first")
        self.assertEqual(s["settings.phraseorder.hint"],
                         "Same order as ordbokene.no: an article's set phrases alphabetically, and a "
                         "search's results in ordbokene.no's order, except that translated articles come "
                         "first and the words under \"is an inflected form of\" are listed most common "
                         "first. By CEFR level: A1 first, then A2, B1, B2 and C; within a level, the order "
                         "above. Translated set phrases and results still come before untranslated ones. "
                         "The order by level applies only while \"CEFR level after the headword\" is on; "
                         "the level shows in a box after each headword and set phrase, though not in a "
                         "search's list of results.")
        # The first approved words (site decisions 208) said two untrue things, corrected the same day:
        # a search's list rows carry no box, and the default is not ordbokene's order unqualified
        # (translated first, decision 59b; inflected-form rows by frequency, 143).
        hint = s["settings.phraseorder.hint"]
        self.assertNotIn("always show what it follows", hint)
        self.assertNotIn("each by the level in its box", hint)

    def test_b_the_key_and_values_unchanged(self):
        # the key and its two values as 188 made them; their order and the default since site
        # decisions 226 (2026-12-17): by level, listed first
        with open(os.path.join(SITE, "shell.js"), encoding="utf-8") as fh:
            js = fh.read()
        self.assertIn("{ key: 'phraseorder', values: ['level', 'alpha'], def: 'level', section: 'article', "
                      "sub: 'language' }", js)

    def test_c_the_presets_line(self):
        note = _strings()["settings.presets.learners.note"]
        self.assertIn("with the set phrases and the search results ordered by level, A1 first;", note)

    def test_d_help(self):
        from ordpar.sitegen import about
        _t, body = about.help_page()
        # site decisions 226: by level the default, so the sentence says so (a draft, 2026-12-17)
        self.assertIn("With the boxes on, the setting just below, <em>Order of set phrases and search "
                      "results</em>, lists an article's set phrases, and the articles a search "
                      "finds, by level, A1 first, unless you choose their usual order instead "
                      "(ordbokene.no's, with translated articles first); within a level they keep "
                      "that order.", body)
        learners = re.search(r"<strong>Practising your Norwegian: For learners\.</strong>(.*?)</p>", body, re.S)
        self.assertIn("and the articles a search finds", learners.group(1))
        self.assertIn("<em>Order of set phrases and search results</em>", learners.group(1))
        self.assertNotIn("Order of the set phrases", body)

    def test_e_a_change_redraws(self):
        with open(os.path.join(SITE, "lookup.js"), encoding="utf-8") as fh:
            js = fh.read()
        for pin in ("listMode() !== last.mode || levelOrder() !== last.level",
                    "drawn = drawnOrder(res, byLevel);", "drawnOrder(res, byLevel).forms.forEach("):
            self.assertTrue(pin in js, pin)


# --------------------------------------------------------------------------- over the build

@unittest.skipUnless(BUILT, "no build (%s)" % INDEX)
class OverTheBuild(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.I = B.Index(INDEX)

    def test_a_every_shard_carries_the_levels(self):
        lv = levels_mod.read()
        names = [n for n in os.listdir(INDEX) if n.endswith(".json") and n not in (
            "index.json", "translated.json", "random.json", "random-en.json", "labels.json")
            and not n.endswith("-top.json")]
        self.assertGreater(len(names), 100)
        wrong = []
        for n in names:
            with open(os.path.join(INDEX, n), encoding="utf-8") as fh:
                sh = json.load(fh)
            self.assertIn("l", sh, "%s: no levels (%s)" % (n, OUT))
            self.assertEqual(len(sh["l"]), len(sh["words"]), n)
            for i, s in B.nb_steps(sh).items():
                if s != B.EN_LEVEL_STEP.get(lv.get(i), B.EN_NO_LEVEL):
                    wrong.append((n, i, s, lv.get(i)))
        self.assertEqual(wrong[:10], [], "%d articles whose step is not their level" % len(wrong))

    def test_b_the_orders(self):
        for q, (plain, level) in BUILD_ORDERS.items():
            self.assertEqual(_py(self.I, q, False), plain, "%s (%s)" % (q, OUT))
            self.assertEqual(_py(self.I, q, True), level, "%s by level (%s)" % (q, OUT))

    def test_c_js_agrees_with_python(self):
        for settings, by in (({}, False), ({"levels": "on", "phraseorder": "level"}, True)):
            got = _js("""const r = []; for (const q of %s) { const x = await L.lookup(q);
  r.push(drawn(x, L.levelOrder())); } out(r);""" % json.dumps(AGREE), INDEX, settings=settings)
            self.assertEqual(got, [_py(self.I, q, by) for q in AGREE], settings)


if __name__ == "__main__":
    unittest.main()
