"""Site decisions 201: the setting "Spoken words" (`audio`, Settings → Article → Audio), the build
side.

Pins, on the sources (`Source`) and on the built site (`Built`: `ordpar/out/`, or the folder
`ORDPAR_TEST_OUT` names; skipped without one):

* **the setting**: `shell.js` `SETTINGS` holds `{ key: 'audio', values: ['on', 'off'], def: 'on',
  section: 'article', sub: 'audio', layer: true }`, the first row of the `audio` subsection, right
  above `audiospeed`; `layer: true` keeps it out of the presets (`settings.js` `articleSettings`),
  and no preset of `PRESETS` names it but Plain, which turns it off (site decisions 227); the next
  preset turns a sound Plain turned off back on, never one the reader turned off by hand;
* **it travels**: in `personal.js` `SETTING_KEYS` (the export and import) and in the address's
  settings table (`sitegen/head.py` `settings_table`, read from `shell.js`), with its two values;
* **the words** in `strings/en.json`: "Spoken words", "On", "Off" and the hint;
* **the script**: `audio.js` reads it (`off`), and `scan`, `mount`, `preconnect` and `preload`
  each return at once while it is off;
* **Help and Privacy**: the paragraph "Spoken words" of `help.md` ends with the sentence on hiding
  the icons; the paragraph of `privacy.md` that begins "When you press a sound icon" ends with the
  sentence on Off; on the built site, the pages `/help/` and `/privacy/` carry them, and the built
  `site/` files carry the setting, its words and the script's check.

Fails on the build deployed before 201 (`ORDPAR_TEST_OUT=` the deploy clone): `Built`.
"""
import html
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
sys.path.insert(0, ROOT)
SITE = os.path.join(ORDPAR, "site")
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")

ROW = "{ key: 'audio', values: ['on', 'off'], def: 'on', section: 'article', sub: 'audio', layer: true }"
WORDS = {
    "settings.audio": "Spoken words",
    "settings.audio.on": "On",
    "settings.audio.off": "Off",
    "settings.audio.hint": "\"Off\" hides the speaker icons everywhere on the site, and no recording is fetched.",
}
HELP = "To hide the icons, set *Spoken words* to Off, under Article."
PRIVACY = ("If you set *Spoken words* to Off in Settings, the site shows no sound icons and fetches no "
           "recording.")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def rows(shell):
    """[(key, sub or '')] of shell.js SETTINGS, in order."""
    body = shell[shell.index("var SETTINGS = ["):shell.index("var SPEC = {}")]
    out = []
    for m in re.finditer(r"\{ key: '(\w+)'[^}]*\}", body):
        sub = re.search(r"sub: '(\w+)'", m.group(0))
        out.append((m.group(1), sub.group(1) if sub else ""))
    return out


def plain(md):
    """Markdown's emphasis stars dropped, for comparing with a built page's text."""
    return md.replace("*", "")


def page_text(path):
    """A built page's text: tags out, entities decoded, white space joined."""
    s = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", read(path), flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s)))


class Source(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.shell = read(SITE, "shell.js")
        cls.strings = json.loads(read(SITE, "strings", "en.json"))

    def test_a_the_row_first_in_the_audio_group(self):
        self.assertIn(ROW, self.shell)
        order = rows(self.shell)
        audio = [k for k, sub in order if sub == "audio"]
        self.assertEqual(audio, ["audio", "audiospeed"])
        keys = [k for k, _ in order]
        self.assertEqual(keys[keys.index("audio") + 1], "audiospeed")

    def test_b_out_of_the_presets(self):
        js = read(SITE, "settings.js")
        self.assertIn("return shell().SETTINGS.filter(function (sp) { return sp.section === 'article' && !sp.layer; });", js)
        presets = json.loads(re.search(r"var PRESETS = (\[.*?\n  \]);", js, re.S).group(1))
        self.assertTrue(presets)
        for pr in presets:
            # site decisions 227: Plain names the spoken words off, and is the only one that names
            # them (`presetValues` sets a layer setting only where a preset names it; the next
            # preset gives back only what a preset changed, `settings.js` BY_PRESET)
            if pr["id"] == "plain":
                self.assertEqual(pr["values"].get("audio"), "off")
            else:
                self.assertNotIn("audio", pr["values"], pr["id"])
        self.assertIn("if (sp.layer && has.call(pr.values, sp.key)) { out[sp.key] = pr.values[sp.key]; }", js)

    def test_c_it_travels(self):
        p = read(SITE, "personal.js")
        keys = p[p.index("var SETTING_KEYS = ["):]
        keys = keys[:keys.index("];")]
        self.assertIn("'audio'", keys)                               # the export and import
        from ordpar.sitegen import head
        self.assertEqual(dict(head.settings_table())["audio"], ["on", "off"])   # the address

    def test_d_the_words(self):
        for k, v in WORDS.items():
            self.assertEqual(self.strings.get(k), v, k)

    def test_e_the_script_checks_it(self):
        js = read(SITE, "audio.js")
        self.assertIn("function off() { return setting('audio', 'on') === 'off'; }", js)
        for fn, guard in (("function scan(scope) {", "if (off()) { return; }"),
                          ("function mount(box, id, art) {", "if (!box || !id || off()) { return 0; }"),
                          ("function preconnect() {", "off()) { return; }"),
                          ("function preload(b) {", "|| off()) { return; }")):
            body = js[js.index(fn):]
            first = body[len(fn):].lstrip().split("\n", 1)[0]
            self.assertIn(guard, first, fn)

    def test_f_help(self):
        md = read(ORDPAR, "help.md")
        para = [l for l in md.split("\n") if l.startswith("**Spoken words.**")]
        self.assertEqual(len(para), 1)
        self.assertTrue(para[0].rstrip().endswith(" " + HELP), para[0][-200:])

    def test_g_privacy(self):
        md = read(ORDPAR, "privacy.md")
        para = [l for l in md.split("\n") if l.startswith("When you press a sound icon")]
        self.assertEqual(len(para), 1)
        self.assertTrue(para[0].rstrip().endswith(" " + PRIVACY), para[0][-200:])


@unittest.skipUnless(os.path.isdir(os.path.join(OUT, "site")), "no built site at %s" % OUT)
class Built(unittest.TestCase):

    def test_h_the_built_scripts(self):
        self.assertIn(ROW, read(OUT, "site", "shell.js"))
        self.assertIn("'audio'", read(OUT, "site", "personal.js"))
        self.assertIn("function off() { return setting('audio', 'on') === 'off'; }", read(OUT, "site", "audio.js"))
        strings = json.loads(read(OUT, "site", "strings", "en.json"))
        for k, v in WORDS.items():
            self.assertEqual(strings.get(k), v, k)

    def test_i_the_built_help_and_privacy(self):
        self.assertIn(plain(HELP), page_text(os.path.join(OUT, "help", "index.html")))
        self.assertIn(plain(PRIVACY), page_text(os.path.join(OUT, "privacy", "index.html")))


if __name__ == "__main__":
    unittest.main()
