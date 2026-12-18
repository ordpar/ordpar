"""Site decisions 224, 226 and 227 (2026-12-17): three new defaults, a fifth preset "Plain", and
the one-time move of readers' stored old defaults — the source, run under bun or node.

Pins:

* **The defaults** (`site/shell.js` `SETTINGS`, each listed first, decisions 107): `nestminis`
  `inplace` (224: a link inside a small article opens its small article in the same box; `second`
  until then), `levels` `on` (226: the CEFR level box; `off` until then), `phraseorder` `level`
  (226: the set phrases and a search's results by level, A1 first; `alpha` until then). `mini.js`
  `nestMode()` falls back to `inplace`; the head script (`sitegen/head.py` `THEME_JS`) draws
  `ordpar-levels-on` and `ordpar-phraseorder-level` for a reader with nothing stored, none for one
  with `off` and `alpha` stored.
* **The presets** (`site/settings.js` `PRESETS`): Default, Plain, English emphasized, Concise, For
  learners, in that order; Plain names `levels` off, `phraseorder` alpha and `audio` off; Concise
  and For learners name `nestminis` inplace. Each preset's full set (`ordparSettings.presetValues`)
  is every Article setting's default but what it names, and Plain's also `audio` off (a layer
  setting, which only a preset that names it sets: 201); `matching()` finds Default for nothing
  stored, Plain for Plain's values stored, none for Plain's values with the spoken words on.
* **The one-time move** (`shell.js` `moveOldDefaults`, at load): stored `nestminis` second,
  `levels` off and `phraseorder` alpha become inplace, on and level; any other stored value (a
  `stacked`, an `exeye` on) is left; the mark `ordpar-moved-226` stored; the page's classes drawn
  again (the head script drew them from the old values). With the mark stored, an old value chosen
  again is kept. Storage blocked: nothing thrown. A visit's value (a pop-up's address) is not
  moved.

The browser side: `test_ordpar_browser_defaults226.py`. Stdlib unittest; the JS parts skipped
without bun or node.
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
SITE = os.path.join(ORDPAR, "site")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import test_ordpar_settingsaddr146 as T146  # noqa: E402  (its stand-in page and runner)


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


SHELL_JS = _read(SITE, "shell.js")
MINI_JS = _read(SITE, "mini.js")
SETTINGS_JS = _read(SITE, "settings.js")
MARK = "ordpar-moved-226"

RULED = [
    ("default", {}),
    ("plain", {"levels": "off", "phraseorder": "alpha", "audio": "off"}),
    ("english", {"emph": "en", "formulas": "en"}),
    ("concise", {"defs": "en", "exlimit": "2", "exmore": "on", "minicontent": "slim",
                 "minispacing": "article", "nestminis": "inplace", "emph": "en", "formulas": "en"}),
    ("learners", {"exeye": "on", "emph": "no", "examples": "both", "subsenses": "defs",
                  "formulas": "both", "nestminis": "inplace", "levels": "on", "phraseorder": "level",
                  "audiospeed": "90"}),
]


def _row(key):
    body = SHELL_JS[SHELL_JS.index("var SETTINGS = ["):SHELL_JS.index("var SPEC = {}")]
    m = re.search(r"\{ key: '%s', values: \[([^\]]*)\], def: '(\w+)'" % key, body)
    return re.findall(r"'([^']*)'", m.group(1)), m.group(2)


class TheDefaults(unittest.TestCase):

    def test_a_each_the_default_listed_first(self):
        for key, want in (("nestminis", "inplace"), ("levels", "on"), ("phraseorder", "level")):
            values, d = _row(key)
            with self.subTest(key=key):
                self.assertEqual(d, want)
                self.assertEqual(values[0], want)            # decisions 107: the default first

    def test_b_mini_falls_back_to_the_same_box(self):
        self.assertIn("function nestMode() { return setting('nestminis', ['inplace', 'second', 'stacked', 'off'], "
                      "'inplace'); }", MINI_JS)


def _presets():
    return json.loads(re.search(r"var PRESETS = (\[.*?\n  \]);", SETTINGS_JS, re.S).group(1))


class ThePresetsTable(unittest.TestCase):

    def test_a_five_plain_second(self):
        self.assertEqual([(p["id"], p["values"]) for p in _presets()], RULED)


class ThePage(unittest.TestCase):
    """The head script, the shell, the settings page's preset functions and the move."""

    @classmethod
    def setUpClass(cls):
        cls.r = T146._run(T146._prelude() + r"""
const SETTINGS_SRC = fs.readFileSync(%(settings)s, 'utf8');
const MINI_SRC = fs.readFileSync(%(mini)s, 'utf8');
const MARK = %(mark)s;
const cls3 = c => c.filter(x => x === 'ordpar-levels-on' || x === 'ordpar-phraseorder-level');
function load(saved, hash) {
  // the head script, then the shell, on one stand-in page; -> what each left
  const h = head(hash || '', '/bm-en/24627/', saved);
  const before = cls3(h.classes);
  const sh = shell();
  const m = localStorage._m;
  return { head: before, sh, stored: Object.assign({}, m) };
}
// the classes as they stand on the stand-in page (`page` keeps them in a Set the head script fills)
function classesNow() {
  const out = [];
  for (const c of ['ordpar-levels-on', 'ordpar-phraseorder-level']) if (document.documentElement.classList.contains(c)) out.push(c);
  return out;
}
function settingsJs() { delete globalThis.ordparSettings; (0, eval)(SETTINGS_SRC); return globalThis.ordparSettings; }

// nothing stored: the new defaults
let x = load({});
out.none = { head: x.head, now: classesNow(),
  get: ['nestminis', 'levels', 'phraseorder', 'audio'].map(k => x.sh.getSetting(k)),
  stored: x.stored };
globalThis.window = globalThis; globalThis.ordparRead = k => localStorage.getItem(k);
// mini.js listens on the window: bun's global has addEventListener, node's has not (GitHub's run uses node)
if (typeof globalThis.addEventListener !== 'function') globalThis.addEventListener = () => {};
(0, eval)(MINI_SRC);
out.none.mini = globalThis.ordparMinis.nestMode();
const S = settingsJs();
out.presets = S.PRESETS.map(p => [p.id, S.presetValues(p)]);
out.matchNone = S.matching();

// the old defaults stored, no mark: moved once, the rest left, the classes redrawn
x = load({ nestminis: 'second', levels: 'off', phraseorder: 'alpha', exeye: 'on', theme: 'dark' });
out.moved = { head: x.head, now: classesNow(), stored: x.stored,
  get: ['nestminis', 'levels', 'phraseorder'].map(k => x.sh.getSetting(k)) };
(0, eval)(MINI_SRC);
out.moved.mini = globalThis.ordparMinis.nestMode();
// another value of each, no mark: left as it is (only the old defaults move)
x = load({ nestminis: 'stacked', levels: 'on', phraseorder: 'level' });
out.others = { stored: x.stored };
// the old values chosen again after the move (the mark stored): kept
x = load({ nestminis: 'second', levels: 'off', phraseorder: 'alpha', [MARK]: '1' });
out.kept = { head: x.head, now: classesNow(), stored: x.stored,
  get: ['nestminis', 'levels', 'phraseorder'].map(k => x.sh.getSetting(k)) };
// a visit's value (a pop-up's address) is not moved, the saved one is
x = load({ levels: 'off' }, '#levels=off&q=hus');
out.visit = { stored: x.stored, get: x.sh.getSetting('levels'), saved: x.sh.savedSetting('levels') };
// storage blocked: nothing thrown, the defaults
let threw = null;
try { page('', '/bm-en/', {}, null, true); (0, eval)(THEME); const sh = shell(); out.blocked = sh.getSetting('levels'); }
catch (e) { threw = String(e); }
out.blockedThrew = threw;

// which preset the settings match: Plain's values with the spoken words off, and on
const plain = Object.assign({}, out.presets.find(p => p[0] === 'plain')[1], { [MARK]: '1' });
load(plain); out.matchPlain = settingsJs().matching();
load(Object.assign({}, plain, { audio: 'on' })); out.matchPlainSound = settingsJs().matching();
// Default's values with the spoken words off: still Default (it does not name them)
load({ audio: 'off', [MARK]: '1' }); out.matchDefaultSilent = settingsJs().matching();
console.log(JSON.stringify(out));""" % {"settings": json.dumps(os.path.join(SITE, "settings.js")),
                                        "mini": json.dumps(os.path.join(SITE, "mini.js")),
                                        "mark": json.dumps(MARK)})

    def test_a_nothing_stored_the_new_defaults(self):
        r = self.r["none"]
        self.assertEqual(r["head"], ["ordpar-levels-on", "ordpar-phraseorder-level"])
        self.assertEqual(r["now"], ["ordpar-levels-on", "ordpar-phraseorder-level"])
        self.assertEqual(r["get"], ["inplace", "on", "level", "on"])
        self.assertEqual(r["mini"], "inplace")
        self.assertEqual(r["stored"], {MARK: "1"})          # the move found nothing, and marked it done

    def test_b_each_preset_full_set(self):
        got = dict((pid, v) for pid, v in self.r["presets"])
        self.assertEqual(list(got), ["default", "plain", "english", "concise", "learners"])
        d = got["default"]
        self.assertNotIn("audio", d)                          # a layer setting: Default does not name it
        self.assertEqual((d["nestminis"], d["levels"], d["phraseorder"]), ("inplace", "on", "level"))
        for pid, named in RULED:
            want = dict(d, **named)
            self.assertEqual(got[pid], want, pid)
        self.assertEqual(got["plain"]["audio"], "off")
        for pid in ("english", "concise", "learners"):
            self.assertNotIn("audio", got[pid], pid)

    def test_c_matching(self):
        self.assertEqual(self.r["matchNone"], "default")
        self.assertEqual(self.r["matchPlain"], "plain")
        self.assertIsNone(self.r["matchPlainSound"])
        self.assertEqual(self.r["matchDefaultSilent"], "default")

    def test_d_the_move(self):
        r = self.r["moved"]
        self.assertEqual(r["head"], [])                       # the head script drew the old look
        self.assertEqual(r["now"], ["ordpar-levels-on", "ordpar-phraseorder-level"])   # redrawn
        self.assertEqual(r["stored"], {"nestminis": "inplace", "levels": "on", "phraseorder": "level",
                                       "exeye": "on", "theme": "dark", MARK: "1"})
        self.assertEqual(r["get"], ["inplace", "on", "level"])
        self.assertEqual(r["mini"], "inplace")
        self.assertEqual(self.r["others"]["stored"], {"nestminis": "stacked", "levels": "on",
                                                      "phraseorder": "level", MARK: "1"})

    def test_e_after_the_move_an_old_value_is_kept(self):
        r = self.r["kept"]
        self.assertEqual(r["stored"], {"nestminis": "second", "levels": "off", "phraseorder": "alpha", MARK: "1"})
        self.assertEqual(r["get"], ["second", "off", "alpha"])
        self.assertEqual((r["head"], r["now"]), ([], []))

    def test_f_a_visit_is_not_moved_and_storage_blocked(self):
        v = self.r["visit"]
        self.assertEqual(v["get"], "off")                     # the address's value, for the visit
        self.assertEqual(v["saved"], "on")                    # the saved one moved
        self.assertIsNone(self.r["blockedThrew"])
        self.assertEqual(self.r["blocked"], "on")


if __name__ == "__main__":
    unittest.main()
