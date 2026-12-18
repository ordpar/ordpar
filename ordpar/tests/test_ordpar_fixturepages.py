# -*- coding: utf-8 -*-
"""The fixture pages' helper (`fixturepages.py`): chosen articles rendered untranslated, whatever the
library says, into a scratch folder a test reads or serves over the build.

* **Withheld, an article is untranslated**: *hus* (24627), translated in the library, withheld: its
  page says `data-translated="0"`, its article is Norwegian (`lang="nb"`, no English line), its set
  phrases withheld with it; `exprs=False` keeps their rows.
* **A page that links it stays as it was, a Norwegian-only page's link bare**: *hus*'s compound
  *hundehus* (24530) withheld, *hus* still translated; on Norwegian-only *telg* (60230, itself
  withheld), whose links carry their target's English (decisions 119), the link to *ormetelg*
  (43372) with no peek once *ormetelg* is withheld, and with its peek otherwise.
* **A set phrase named alone**: one of *hus*'s set phrases withheld: *hus* translated, the phrase
  in its untranslated group (`Builder.untranslated_on_translated`).
* **The same as the build**: with nothing withheld, *hus*'s page byte for byte as the build of the
  same library wrote it (skipped when the build is of another library).
* **The folder**: the page files where the harness serves them (`bm-en/<id>/index.html`), read in
  full (`html`) or as written (`raw`); `site=True` adds `/site/` and the shell pages but not the
  front page; `close` (or the `with` block) removes the folder; a withheld article the mirror
  corrections name is refused, and a fixture page that would not be untranslated fails plainly.

The index side (`render(..., index=True)`, `fixtureindex`):

* **A withheld article with no library row changes nothing**: *reile* I (126161) withheld, nothing
  is built or laid, and every site path is the build's (`site_path`).
* **Withheld rows, the index build's state**: *renning* III (126129) and *reile* II (47868)
  withheld: neither in the fixture's `translated.json`; *renning*'s word page lists III "Norwegian
  only" with its Norwegian line, as the build's *reile* page lists *reile* I, untranslated in the
  library; III's list-view row (`snip/`) Norwegian; *renning*'s similar-word row still translated
  (I and II are); III's page untranslated, its "N more entries" link to *renning*'s page; *reile*
  then has no word page (its first article untranslated), which the fixture names in `removed`,
  and a test that reads that page is refused (`words`). A second fixture of the same rows is laid
  from the cache.
* **Nothing withheld, the build's own files**: the index build run by `fixtureindex` with no row
  withheld writes every index file byte for byte as the build's (`index.json`, the manifest no
  script reads, left out) and the word and form pages of *reile*, *sabler*, *renning*, *hus* and
  *røst* as the build wrote them (skipped when the build is of another library or other code).

Skipped without the mirror (`ordpar/local-paths.json` `mirror`); the build comparison also without
a build. The index side's first run after a build (or a change to its inputs) takes a few minutes
(the mirror pass and two index builds); later runs read the cache. Stdlib unittest.
"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixturepages as F  # noqa: E402
import examplepins  # noqa: E402

HUS, HUNDEHUS, TELG, ORMETELG = 24627, 24530, 60230, 43372
SKIP = F.available()


def _peek_after(html, aid):
    m = re.search(r'<a class="ordbok-xword" href="/bm-en/%d/"[^>]*>.*?</a>(<span class="ordbok-xpeek[^>]*>)?'
                  % aid, html)
    return m


@unittest.skipIf(SKIP, SKIP or "")
class Withheld(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rows = {r["id"]: r for r in F.base()[0]}
        cls.exprs = list(cls.rows[HUS].get("exprs") or [])
        cls.fx = F.render(__file__, [HUS], [HUS])

    @classmethod
    def tearDownClass(cls):
        cls.fx.close()

    def test_a_untranslated_on_its_page(self):
        self.assertEqual(examplepins.page_state(HUS, out=self.fx.path)["translated"], "0")
        html = self.fx.html(HUS)
        art = html[html.index('<article class="ordpar-card'):html.index("</article>")]
        self.assertRegex(art, r'class="ordbok ordpar-article" lang="nb"')
        self.assertNotRegex(art, r'class="ordbok-def" lang="en"')
        self.assertFalse(self.fx.rendered[HUS]["translated"])

    def test_b_its_set_phrases_withheld_with_it(self):
        self.assertTrue(self.exprs)
        self.assertTrue(set(self.exprs) <= self.fx.untranslated)
        self.assertEqual(F.withheld([HUS], exprs=False), frozenset([HUS]))
        st = F.store(F.withheld([HUS], exprs=False))
        self.assertNotIn(HUS, st.library)
        self.assertTrue(all(e in st.library for e in self.exprs))

    def test_c_the_library_is_not_changed(self):
        # the rows are read, never written: the base still holds hus, and a store without
        # anything withheld has it
        self.assertIn(HUS, self.rows)
        self.assertIn(HUS, F.store(()).library)


@unittest.skipIf(SKIP, SKIP or "")
class LinksAndSetPhrases(unittest.TestCase):

    def test_a_a_linking_page_as_it_was_its_link_bare(self):
        with F.render(__file__, [HUS], [HUNDEHUS]) as fx:
            self.assertEqual(examplepins.page_state(HUS, out=fx.path)["translated"], "1")
        with F.render(__file__, [TELG], [TELG, ORMETELG]) as fx, F.render(__file__, [TELG], [TELG]) as plain:
            withheld, kept = _peek_after(fx.html(TELG), ORMETELG), _peek_after(plain.html(TELG), ORMETELG)
            self.assertTrue(withheld and kept)
            self.assertIsNone(withheld.group(1), withheld.group(0))
            self.assertIsNotNone(kept.group(1), kept.group(0))

    def test_b_a_set_phrase_named_alone(self):
        phrase = next(r for r in F.base()[0] if r["id"] == HUS)["exprs"][0]
        with F.render(__file__, [HUS], [phrase]) as fx:
            self.assertTrue(fx.rendered[HUS]["translated"])
            b = F.builder([phrase])
            self.assertEqual(b.untranslated_on_translated.get(HUS), [phrase])
            self.assertIn("ordpar-untr", fx.html(HUS))


@unittest.skipIf(SKIP, SKIP or "")
class TheFolder(unittest.TestCase):

    def test_a_served_where_the_harness_looks_and_removed(self):
        fx = F.render(__file__, [HUS], [HUS], site=True)
        try:
            self.assertTrue(os.path.isfile(os.path.join(fx.path, "bm-en", str(HUS), "index.html")))
            self.assertEqual(fx.html(HUS), __import__("builtpage").full(fx.raw(HUS)))
            self.assertTrue(os.path.isdir(os.path.join(fx.path, "site")))
            self.assertFalse(os.path.exists(os.path.join(fx.path, "index.html")))   # the build's own
        finally:
            fx.close()
        self.assertFalse(os.path.exists(fx.path))

    def test_b_refuses_a_corrected_article(self):
        corrected = sorted(i for i in F.corrected_ids() if isinstance(i, int))
        if not corrected:
            self.skipTest("no mirror corrections in this checkout")
        with self.assertRaises(F.FixtureError) as cm:
            F.render(__file__, [], [corrected[0]])
        self.assertIn("mirror corrections", str(cm.exception))

    def test_c_a_page_that_would_not_be_untranslated_fails(self):
        # the check `render` makes on each withheld page it wrote (`examplepins.page_state`), made
        # to read a translated page: it fails plainly, and the folder is removed
        made = []
        real_state, real_mkdtemp = F.examplepins.page_state, F.tempfile.mkdtemp
        F.examplepins.page_state = lambda aid, out=None: {"translated": "1", "lemma": "hus", "snip": "house"}
        F.tempfile.mkdtemp = lambda **kw: made.append(real_mkdtemp(**kw)) or made[-1]
        try:
            with self.assertRaises(F.FixtureError) as cm:
                F.render(__file__, [HUS], [HUS])
        finally:
            F.examplepins.page_state, F.tempfile.mkdtemp = real_state, real_mkdtemp
        self.assertIn("not untranslated", str(cm.exception))
        self.assertTrue(made)
        self.assertFalse(os.path.exists(made[0]))


def _git(*args):
    r = subprocess.run(["git", "-C", F.REPO] + list(args), capture_output=True)
    return r.stdout.decode().strip() if r.returncode == 0 else None


@unittest.skipIf(SKIP, SKIP or "")
class TheSameAsTheBuild(unittest.TestCase):

    def test_nothing_withheld_byte_for_byte(self):
        built = os.path.join(F.out_dir(), "bm-en", str(HUS), "index.html")
        try:
            with open(os.path.join(F.out_dir(), "build.json"), encoding="utf-8") as fh:
                commit = json.load(fh).get("library_commit") or ""
        except (OSError, ValueError):
            self.skipTest("no build in %s" % F.out_dir())
        if not os.path.isfile(built):
            self.skipTest("no page %d in %s" % (HUS, F.out_dir()))
        then = _git("rev-parse", "%s:articles.jsonl" % commit) if re.fullmatch(r"[0-9a-f]{7,40}", commit) else None
        now = _git("hash-object", os.path.join(F.REPO, "articles.jsonl"))
        if not then or then != now:
            self.skipTest("the build is of another library (%s)" % commit)
        # The `?v=` version marks follow the working tree's site files, which may have been edited
        # since the build; the page itself must still be the same, byte for byte.
        ver = re.compile(r"\?v=[0-9a-f]+")
        with F.render(__file__, [HUS]) as fx, open(built, encoding="utf-8") as fh:
            self.assertEqual(ver.sub("?v=", fx.raw(HUS)), ver.sub("?v=", fh.read()))


RENNING_III, REILE_II, REILE_I = 126129, 47868, 126161


def _built_library():
    """None when the build in `out_dir()` is of the library in the working tree, else the reason."""
    try:
        with open(os.path.join(F.out_dir(), "build.json"), encoding="utf-8") as fh:
            commit = json.load(fh).get("library_commit") or ""
    except (OSError, ValueError):
        return "no build in %s" % F.out_dir()
    then = _git("rev-parse", "%s:articles.jsonl" % commit) if re.fullmatch(r"[0-9a-f]{7,40}", commit) else None
    now = _git("hash-object", os.path.join(F.REPO, "articles.jsonl"))
    return None if then and then == now else "the build is of another library (%s)" % commit


def _row(html, aid):
    """A word page's row of article `aid` (`<div class="ordpar-row" data-id=…>…</div>`), or None."""
    m = re.search(r'<div class="ordpar-row" data-id="%d".*?</div>\s*(?=<div class="ordpar-row"|</div>|<h2|<p)'
                  % aid, html, re.S)
    return m.group(0) if m else None


@unittest.skipIf(SKIP, SKIP or "")
class TheIndexSide(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import fixtureindex
        cls.FI = fixtureindex
        reason = fixtureindex.available()
        if reason:
            raise unittest.SkipTest(reason)
        cls.fx = F.render(__file__, untranslated=[RENNING_III, REILE_II], index=True)

    @classmethod
    def tearDownClass(cls):
        cls.fx.close()

    def test_a_no_row_nothing_laid(self):
        with F.render(__file__, untranslated=[REILE_I], index=True, words=["reile"]) as fx:
            self.assertEqual(fx.index["withheld_rows"], [])
            self.assertEqual(os.listdir(fx.path), [])
            for p in ("/bm-en/reile/", "index/translated.json"):
                self.assertEqual(os.path.dirname(fx.site_path(p)).startswith(F.out_dir()), True, p)

    def test_b_untranslated_in_the_index(self):
        ix = self.fx.index
        self.assertEqual(ix["withheld_rows"], [REILE_II, RENNING_III])
        tr = set(json.loads(self.fx.read("index/translated.json")))
        self.assertFalse({RENNING_III, REILE_II} & tr)
        built = set(json.loads(open(os.path.join(F.out_dir(), "index", "translated.json"), encoding="utf-8").read()))
        self.assertEqual(built - tr, {RENNING_III, REILE_II} & built)
        self.assertIn("translated.json", ix["files"])

    def test_c_the_word_page_row_as_a_real_untranslated_one(self):
        import builtpage
        mine = builtpage.full(self.fx.read("/bm-en/renning/"))
        self.assertTrue(os.path.isfile(os.path.join(self.fx.path, "bm-en", "renning", "index.html")))
        row = _row(mine, RENNING_III)
        self.assertTrue(row, "no row for renning III")
        self.assertIn('<span class="ordpar-tag">Norwegian only</span>', row)
        self.assertIn('lang="nb"', row)
        # the build's *reile* page, whose I has no library row: the same markup for an untranslated row
        real = builtpage.read(F.out_dir(), "bm-en", "reile", "index.html")
        rrow = _row(real, REILE_I)
        if rrow is None or "Norwegian only" not in rrow:
            self.skipTest("reile I is no longer untranslated in the build")
        def shape(r):                              # the markup, its texts and numbers blanked
            return re.sub(r"\d+", "#", re.sub(r">[^<]*<", "><", r))
        self.assertEqual(shape(row), shape(rrow))
        others = [int(i) for i in re.findall(r'<div class="ordpar-row" data-id="(\d+)"', mine) if int(i) != RENNING_III]
        self.assertEqual(len(others), 2)
        for aid in others:                         # renning's translated rows keep no tag
            self.assertNotIn("Norwegian only", _row(mine, aid))

    def test_d_list_row_and_similar_row(self):
        from ordpar import build_index as BI
        snip = json.loads(self.fx.read("index/snip/%s.json" % BI.snippet_key("renning")))
        self.assertIn(str(RENNING_III), snip)
        self.assertNotIn(RENNING_III, {int(k) for k in snip.get("_g", [])} if isinstance(snip.get("_g"), list) else set())
        built = json.loads(open(os.path.join(F.out_dir(), "index", "snip", BI.snippet_key("renning") + ".json"),
                                encoding="utf-8").read())
        self.assertNotEqual(snip[str(RENNING_III)], built[str(RENNING_III)])
        hw = json.loads(self.fx.read("index/headwords/%s.json" % BI.letter_key("renning")))
        i = hw["w"].index("renning")
        self.assertEqual((hw["x"][i], int(hw["a"][i], 16)), ("1", 3))     # I and II still translated

    def test_e_its_page_and_the_more_entries_link(self):
        self.assertEqual(examplepins.page_state(RENNING_III, out=self.fx.path)["translated"], "0")
        import builtpage
        t = builtpage.full(self.fx.raw(RENNING_III))
        self.assertIn('href="/bm-en/renning/"', t)

    def test_f_a_page_gone_is_named_and_refused(self):
        self.assertIn("reile", self.fx.index["removed"])
        with self.assertRaises(F.FixtureError) as cm:
            F.render(__file__, untranslated=[RENNING_III, REILE_II], index=True, words=["reile"])
        self.assertIn("no word page", str(cm.exception))

    def test_g_laid_again_from_the_cache(self):
        with F.render(__file__, untranslated=[RENNING_III, REILE_II], index=True) as fx:
            self.assertTrue(fx.index["cached"])
            self.assertEqual(sorted(fx.index["files"]), sorted(self.fx.index["files"]))

    def test_h_nothing_withheld_the_builds_own_files(self):
        reason = _built_library()
        if reason:
            self.skipTest(reason)
        words = ["reile", "sabler", "renning", "hus", "røst"]
        folder, meta, _was = self.FI.cached(frozenset(), frozenset(), dict, searches=words)
        self.assertEqual((meta["files"], meta["gone"]), ([], []),
                         "index files that differ from the build's with nothing withheld")
        for q in words:
            with open(os.path.join(folder, "bm-en", q, "index.html"), "rb") as a, \
                    open(os.path.join(F.out_dir(), "bm-en", q, "index.html"), "rb") as b:
                self.assertEqual(a.read(), b.read(), q)


if __name__ == "__main__":
    unittest.main(verbosity=2)
