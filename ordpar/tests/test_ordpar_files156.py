# -*- coding: utf-8 -*-
"""The offline packs and the audio names files served by the files Worker (site decisions 156, the
move to Cloudflare, 2026-12-07): the build's and the scripts' side. The deploy's side is
`test_ordpar_deploy156.py`, the Worker's own configuration `test_ordpar_filesworker156.py`, and
`offline.js`'s address by origin `test_ordpar_offline94.py` (`TheFilesWorker156`).

Pins:
* **the names files named by their content** (`sitegen/audio.py` `write_ordered`): block k's names
  in order are `audio/o/<k>.<hash>.json`, the hash the first ten hex digits of the file's SHA-256;
  a changed block gets a new name and its old file goes; a partial run reads the block's hashed file
  and keeps its other articles; a file an earlier build named `<k>.json` is removed; `names_map` is
  the list `audio.js` carries (item k the hash, '' for a block with none) and `ordered_path` finds a
  block's file;
* **the map in `audio.js`** (`sitegen/page.py` `set_names_hash`, `names_hash_js`): the shipped
  `audio.js`, `/site/ordpar.js` and `/site/shell-pages.js` carry `var NAMES_HASH = [...]` with the
  build's map, their `?v=` changing with it; with no map the committed line stays; the line must
  stand in `audio.js` exactly once; the deck's seams still stand once each;
* **the address by origin, the names** (`audio.js` `namesUrl`, `ordered`, under bun): on
  `https://ordpar.no` the files Worker's `https://ordpar-files.ordpar.workers.dev/audio/o/<k>.<hash>.json`;
  on any other origin (a look build, the tests, `www.`) `/audio/o/<k>.<hash>.json` on the page's own
  host; no request at all for a block the map has no file for;
* **the pages' `?v=` put right** (`build_site.py` `carrier_tokens`, `refresh_tokens`): when the map
  changes after the pages were written, each page's link to a script carrying it gets the new hash,
  and nothing else in the page changes; the build sets the map before the first page and again
  after the names are written, before the scripts.

Each fails on the build before the move (no hashed names, no map, no `namesUrl`, no
`refresh_tokens`). Stdlib unittest; the bun part skips without bun.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
ROOT = os.path.dirname(ORDPAR)
sys.path.insert(0, ROOT)

from ordpar.sitegen import audio, page  # noqa: E402

SITE = os.path.join(ORDPAR, "site")
FILES = "https://ordpar-files.ordpar.workers.dev"


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def sha10(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


class HashedNames(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp(prefix="ordpar-files156-")
        self.folder = os.path.join(self.out, "audio", "o")

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def files(self):
        return sorted(os.listdir(self.folder))

    def test_named_by_content(self):
        audio.write_ordered(self.out, {24627: ["a", {"t": "b"}], 2: ["c"]}, replace=True)
        b49 = '{"24627":["a",{"t":"b"}]}'
        b0 = '{"2":["c"]}'
        self.assertEqual(self.files(), sorted(["49.%s.json" % sha10(b49), "0.%s.json" % sha10(b0)]))
        self.assertEqual(read(self.folder, "49.%s.json" % sha10(b49)), b49)
        self.assertEqual(audio.content_hash(b49.encode("utf-8")), sha10(b49))
        m = audio.names_map(self.out)
        self.assertEqual(len(m), 50)
        self.assertEqual((m[0], m[49]), (sha10(b0), sha10(b49)))
        self.assertEqual(set(m[1:49]), {""})
        self.assertEqual(audio.ordered_path(self.out, 49), os.path.join(self.folder, "49.%s.json" % sha10(b49)))
        self.assertIsNone(audio.ordered_path(self.out, 3))
        self.assertIsNone(audio.ordered_path(self.out, 400))

    def test_a_change_renames_and_the_old_name_goes(self):
        audio.write_ordered(self.out, {24627: ["a"]}, replace=True)
        first = self.files()
        audio.write_ordered(self.out, {24627: ["b"]}, replace=True)
        self.assertEqual(len(self.files()), 1)
        self.assertNotEqual(self.files(), first)
        audio.write_ordered(self.out, {24627: ["b"]}, replace=True)      # unchanged: the same name
        self.assertEqual(self.files(), ["49.%s.json" % sha10('{"24627":["b"]}')])

    def test_a_partial_run_keeps_the_other_articles(self):
        audio.write_ordered(self.out, {24627: ["a"], 24628: ["b"]}, replace=True)
        audio.write_ordered(self.out, {24627: ["z"]}, replace=False)
        (only,) = self.files()
        self.assertEqual(json.loads(read(self.folder, only)), {"24627": ["z"], "24628": ["b"]})
        audio.write_ordered(self.out, {24627: [], 24628: []}, replace=False)   # emptied: removed
        self.assertEqual(self.files(), [])
        self.assertEqual(audio.names_map(self.out), [])

    def test_an_earlier_builds_bare_name_is_removed(self):
        os.makedirs(self.folder)
        with open(os.path.join(self.folder, "49.json"), "w", encoding="utf-8") as f:
            f.write('{"24628":["old"]}')
        with open(os.path.join(self.folder, "7.json"), "w", encoding="utf-8") as f:
            f.write('{"3501":["old"]}')
        audio.write_ordered(self.out, {24627: ["a"]}, replace=False)       # partial: reads 49.json
        (k49,) = [n for n in self.files() if n.startswith("49.")]
        self.assertEqual(json.loads(read(self.folder, k49)), {"24627": ["a"], "24628": ["old"]})
        self.assertIn("7.json", self.files())                            # untouched by a partial run
        audio.write_ordered(self.out, {24627: ["a"]}, replace=True)        # whole: every bare name goes
        self.assertEqual(self.files(), ["49.%s.json" % sha10('{"24627":["a"]}')])

    def test_measured(self):
        got = audio.write_ordered(self.out, {24627: ["a", {"t": "b"}]}, replace=True)
        self.assertEqual((got["files"], got["articles"], got["names"]), (1, 1, 2))


class TheMap(unittest.TestCase):
    def tearDown(self):
        page.set_names_hash([])

    def test_the_slot(self):
        src = read(SITE, "audio.js")
        self.assertEqual(src.count(page.NAMES_HASH_SLOT), 1)
        self.assertEqual(page.NAMES_HASH_SLOT, "var NAMES_HASH = [];")
        with self.assertRaises(ValueError):
            page.names_hash_js(src + "\n" + page.NAMES_HASH_SLOT)

    def test_written_into_the_shipped_scripts(self):
        page.set_names_hash([])
        before = {u: page.asset(u) for u in (page.AUDIO_JS_HREF, page.JS_ALL_HREF, page.SHELL_PAGES_JS_HREF)}
        self.assertIn("var NAMES_HASH = [];", page.shipped(page.AUDIO_JS_HREF))
        self.assertTrue(page.set_names_hash(["0123456789", "", "abcdefabcd"]))
        self.assertFalse(page.set_names_hash(["0123456789", "", "abcdefabcd"]))   # unchanged
        line = 'var NAMES_HASH = ["0123456789","","abcdefabcd"];'
        for u in (page.AUDIO_JS_HREF, page.JS_ALL_HREF, page.SHELL_PAGES_JS_HREF):
            with self.subTest(u):
                self.assertEqual(page.shipped(u).count(line), 1)
                self.assertNotEqual(page.asset(u), before[u])
        page.set_names_hash([])
        self.assertEqual(page.asset(page.JS_ALL_HREF), before[page.JS_ALL_HREF])

    def test_the_deck_seams_still_stand(self):
        # `deck/assets.py` AUDIO_SEAMS: each replaced line exactly once in the shipped audio.js
        page.set_names_hash(["0123456789"])
        js = page.shipped(page.AUDIO_JS_HREF)
        for s in ("function names(id) {", "function urlOf(entry, key) {", "function ahead() {",
                  "root.querySelectorAll('script[data-a-cells]')", "JSON.parse(s.textContent || '')"):
            self.assertEqual(js.count(s), 1, s)
        self.assertIn("WORKER: WORKER", js)

    def test_the_build_sets_it_twice(self):
        src = read(ORDPAR, "build_site.py")
        first = src.index("page_mod.set_names_hash([] if")
        loop = src.index("got = b.page(aid)")
        names = src.index("audio_mod.write_ordered(")
        again = src.index("if page_mod.set_names_hash(audio_mod.names_map(a.out)):")
        assets = src.index("assets = write_assets(a.out)")
        self.assertLess(first, loop)
        self.assertLess(loop, names)
        self.assertLess(names, again)
        self.assertLess(again, assets)


ADDRESS_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const out = {};
for (const origin of ['https://ordpar.no', 'http://127.0.0.1:8098', 'https://www.ordpar.no']) {
  const fetched = [];
  const g = { document: { readyState: 'complete', addEventListener() {}, querySelectorAll() { return []; },
      head: null, documentElement: { getAttribute() { return null; } } },
    localStorage: { getItem: () => null }, location: { origin },
    fetch: (u, o) => { fetched.push([u, o && o.credentials]);
      return Promise.resolve(new Response(JSON.stringify({ "24627": ["1111111111111111", { "hus": "2222222222222222" }] }))); } };
  new Function('globalThis', src)(g);
  const A = g.ordparAudio;
  const e = await A.ordered(24627);
  const none = await A.ordered(1001);
  out[origin] = { url49: A.namesUrl(49, origin), url0: A.namesUrl(0, origin), url2: A.namesUrl(2, origin),
    url9: A.namesUrl(9, origin), fetched, first: e && e['#0'], n: e && e['#n'], none, FILES: A.FILES };
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("bun"), "no bun on PATH")
class TheAddress(unittest.TestCase):
    """`audio.js` as shipped with a map: block 0 and block 49 have a file, block 2 none."""

    @classmethod
    def setUpClass(cls):
        m = [""] * 50
        m[0], m[49] = "aaaaaaaaaa", "0123456789"
        page.set_names_hash(m)
        try:
            js = page.shipped(page.AUDIO_JS_HREF)
        finally:
            page.set_names_hash([])
        cls.tmp = tempfile.mkdtemp(prefix="ordpar-files156-js-")
        with open(os.path.join(cls.tmp, "audio.js"), "w", encoding="utf-8") as f:
            f.write(js)
        with open(os.path.join(cls.tmp, "address.mjs"), "w", encoding="utf-8") as f:
            f.write(ADDRESS_JS)
        p = subprocess.run(["bun", os.path.join(cls.tmp, "address.mjs"), os.path.join(cls.tmp, "audio.js")],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        if p.returncode != 0:
            raise AssertionError(p.stderr)
        cls.got = json.loads(p.stdout.strip().splitlines()[-1])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_site_reads_the_files_worker(self):
        g = self.got["https://ordpar.no"]
        self.assertEqual(g["FILES"], FILES)
        self.assertEqual(g["url49"], FILES + "/audio/o/49.0123456789.json")
        self.assertEqual(g["url0"], FILES + "/audio/o/0.aaaaaaaaaa.json")
        self.assertEqual(g["fetched"], [[FILES + "/audio/o/49.0123456789.json", "same-origin"]])
        self.assertEqual((g["first"], g["n"]), ("1111111111111111", 1))

    def test_anywhere_else_its_own_host(self):
        for origin in ("http://127.0.0.1:8098", "https://www.ordpar.no"):
            with self.subTest(origin):
                g = self.got[origin]
                self.assertEqual(g["url49"], "/audio/o/49.0123456789.json")
                self.assertEqual(g["fetched"], [["/audio/o/49.0123456789.json", "same-origin"]])

    def test_no_file_no_request(self):
        for origin, g in self.got.items():
            with self.subTest(origin):
                self.assertIsNone(g["url2"])
                self.assertIsNone(g["url9"])
                self.assertIsNone(g["none"])            # block 2 (id 1001): fails, as a missing file
                self.assertEqual(len(g["fetched"]), 1)


class TheTokens(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ordpar-files156-tok-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        from ordpar.sitegen import page as p
        p.set_names_hash([])

    def test_refresh_tokens(self):
        from ordpar import build_site
        page.set_names_hash([])
        old = build_site.carrier_tokens()
        self.assertIn("/site/c/ordpar.js?v=", old)
        self.assertIn("/site/c/shell-pages.js?v=", old)
        self.assertIn("/site/c/audio.js?v=", old)
        page.set_names_hash(["0123456789"])
        new = build_site.carrier_tokens()
        for link in old:
            self.assertNotEqual(old[link], new[link], link)
        body = ('<!doctype html><title>x</title><script src="/site/c/theme.js?v=1111111111"></script>'
                '<p>/site/c/ordpar.js?v=%s</p><script src=/site/c/ordpar.js?v=%s defer></script>'
                % (old["/site/c/ordpar.js?v="], old["/site/c/ordpar.js?v="]))
        a = os.path.join(self.tmp, "a.html")
        b = os.path.join(self.tmp, "b.html")
        with open(a, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
        with open(b, "w", encoding="utf-8", newline="\n") as f:
            f.write("<p>no script</p>")
        n = build_site.refresh_tokens([a, b, os.path.join(self.tmp, "gone.html")], old, new)
        self.assertEqual(n, 1)
        got = read(a)
        self.assertEqual(got, body.replace("/site/c/ordpar.js?v=" + old["/site/c/ordpar.js?v="],
                                           "/site/c/ordpar.js?v=" + new["/site/c/ordpar.js?v="]))
        self.assertIn("theme.js?v=1111111111", got)
        self.assertEqual(read(b), "<p>no script</p>")
        self.assertEqual(build_site.refresh_tokens([a], new, new), 0)      # nothing changed


if __name__ == "__main__":
    unittest.main()
