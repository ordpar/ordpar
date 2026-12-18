"""The player by speed, the build side and the words (site decisions 204; every rate 1 since 213).

A text has a clip recorded at 90% of the voice's usual pace, one at 80%, or both. Pins:
* **the names file** (`sitegen/audio.py` `Names.read`): a v1 file (four columns) and a v2 file (five,
  the fifth the 80% clip) read; refused: an unknown header, no header, a v1 header over five columns,
  a v2 header over four, a fifth column that is not a clip name;
* **`Names.get` unchanged**: on a v2 file it gives the 90% clip's name or None exactly as on the
  same file cut to four columns (an 80%-only line gives None, as `-` did); **`get_both`** gives
  `(h90, h80)` by the same order (`d A`, `- A`, `d *`, `- *`), the first line found deciding both;
* **`mark`**: without `both` (the deck's calls) the page and the entry are exactly what the v1 file
  gives, every value a plain hex, an 80%-only text unmarked; with `both` (the site's build) an
  80%-only text is marked with `",<h80>"`, a text with both clips gets `"<h90>,<h80>"`, a 90%-only
  text keeps its plain hex, and the tables' mark counts a form with either clip;
* **the words**: the setting's values and default unchanged, "Normal" and "Slower", the hint; Help's
  three sentences (the speed's as reworded by 213); the For learners note and the preset's `audiospeed` 90;
* **the player** (`site/audio.js`): the speed table (every rate 1, 213), and the six lines the
  deck's build replaces each standing exactly once (`rateOf`'s added with 213); with `bun` on PATH,
  `choose` run on the four kinds of value under each speed, every rate 1 (else that one test is
  skipped).
The rates against the audio session's reference: `tests/test_ordpar_audio_rates204.py` (outside
`ordpar/`, which has no copy of the reference).
"""
import json
import os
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
sys.path.insert(0, HERE)

from ordpar.sitegen import audio  # noqa: E402
import test_ordpar_audio159 as t159  # noqa: E402  (its synthetic page and v1 names file)

SITE = os.path.join(ORDPAR, "site")
V2 = "# ordpar audio names v2"
A80 = "a080a080a080a080"     # an 80% clip
B80 = "b080b080b080b080"
C80 = "c080c080c080c080"
D80 = "d080d080d080d080"


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def v1_lines():
    return [l for l in t159.NAMES_TSV.split("\n")[1:] if l]


def v2_text(extra80=None, more=()):
    """The 159 fixture as a v2 file: each line with a fifth column (`-`, or the 80% clip in
    `extra80` for its first three columns), and `more` lines added."""
    extra80 = extra80 or {}
    out = [V2 + " · test"]
    for l in v1_lines():
        k = tuple(l.split("\t")[:3])
        out.append(l + "\t" + extra80.get(k, "-"))
    out.extend(more)
    return "\n".join(out) + "\n"


# both clips for an example; the 80% alone for a text with no line today, and for a table form
EXTRA = {("bo i et hus", "-", "*"): A80}
MORE = ("ingen lyd her\t-\t*\t-\t" + B80,
        "husa\t-\t*\t-\t" + C80,
        "mange folk\t-\t555\t-\t" + D80)


class Files(object):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def write(self, name, text):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p


class Read(Files, unittest.TestCase):
    def test_v1_and_v2(self):
        n1 = audio.Names.read(self.write("v1.tsv", t159.NAMES_TSV))
        n2 = audio.Names.read(self.write("v2.tsv", v2_text(EXTRA, MORE)))
        self.assertEqual(len(n1), len(v1_lines()))
        self.assertEqual(len(n2), len(v1_lines()) + len(MORE))
        self.assertTrue(n2.header.startswith(V2))

    def test_refused(self):
        line4 = "hus\t-\t*\t" + t159.H["hus"]
        bad = {"unknown header": "# ordpar audio names v3\n" + line4 + "\t-\n",
               "no header": line4 + "\n",
               "v1 over five": t159.NAMES_TSV.split("\n")[0] + "\n" + line4 + "\t" + A80 + "\n",
               "v2 over four": V2 + "\n" + line4 + "\n",
               "not a clip": V2 + "\n" + line4 + "\tXYZ\n",
               "not a flag": V2 + "\nhus\tq\t*\t-\t" + A80 + "\n"}
        for why, text in bad.items():
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    audio.Names.read(self.write("bad.tsv", text))


class Lookups(Files, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super(Lookups, cls).setUpClass()
        p1 = os.path.join(cls.tmp, "v1.tsv")
        p2 = os.path.join(cls.tmp, "v2.tsv")
        pc = os.path.join(cls.tmp, "cut.tsv")
        v2 = v2_text(EXTRA, MORE)
        # the v2 file cut to its first four columns, under the v1 header
        cut = "\n".join([t159.NAMES_TSV.split("\n")[0]] +
                        ["\t".join(l.split("\t")[:4]) for l in v2.split("\n")[1:] if l]) + "\n"
        for p, t in ((p1, t159.NAMES_TSV), (p2, v2), (pc, cut)):
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(t)
        cls.n1, cls.n2, cls.cut = audio.Names.read(p1), audio.Names.read(p2), audio.Names.read(pc)

    def test_get_unchanged(self):
        texts = {l.split("\t")[0] for l in v1_lines()} | {m.split("\t")[0] for m in MORE}
        for t in sorted(texts):
            for aid in (None, 1, 555, 17077, 102921):
                for d in (False, True):
                    with self.subTest(t=t, aid=aid, d=d):
                        want = self.cut.get(t, aid, definition=d)
                        self.assertEqual(self.n2.get(t, aid, definition=d), want)
                        self.assertEqual(self.n2.get_both(t, aid, definition=d)[0], want)
                        if aid != 555:     # the one line with no counterpart in the v1 fixture
                            self.assertEqual(want, self.n1.get(t, aid, definition=d))
        self.assertIsNone(self.n2.get("ingen lyd her", 1))       # the 80% clip alone: no 90% name

    def test_get_both(self):
        n = self.n2
        self.assertEqual(n.get_both("bo i et hus", 1), (t159.H["ex"], A80))
        self.assertEqual(n.get_both("hus", 1), (t159.H["hus"], None))
        self.assertEqual(n.get_both("ingen lyd her", 1), (None, B80))
        self.assertEqual(n.get_both("ukjent", 1), (None, None))
        # an article's line first, and it decides both: 555 has only the 80% clip, though `*` has a 90%
        self.assertEqual(n.get_both("mange folk", 555), (None, D80))
        self.assertEqual(n.get_both("mange folk", 102921), (t159.H["scoped"], None))
        self.assertEqual(n.get_both("mange folk", 7), (t159.H["termdef"], None))
        # a definition line: `d *` (`-` here, both) decides before `- *`
        self.assertEqual(n.get_both("som har to deler (i biologi)", 1, definition=True), (None, None))
        self.assertEqual(n.get_both("som har to deler (i biologi)", 1), (t159.H["par"], None))
        # `- A` before `d *` for a definition line: 17077's `-` decides both
        self.assertEqual(n.get_both("fort", 17077, definition=True), (None, None))

    def test_mark_without_both_is_today(self):
        for page in (t159.PAGE,):
            want = audio.mark(page, 24627, self.n1)
            got = audio.mark(page, 24627, self.n2)
            self.assertEqual(got[0], want[0])
            self.assertEqual(got[1], want[1])
            self.assertTrue(all(re.fullmatch(r"[0-9a-f]{16}", v) for v in got[1].values()), got[1])
            self.assertNotIn("ingen lyd her", got[1])
            self.assertIn('<li><span lang="nb"><em>ingen lyd her</em>', got[0])

    def test_mark_with_both(self):
        page, entry, counts = audio.mark(t159.PAGE, 24627, self.n2, both=True)
        self.assertIn('<li><span lang="nb" data-a><em>ingen lyd her</em>', page)   # the 80% clip alone
        self.assertEqual(entry["ingen lyd her"], "," + B80)
        self.assertEqual(entry["bo i et hus"], t159.H["ex"] + "," + A80)
        self.assertEqual(entry["hus"], t159.H["hus"])                               # plain hex kept
        self.assertEqual(entry["husa"], "," + C80)                                  # a table form
        # the tables' mark: husa (the 80% clip alone) counts as voiced
        forms = audio.island_forms(re.search(r'id="ordpar-paradigm">(.*?)</script>', t159.PAGE, re.S).group(1))
        code = re.search(r' data-a-cells="([^"]*)"', page).group(1)
        self.assertIn("husa", audio.table_keys(forms, code))
        code1 = re.search(r' data-a-cells="([^"]*)"', audio.mark(t159.PAGE, 24627, self.n1)[0]).group(1)
        self.assertNotIn("husa", audio.table_keys(forms, code1))
        self.assertGreaterEqual(counts["only_80"], 2)
        # otherwise the same page: the marks added are the 80% clips'
        off = audio.mark(t159.PAGE, 24627, self.n2)[0]
        self.assertEqual(page.replace("<li><span lang=\"nb\" data-a><em>ingen lyd her", "<li><span lang=\"nb\"><em>ingen lyd her")
                         .replace(' data-a-cells="%s"' % code, ' data-a-cells="%s"' % code1), off)

    def test_value(self):
        self.assertEqual(audio.value("1" * 16, None), "1" * 16)
        self.assertEqual(audio.value("1" * 16, "2" * 16), "1" * 16 + "," + "2" * 16)
        self.assertEqual(audio.value(None, "2" * 16), "," + "2" * 16)
        self.assertIsNone(audio.value(None, None))


class Words(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strings = json.loads(read(SITE, "strings", "en.json"))
        cls.help = read(ORDPAR, "help.md")

    def test_the_setting(self):
        self.assertIn("{ key: 'audiospeed', values: ['recorded', '90'], def: 'recorded', "
                      "section: 'article', sub: 'audio' }", read(SITE, "shell.js"))

    def test_the_words(self):
        s = self.strings
        self.assertEqual(s["settings.audiospeed"], "Speed of the spoken words")
        self.assertEqual(s["settings.audiospeed.recorded"], "Normal")
        self.assertEqual(s["settings.audiospeed.90"], "Slower")
        self.assertEqual(s["settings.audiospeed.hint"],
                         "How fast the voice reads when you press a sound icon. \"Normal\" plays the "
                         "recordings made at 90% of the voice's usual pace, for clarity; \"Slower\" plays "
                         "those made at 80%. A line recorded at only one pace plays at that pace under both.")
        self.assertTrue(s["settings.presets.learners.note"].endswith(
            "ordered by level, A1 first; the spoken words at the slower speed."))   # 208 widened the order

    def test_help(self):
        h = self.help
        self.assertIn("*Speed of the spoken words*, under Article, is *Normal* or *Slower*, and the voice "
                      "keeps its pitch at both.", h)
        # site decisions 213: the sentence names the lines recorded at one pace only
        self.assertIn("more slowly than her usual speed, for clarity: at 90% under *Normal*, at 80% under "
                      "*Slower* where a recording at that pace exists. A line recorded at only one pace "
                      "plays at that pace under both. Where she", h)
        para = [l for l in h.split("\n") if l.startswith("**Practising your Norwegian: For learners.**")]
        self.assertEqual(len(para), 1)
        self.assertTrue(para[0].endswith("It also reads the spoken words more slowly (*Speed of the spoken "
                                         "words*: *Slower*)."), para[0][-120:])
        self.assertNotIn("as recorded or at 90%", h)

    def test_the_preset(self):
        js = read(SITE, "settings.js")
        m = re.search(r"var PRESETS = (\[.*?\n  \]);", js, re.S)
        presets = {p["id"]: p["values"] for p in json.loads(m.group(1))}
        self.assertEqual(presets["learners"]["audiospeed"], "90")
        for other in ("default", "english", "concise"):
            self.assertNotIn("audiospeed", presets[other])


#: the lines the deck's build replaces in its copy of audio.js (`deck/assets.py` `AUDIO_SEAMS`)
SEAMS = ("function names(id) {", "function urlOf(entry, key) {", "function rateOf(entry, key) {",
         "root.querySelectorAll('script[data-a-cells]')", "JSON.parse(s.textContent || '')",
         "function ahead() {")

CHOOSE_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
let store = {};
const g = { document: { readyState: 'complete', addEventListener() {}, querySelectorAll() { return []; },
  head: null, documentElement: { getAttribute() { return null; } } },
  localStorage: { getItem: k => (k in store ? store[k] : null) } };
new Function('globalThis', src)(g);
const A = g.ordparAudio, out = {};
for (const sp of ['recorded', '90']) {
  store = { audiospeed: sp };
  out[sp] = ['1111111111111111', '1111111111111111,2222222222222222', ',2222222222222222', '']
    .map(v => A.choose(v));
}
console.log(JSON.stringify(out));
"""


class Player(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read(SITE, "audio.js")

    def test_the_speed_table(self):
        # site decisions 213: every clip at rate 1, under both speeds
        self.assertIn("var PLAY = { recorded: [[0, 1], [1, 1]], '90': [[1, 1], [0, 1]] };", self.js)
        self.assertIn("preservesPitch = true", self.js)
        self.assertNotIn("SPEEDS", self.js)

    def test_the_deck_seams(self):
        for s in SEAMS:
            with self.subTest(s):
                self.assertEqual(self.js.count(s), 1)

    @unittest.skipUnless(shutil.which("bun"), "no bun on PATH")
    def test_choose(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "choose.js")
            with open(p, "w", encoding="utf-8") as f:
                f.write(CHOOSE_JS)
            got = json.loads(subprocess.run(["bun", p, os.path.join(SITE, "audio.js")], capture_output=True,
                                            text=True, timeout=60).stdout)
        h, s = "1111111111111111", "2222222222222222"
        # site decisions 213: the 80% clip alone plays at 1 under Normal, the 90% alone at 1 under Slower
        self.assertEqual(got["recorded"], [{"hex": h, "rate": 1}, {"hex": h, "rate": 1},
                                           {"hex": s, "rate": 1}, None])
        self.assertEqual(got["90"], [{"hex": h, "rate": 1}, {"hex": s, "rate": 1},
                                     {"hex": s, "rate": 1}, None])


if __name__ == "__main__":
    unittest.main()
