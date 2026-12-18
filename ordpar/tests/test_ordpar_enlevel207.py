#!/usr/bin/env python3
"""Site decisions 207: the English search's results ordered by the entry number and the CEFR level,
weighed equally, for every reader — the source side and the build.

The order (`build_index.py` `EnglishIndex.order` and its twin `lookup.js` `enOrder`): a score,
lowest first, the entry number of the gloss the word is in less one plus the article's level step
(A1 0, A2 1, B1 2, B2 3, C 4, no level 5); then the band, highest first; then the entry, the place in
the entry, the article's rank.

Pins:

* **the files' data** — `english_index` with the levels carries `"l"`, `{id: step}` for each indexed
  article with a level; each English file and each English tails file carries `l`, one digit per
  article of its `a`, in the order of their ids as numbers (`en_level_digits`), 5 for no level;
  without levels the files carry no `l` and are byte for byte as before;
* **the order on a small library** — Python and lookup.js agree; an A1 word in entry 3 (score 2)
  before a B2 word in entry 1 (score 3), after an A2 word in entry 1 (score 1); a tie on the score
  broken by the band;
* **compatible both ways** — a newer script reading a file without `l` counts every article as
  having no level, so it orders by the entry, then the band; an older script (lookup.js with the
  tiered order it had before, `OLD_EN_ORDER`, put back in place of `enOrder`) reading the new files
  orders as it always did;
* **over the build** (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names; skipped without one):
  *hike* gives *fottur*, *tur*, *vandring*; *work* *jobbe*, *arbeid*, *arbeide*; *run* *løpe*,
  *drive*, *springe*; *walk* *gå*, *gåtur*, *tur* — the order measured for the ruling (*walk*
  repinned to the library of 2026-12-09); every
  file carries `l`, its length that of its `a`, and its digits the steps of `ordpar/levels.tsv`;
  lookup.js agreeing with the Python twin on searches, suggestions and similar words; the older
  script over the build ordering as the tiered order does.

Run against the deploy clone of the live site (`ORDPAR_TEST_OUT=<clone>`), the build checks fail:
its files carry no levels and its order is the tiered one. The browser side:
`test_ordpar_browser_enlevel207.py`. Stdlib unittest; the JavaScript runs under bun (or node),
skipped when neither is on PATH.
"""
import json
import os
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

BUILT = os.path.exists(os.path.join(INDEX, "en", "h.json"))
RUNNER = shutil.which("bun") or shutil.which("node")

#: The searches measured for the ruling, the first Norwegian headwords each gives. "walk" gave gå,
#: spasertur, tur until the library of 2026-12-09, when spasertur's gloss became "stroll" and
#: gåtur ("walk", A2, entry 1) was translated: gå (A1, entry 2) and gåtur both score 1, gå first on
#: the band (12 against 6), then tur (A1, entry 3, score 2)
MEASURED = {"hike": ["fottur", "tur", "vandring"],
            "work": ["jobbe", "arbeid", "arbeide"],
            "run": ["løpe", "drive", "springe"],
            "walk": ["gå", "gåtur", "tur"]}

#: lookup.js's English order before site decisions 207, word for word: what an older script does
OLD_EN_ORDER = """function enOrder(shard) {
    return function (x, y) {
      var ax = shard.a[String(x.id)], ay = shard.a[String(y.id)];
      return ((x.unit <= 2 ? 0 : 1) - (y.unit <= 2 ? 0 : 1)) || (ay[3] - ax[3]) ||
        (x.unit - y.unit) || (x.pos - y.pos) || (ax[4] - ay[4]);
    };
  }"""


def old_key(shard):
    """The tiered order an older script used, in Python: entries 1-2, then 3 on; the band; the
    entry, the place, the rank."""
    def key(m):
        a = shard["a"][str(m["id"])]
        return (0 if m["unit"] <= 2 else 1, -a[3], m["unit"], m["pos"], a[4])
    return key


def _old_lookup(tmp):
    """lookup.js with its `enOrder` replaced by `OLD_EN_ORDER`, written to `tmp`; -> its path."""
    with open(os.path.join(SITE, "lookup.js"), encoding="utf-8") as fh:
        src = fh.read()
    start = src.index("  function enOrder(shard) {")
    end = src.index("\n  }\n", start) + len("\n  }")
    old = src[:start] + "  " + OLD_EN_ORDER + src[end:]
    p = os.path.join(tmp, "lookup-old.js")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(old)
    return p


def _js(body, index, lookup=None):
    """Run `body` under bun with lookup.js (or `lookup`) loaded, its loader reading `index`;
    -> the JSON it prints."""
    if not RUNNER:
        raise unittest.SkipTest("no bun/node on PATH")
    tmp = tempfile.mkdtemp()
    try:
        script = os.path.join(tmp, "run207.js")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write("""const fs = require('fs'), path = require('path');
const L = require(%s).ordparLookup;
const IDX = %s;
L.setLoader(name => { const p = path.join(IDX, name);
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null; });
const out = x => process.stdout.write(JSON.stringify(x));
(async () => { %s })().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
""" % (json.dumps(lookup or os.path.join(SITE, "lookup.js")), json.dumps(index), body))
        res = subprocess.run([RUNNER, script], capture_output=True, timeout=180)
        if res.returncode != 0:
            raise AssertionError(res.stderr.decode("utf-8", "replace"))
        return json.loads(res.stdout.decode("utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _write(files, tails, root):
    for L, sh in files.items():
        p = os.path.join(root, "en", L + ".json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(B.dump(sh))
    for t, sh in tails.items():
        p = os.path.join(root, "en", "tails", t + ".json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(B.dump(sh))


# --------------------------------------------------------------------------- a small library

def _library():
    return {
        1: {"en": ["to hike, to wander"]},          # B2, entry 1: score 3
        2: {"en": ["trip", "outing", "hike"]},      # A1, entry 3: score 2
        3: {"en": ["hike, walk"]},                  # A2, entry 1: score 1
        4: {"en": ["stroll", "hike"]},              # no level, entry 2: score 6
        5: {"en": ["to hike"]},                     # B1, entry 1: score 2, band 3 (below 2's 10)
        12: {"en": ["hiker"]},                      # an id past 9: the digits by number, not text
    }


WORDS = {1: ["vandre", 0, "VERB"], 2: ["tur", 1, "NOUN"], 3: ["fottur", 0, "NOUN"],
         4: ["rusletur", 0, "NOUN"], 5: ["fotvandre", 0, "VERB"], 12: ["turgåer", 0, "NOUN"]}
BANDS = {"vandre": 8, "tur": 10, "fottur": 6, "rusletur": 2, "fotvandre": 3, "turgåer": 4}
LEVELS = {1: "B2", 2: "A1", 3: "A2", 5: "B1", 12: "C", 99: "A1"}


class TheFiles(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.idx = B.english_index(_library(), WORDS, BANDS, list(WORDS), LEVELS)
        cls.files = B.english_files(cls.idx, 100)
        cls.tails = B.english_tails(cls.idx)

    def test_the_index_carries_the_steps(self):
        self.assertEqual(self.idx["l"], {1: 3, 2: 0, 3: 1, 5: 2, 12: 4})   # 4 has none; 99 not indexed
        self.assertEqual(self.idx["stats"]["levelled"], 5)

    def test_each_file_one_digit_per_article(self):
        h = self.files["h"]
        self.assertEqual(sorted(int(i) for i in h["a"]), [1, 2, 3, 4, 5, 12])
        self.assertEqual(h["l"], "301524")                 # ids 1, 2, 3, 4, 5, 12; 4 no level
        for sh in list(self.files.values()) + list(self.tails.values()):
            self.assertEqual(len(sh["l"]), len(sh["a"]))
        self.assertEqual(B.en_steps(dict(h)), {1: 3, 2: 0, 3: 1, 4: 5, 5: 2, 12: 4})
        # the tails files too (the similar words' rows are ordered by them)
        t = [sh for sh in self.tails.values() if "hiker" in sh["e"]][0]
        self.assertEqual(sorted(int(i) for i in t["a"]), [1, 2, 3, 4, 5, 12])   # hike and hiker
        self.assertEqual(t["l"], "301524")

    def test_without_levels_no_l_and_as_before(self):
        plain = B.english_index(_library(), WORDS, BANDS, list(WORDS))
        self.assertNotIn("l", plain)
        files, tails = B.english_files(plain, 100), B.english_tails(plain)
        self.assertFalse(any("l" in sh for sh in files.values()))
        self.assertFalse(any("l" in sh for sh in tails.values()))
        for L, sh in self.files.items():
            bare = dict(sh)
            del bare["l"]
            self.assertEqual(B.dump(bare), B.dump(files[L]))


class TheOrder(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        idx = B.english_index(_library(), WORDS, BANDS, list(WORDS), LEVELS)
        cls.tmp = tempfile.mkdtemp()
        _write(B.english_files(idx, 100), B.english_tails(idx), cls.tmp)
        plain = B.english_index(_library(), WORDS, BANDS, list(WORDS))
        cls.old = os.path.join(cls.tmp, "old")
        _write(B.english_files(plain, 100), B.english_tails(plain), cls.old)
        cls.E = B.EnglishIndex(cls.tmp)
        cls.O = B.EnglishIndex(cls.old)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_score(self):
        # fottur (A2, e1: 1); tur (A1, e3: 2) and fotvandre (B1, e1: 2) tie, tur's band higher;
        # vandre (B2, e1: 3); rusletur (no level, e2: 6)
        self.assertEqual([m["id"] for m in self.E.matches("hike")], [3, 2, 5, 1, 4])

    def test_python_and_js_agree(self):
        got = _js("""const r = []; for (const q of ['hike', 'walk', 'wander', 'trip']) {
  const x = await L.englishLookup(q); r.push(x.matches.map(m => m.id)); }
const s = await L.englishSuggest('hik'); r.push(s.map(i => [i.word, i.arts.map(a => a.id)]));
out(r);""", self.tmp)
        want = [[m["id"] for m in self.E.matches(q)] for q in ("hike", "walk", "wander", "trip")]
        want.append([[i["word"], i["ids"]] for i in self.E.suggest("hik")])
        self.assertEqual(got, want)
        self.assertEqual(got[0], [3, 2, 5, 1, 4])

    def test_a_newer_script_on_an_older_file(self):
        # no `l`: every article step 5, so by entry, then band: entry 1 by band (vandre 8,
        # fottur 6, fotvandre 3), then entry 2 (rusletur), then entry 3 (tur)
        self.assertEqual([m["id"] for m in self.O.matches("hike")], [1, 3, 5, 4, 2])
        got = _js("out((await L.englishLookup('hike')).matches.map(m => m.id));", self.old)
        self.assertEqual(got, [1, 3, 5, 4, 2])

    def test_an_older_script_on_a_newer_file(self):
        tmp = tempfile.mkdtemp()
        try:
            got = _js("out((await L.englishLookup('hike')).matches.map(m => m.id));", self.tmp,
                      _old_lookup(tmp))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        # the tiered order: entries 1-2 by band (tur is in entry 3), as before
        sh = self.E.shard("h")
        ms = [dict(m) for m in self.E.matches("hike")]
        self.assertEqual(got, [m["id"] for m in sorted(ms, key=old_key(sh))])
        self.assertEqual(got, [1, 3, 5, 4, 2])


# --------------------------------------------------------------------------- over the build

@unittest.skipUnless(BUILT, "no build with the English index (%s)" % INDEX)
class OverTheBuild(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.E = B.EnglishIndex(INDEX)

    def words(self, q, E=None):
        E = E or self.E
        sh = E.shard(B.en_letter(B.en_norm(q)))
        return [sh["a"][str(m["id"])][0].split(" / ")[0] for m in E.matches(q)]

    def test_a_the_measured_orders(self):
        for q, first in MEASURED.items():
            self.assertEqual(self.words(q)[:len(first)], first, "%s (%s)" % (q, OUT))

    def test_b_every_file_carries_the_levels(self):
        lv = levels_mod.read()
        en = os.path.join(INDEX, "en")
        names = [n for n in os.listdir(en) if n.endswith(".json")]
        names += ["tails/" + n for n in os.listdir(os.path.join(en, "tails")) if n.endswith(".json")]
        wrong = []
        for n in names:
            with open(os.path.join(en, n), encoding="utf-8") as fh:
                sh = json.load(fh)
            self.assertTrue("l" in sh, "%s: no levels (%s)" % (n, OUT))
            self.assertEqual(len(sh["l"]), len(sh["a"]), n)
            for i, s in B.en_steps(sh).items():
                if s != B.EN_LEVEL_STEP.get(lv.get(i), B.EN_NO_LEVEL):
                    wrong.append((n, i, s, lv.get(i)))
        self.assertEqual(wrong[:10], [], "%d articles whose step is not their level" % len(wrong))

    def test_c_js_agrees_with_python(self):
        qs = list(MEASURED) + ["trip", "tired", "go", "house", "light", "colour", "color"]
        got = _js("""const r = []; for (const q of %s) { const x = await L.englishLookup(q);
  r.push(x.matches.map(m => m.id)); } out(r);""" % json.dumps(qs), INDEX)
        self.assertEqual(got, [[m["id"] for m in self.E.matches(q)] for q in qs])
        ps = ["hik", "wor", "run", "hou"]
        got = _js("""const r = []; for (const q of %s) { const x = await L.englishSuggest(q);
  r.push(x.map(i => [i.word, i.arts.map(a => a.id)])); } out(r);""" % json.dumps(ps), INDEX)
        self.assertEqual(got, [[[i["word"], i["ids"]] for i in self.E.suggest(p)] for p in ps])
        ss = ["hiking", "hoose", "walking", "xhouse"]
        got = _js("""const r = []; for (const q of %s) { const x = await L.englishSimilar(q, null, {});
  r.push(x.map(i => [i.word, i.arts.map(a => a.id)])); } out(r);""" % json.dumps(ss), INDEX)
        self.assertEqual(got, [[[i["word"], i["ids"]] for i in self.E.similar(s)] for s in ss])

    def test_d_an_older_script_orders_as_before(self):
        tmp = tempfile.mkdtemp()
        qs = list(MEASURED) + ["trip", "tired"]
        try:
            got = _js("""const r = []; for (const q of %s) { const x = await L.englishLookup(q);
  r.push(x.matches.map(m => m.id)); } out(r);""" % json.dumps(qs), INDEX, _old_lookup(tmp))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        want = []
        for q in qs:
            sh = self.E.shard(B.en_letter(B.en_norm(q)))
            want.append([m["id"] for m in sorted(self.E.matches(q), key=old_key(sh))])
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
