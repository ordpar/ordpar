# -*- coding: utf-8 -*-
"""The savings package's part B (site decisions 156, P1) in a browser: the changeover.

For some minutes after a deploy a reader's browser can hold a page from before beside the scripts
and sheets from after, or the other way round, and a tab opened before keeps its scripts while it
fetches new pages for its small articles and its search results. The class names differ between
the two (`ordpar/sitegen/classes.py`), so this pins that no mix breaks the site
(`browser/classes156.js`, the build before served in place of chosen addresses by the browser):

* **a page from before** (its long names, linking `/site/<file>`, the long copies of today's
  scripts and sheets) is drawn as today's page is — the same computed style for the header, the
  headword, a definition, a cross-reference, the level box, the Inflection button, a section's
  title and the footer — and a small article opened from it (today's page, fetched and read in
  the long names, `lookup.js` `ownClasses`) as today's;
* **a small article whose page is from before** (an installed copy not yet updated, a cached
  page), opened from today's page, is drawn as today's;
* **a tab from before** (its page and its scripts both from before) asked for a small article
  goes to the article's page, which is drawn in full as today's — the old script cannot cut a new
  page, and follows the link instead;
* **the search page from before** with today's long scripts shows a looked-up article in full,
  drawn as today's search draws it; with its scripts from before too, it lists the article as a
  link (the old script's own fallback).

Each page bypasses the site's service worker: a request the worker answers is out of the
interception's sight, and in a fresh context it answers them all until its first look at its cache
has settled, so under load a small article came from today's build instead of the build before
(failed in the deploy gate, passed alone, 2026-12-06; the note at the top of `classes156.js`).

The build before part B is `ORDPAR_TEST_BEFORE`, else this machine's deploy clone
(`ordpar/local-paths.json` `deploy_clone`) while it is still in the long names. Skipped without
Edge, bun, a build in short names or a build before. Fails on a build without the long copies at
`/site/` or without `ownClasses` (a page from before unstyled, a small article empty).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import harness  # noqa: E402
from ordpar import local_paths  # noqa: E402

BEFORE = os.environ.get("ORDPAR_TEST_BEFORE") or local_paths.get("deploy_clone") or ""
PAGE, TARGET, QUERY, QUERY_ID = 24627, 23742, "abbed", 13


def skip_reason():
    why = harness.skip_reason()
    if why:
        return why
    if not os.path.exists(os.path.join(harness.OUT, "site", "classmap.json")):
        return "the build at %s is not in short class names" % harness.OUT
    if not BEFORE or not os.path.exists(os.path.join(BEFORE, "bm-en", str(PAGE), "index.html")):
        return "no build from before part B (ORDPAR_TEST_BEFORE)"
    if os.path.exists(os.path.join(BEFORE, "site", "classmap.json")):
        return "the build at %s is already in short class names" % BEFORE
    return None


SKIP = skip_reason()
R = {}


def setUpModule():
    if SKIP:
        print("test_ordpar_browser_classes156: skipped —", SKIP)
        return
    site = harness.Site()
    try:
        R.update(site.check("classes156.js", {"before": BEFORE, "page": PAGE, "target": TARGET,
                                              "query": QUERY, "searchId": QUERY_ID},
                            timeout=600, mapped=False))
    finally:
        site.close()


@unittest.skipIf(SKIP, SKIP or "")
class Changeover(unittest.TestCase):
    def assertSameStyle(self, got, want, what):
        self.assertTrue(want and all(v is not None for v in want.values()), "%s: today's %r" % (what, want))
        self.assertEqual(got, want, what)

    def test_today(self):
        new = R["new"]
        self.assertTrue(all(u.startswith("/site/c/") for u in new["links"] if u.startswith("/site/")), new["links"])
        self.assertTrue(new["mini"]["filled"], new["mini"])

    def test_page_from_before(self):
        old = R["oldpage"]
        self.assertEqual(old["served"][:1], ["/bm-en/%d/" % PAGE])
        self.assertTrue(any(u.startswith("/site/ordpar.css") for u in old["links"]), old["links"])
        self.assertSameStyle(old["style"], R["new"]["style"], "a page from before")
        self.assertTrue(old["mini"]["filled"], old["mini"])
        self.assertSameStyle(old["mini"]["style"], R["new"]["mini"]["style"], "its small article")

    def test_small_article_from_before(self):
        got = R["oldfetched"]
        self.assertIn("/bm-en/%d/" % TARGET, got["served"])
        self.assertTrue(got["mini"]["filled"], got["mini"])
        self.assertSameStyle(got["mini"]["style"], R["new"]["mini"]["style"], "a small article from before")

    def test_tab_from_before(self):
        got = R["oldtab"]
        self.assertTrue(any(p.startswith("/site/") for p in got["served"]), got["served"])
        self.assertFalse(got["mini"]["filled"])
        self.assertEqual(got.get("landed", {}).get("where"), "/bm-en/%d/" % TARGET, got)
        header = got["landed"]["style"]["ordpar-header"]
        self.assertEqual(header, R["new"]["style"]["ordpar-header"])
        self.assertIsNotNone(got["landed"]["style"]["ordbok-def"])

    def test_search_from_before(self):
        new, old, tab = R["newsearch"], R["oldsearch"], R["oldtabsearch"]
        self.assertTrue(new["full"], new)
        self.assertEqual(old["served"][:1], ["/bm-en/"])
        self.assertTrue(old["full"], old)
        self.assertSameStyle(old["style"], new["style"], "a search page from before")
        self.assertFalse(tab["full"], tab)
        self.assertTrue(tab["list"], tab)


if __name__ == "__main__":
    unittest.main()
