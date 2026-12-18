# -*- coding: utf-8 -*-
"""The sitemap index (site decisions 156): `/sitemap.xml` is a `<sitemapindex>` over
`sitemap-pages.xml` (the site pages; until site decisions 214, which amended 190's sitemap, then
the form pages) and `sitemap-articles-<n>.xml` (the
translated article pages by id band of 50,000), written by one writer, `sitegen/sitemap.write`,
for both builds.

* **The writer** (a temporary folder): more than 50,000 article ids across bands give an index
  whose files each hold at most 50,000 addresses, whose union is the input exactly, no address
  twice, each article in its band's file in id order; a band with no article gets no file; a
  stale `sitemap-*.xml` is removed and no other file is touched; the limits (`problems`) per file
  and for the index; `build_site.write_sitemap` writes the article list and the index;
  `wordpages.sitemap_articles` reads the list from the JSON file, else from the article files the
  index lists, never from the index itself (an old single `<urlset>` gives none); `deploy.py`
  publishes the new files (none in `EXCLUDE`).
* **The build** (`ordpar/out/`, or `ORDPAR_TEST_OUT=<folder>`): `sitemap.xml` is a
  `<sitemapindex>`; every file it lists is at the site's root, exists and is a `<urlset>`, and no
  other `sitemap-*.xml` is there; each file within 50,000 addresses and 50,000,000 bytes, the index
  within 50,000 entries; `sitemap-pages.xml` first, the site pages and nothing else (no form page
  since site decisions 214), and every article in its band's file in id order; the union, each
  address once, equals the site pages + every translated article page (`ordpar/.build/sitemap-articles.json` when the
  folder is the repository's own build, `build.json`'s and `index/index.json`'s counts); no
  sitemap file in the offline copy. The live build of 2026-12-03 (the deploy clone, a single
  `<urlset>`) fails these checks; skipped when the folder holds no `sitemap.xml`.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from ordpar.sitegen import sitemap as SM  # noqa: E402
from ordpar.sitegen import wordpages as W  # noqa: E402

DEFAULT_OUT = os.path.join(ROOT, "ordpar", "out")
OUT = os.environ.get("ORDPAR_TEST_OUT") or DEFAULT_OUT
ARTICLES_JSON = os.path.join(ROOT, "ordpar", ".build", "sitemap-articles.json")
SITE = "https://ordpar.no"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ART_RE = re.compile(r"^%s/bm-en/(\d+)/$" % re.escape(SITE))


def _parse(path):
    """(root tag, [loc]) of an XML sitemap file, read with a real XML parser."""
    root = ET.parse(path).getroot()
    return root.tag, [e.text for e in root.iter(NS + "loc")]


class Writer(unittest.TestCase):

    def setUp(self):
        self.out = tempfile.mkdtemp(prefix="ordpar-sitemap156-")

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def test_band(self):
        self.assertEqual([SM.band(i) for i in (1, 49999, 50000, 99999, 100000, 149999, 150000)],
                         [1, 1, 2, 2, 3, 3, 4])

    def test_many_ids_across_bands(self):
        # band 1 full (49,999 ids), band 2 empty, band 3 and band 5 a few: 50,000+ in all
        ids = list(range(1, 50000)) + list(range(100000, 100600)) + [200001, 249999]
        others = ["/", "/about/", "/help/", "/bm-en/gikk/"]
        for stale in ("sitemap-articles-2.xml", "sitemap-articles-9.xml", "sitemap-old.xml"):
            with open(os.path.join(self.out, stale), "w") as f:
                f.write("<urlset/>")
        with open(os.path.join(self.out, "robots.txt"), "w") as f:
            f.write("keep me")
        os.makedirs(os.path.join(self.out, "sitemap-dir.xml"))   # a folder is never removed
        got = SM.write(self.out, others, list(reversed(ids)) + ids[:10])   # repeats are dropped
        self.assertGreater(len(ids), 50000)
        names = ["sitemap-pages.xml", "sitemap-articles-1.xml", "sitemap-articles-3.xml",
                 "sitemap-articles-5.xml"]
        tag, locs = _parse(os.path.join(self.out, "sitemap.xml"))
        self.assertEqual(tag, NS + "sitemapindex")
        self.assertEqual(locs, [SITE + "/" + n for n in names])
        self.assertEqual(got["files"], 4)
        self.assertEqual(sorted(got["removed"]),
                         ["sitemap-articles-2.xml", "sitemap-articles-9.xml", "sitemap-old.xml"])
        on_disk = sorted(n for n in os.listdir(self.out) if n.startswith("sitemap"))
        self.assertEqual(on_disk, sorted(names + ["sitemap.xml", "sitemap-dir.xml"]))
        self.assertTrue(os.path.exists(os.path.join(self.out, "robots.txt")))
        union = []
        for n in names:
            tag, urls = _parse(os.path.join(self.out, n))
            self.assertEqual(tag, NS + "urlset", n)
            self.assertLessEqual(len(urls), SM.MAX_URLS, n)
            self.assertEqual(got["per_file"][n]["urls"], len(urls), n)
            self.assertEqual(got["per_file"][n]["bytes"], os.path.getsize(os.path.join(self.out, n)), n)
            if n.startswith("sitemap-articles-"):
                band = int(n[len("sitemap-articles-"):-4])
                aids = [int(ART_RE.match(u).group(1)) for u in urls]
                self.assertEqual(aids, sorted(aids), n)
                self.assertTrue(all(SM.band(a) == band for a in aids), n)
            union += urls
        self.assertEqual(len(union), len(set(union)))
        want = [SITE + p for p in others] + [SITE + "/bm-en/%d/" % i for i in sorted(set(ids))]
        self.assertEqual(sorted(union), sorted(want))
        self.assertEqual(union[:len(others)], [SITE + p for p in others])
        self.assertEqual(got["urls"], len(want))
        self.assertEqual(got["problems"], [])
        self.assertEqual(SM.read_locs(SM.from_folder(self.out)), union)
        self.assertEqual(SM.article_ids(self.out), sorted(set(ids)))
        self.assertNotIn("<lastmod>", open(os.path.join(self.out, "sitemap-articles-1.xml")).read())

    def test_no_articles(self):
        got = SM.write(self.out, ["/"], [])
        self.assertEqual(got["files"], 1)
        self.assertEqual(SM.listed_files(open(os.path.join(self.out, "sitemap.xml")).read()),
                         ["sitemap-pages.xml"])

    def test_an_emptied_band_is_removed(self):
        SM.write(self.out, ["/"], [5, 60000])
        self.assertTrue(os.path.exists(os.path.join(self.out, "sitemap-articles-2.xml")))
        got = SM.write(self.out, ["/"], [5])
        self.assertEqual(got["removed"], ["sitemap-articles-2.xml"])
        self.assertFalse(os.path.exists(os.path.join(self.out, "sitemap-articles-2.xml")))

    def test_limits(self):
        ok = {"per_file": {"sitemap-pages.xml": {"urls": 50000, "bytes": 50000000}},
              "files": 50000, "index_bytes": 50000000}
        self.assertEqual(SM.problems(ok), [])
        for bad in ({"per_file": {"sitemap-pages.xml": {"urls": 50001, "bytes": 10}}, "files": 1,
                     "index_bytes": 10},
                    {"per_file": {"sitemap-articles-1.xml": {"urls": 10, "bytes": 50000001}},
                     "files": 1, "index_bytes": 10},
                    {"per_file": {}, "files": 50001, "index_bytes": 10},
                    {"per_file": {}, "files": 1, "index_bytes": 50000001}):
            got = SM.problems(bad)
            self.assertEqual(len(got), 1, bad)
        # a pages file past the cap is caught by the writer itself
        got = SM.write(self.out, ["/p%d/" % i for i in range(50001)], [])
        self.assertEqual(len(got["problems"]), 1)
        self.assertIn("sitemap-pages.xml holds 50001 addresses", got["problems"][0])

    def test_sitemap_articles(self):
        js = os.path.join(self.out, "list.json")
        SM.write(self.out, ["/"], [3, 1, 70000])
        self.assertEqual(W.sitemap_articles(self.out, js), [1, 3, 70000])     # from the files
        with open(js, "w") as f:
            json.dump([1, 2], f)
        self.assertEqual(W.sitemap_articles(self.out, js), [1, 2])             # the JSON first
        os.remove(js)
        # never from the index itself: an index whose own entries look like articles, a file it
        # does not list, and the old single urlset all give nothing
        with open(os.path.join(self.out, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="%s">\n'
                    "<url><loc>%s/bm-en/7/</loc></url>\n</urlset>\n" % (NS[1:-1], SITE))
        self.assertEqual(W.sitemap_articles(self.out, js), [])

    def test_build_site_write_sitemap(self):
        from ordpar import build_site
        js = os.path.join(self.out, ".build", "sitemap-articles.json")
        got = build_site.write_sitemap(self.out, [9, 2, 51000], js)
        with open(js) as f:
            self.assertEqual(json.load(f), [2, 9, 51000])
        self.assertEqual(got["files"], 3)
        locs = SM.read_locs(SM.from_folder(self.out))
        self.assertEqual(locs[:len(build_site.indexed_other())],
                         [SITE + p for p in build_site.indexed_other()])
        self.assertEqual(locs[len(build_site.indexed_other()):],
                         [SITE + "/bm-en/%d/" % i for i in (2, 9, 51000)])

    def test_deploy_publishes_them(self):
        from ordpar import deploy
        for n in ("sitemap.xml", "sitemap-pages.xml", "sitemap-articles-1.xml"):
            self.assertNotIn(n, deploy.EXCLUDE)


@unittest.skipUnless(os.path.isfile(os.path.join(OUT, "sitemap.xml")), "no sitemap.xml in %s" % OUT)
class Built(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tag, cls.listed = _parse(os.path.join(OUT, "sitemap.xml"))
        cls.files = {}
        for u in cls.listed:
            n = u[len(SITE) + 1:] if u.startswith(SITE + "/") else u
            p = os.path.join(OUT, n)
            cls.files[n] = (_parse(p)[1], os.path.getsize(p)) if os.path.isfile(p) else None

    def test_a_an_index(self):
        self.assertEqual(self.tag, NS + "sitemapindex", "sitemap.xml is not a sitemap index")
        self.assertLessEqual(len(self.listed), SM.MAX_FILES)
        self.assertLessEqual(os.path.getsize(os.path.join(OUT, "sitemap.xml")), SM.MAX_BYTES)

    def test_b_every_listed_file_and_no_other(self):
        self.assertTrue(self.files, "the index lists no file")
        self.assertEqual(len(self.listed), len(set(self.listed)))
        for u in self.listed:
            self.assertRegex(u, r"^%s/sitemap-[a-z0-9-]+\.xml$" % re.escape(SITE))
        missing = [n for n, v in self.files.items() if v is None]
        self.assertEqual(missing, [])
        other = sorted(n for n in os.listdir(OUT)
                       if re.match(r"^sitemap-.*\.xml$", n) and n not in self.files)
        self.assertEqual(other, [], "sitemap files the index does not list")
        self.assertEqual(list(self.files)[0], "sitemap-pages.xml")

    def test_c_each_within_the_limits(self):
        self.assertTrue(self.files)
        for n, v in self.files.items():
            self.assertIsNotNone(v, n)
            self.assertLessEqual(len(v[0]), SM.MAX_URLS, n)
            self.assertLessEqual(v[1], SM.MAX_BYTES, n)

    def test_d_the_union(self):
        self.assertTrue(self.files)
        union = [u for v in self.files.values() if v for u in v[0]]
        self.assertEqual(len(union), len(set(union)), "an address listed twice")
        pages = (self.files.get("sitemap-pages.xml") or ([], 0))[0]
        site_pages = [SITE + p for p in W.indexed_other(OUT)]
        self.assertEqual(pages[:len(site_pages)], site_pages)
        forms = pages[len(site_pages):]
        self.assertEqual(forms, [], "form pages in the sitemap (site decisions 214)")
        arts = []
        for n, v in self.files.items():
            if n == "sitemap-pages.xml":
                continue
            m = re.match(r"^sitemap-articles-(\d+)\.xml$", n)
            self.assertIsNotNone(m, n)
            ids = [int(ART_RE.match(u).group(1)) for u in v[0]]
            self.assertTrue(ids, "an empty band file: " + n)
            self.assertEqual(ids, sorted(ids), n)
            self.assertTrue(all(SM.band(i) == int(m.group(1)) for i in ids), n)
            arts += ids
        self.assertEqual(len(union), len(site_pages) + len(forms) + len(arts))
        # every translated article page: the article build's own list, when this is its build
        if os.path.abspath(OUT) == os.path.abspath(DEFAULT_OUT) and os.path.isfile(ARTICLES_JSON):
            with open(ARTICLES_JSON, encoding="utf-8") as f:
                self.assertEqual(sorted(arts), sorted(set(json.load(f))))
        build = os.path.join(OUT, "build.json")
        if os.path.isfile(build):
            with open(build, encoding="utf-8") as f:
                s128 = json.load(f)["search_128"]
            self.assertEqual(len(arts), s128["indexed_articles"])
            self.assertEqual(s128["sitemap_files"], 1 + len(set(SM.band(i) for i in arts)))
        with open(os.path.join(OUT, "index", "index.json"), encoding="utf-8") as f:
            p = json.load(f)["pages"]
        self.assertEqual(p["sitemap_urls"], len(union))
        self.assertEqual(p["sitemap_files"], len(self.files))
        self.assertEqual(p["sitemap_other_pages"], len(site_pages))
        self.assertEqual(p["sitemap_form_pages"], 0)            # site decisions 214
        self.assertGreater(p["form_pages_noindex"], 1500)
        self.assertEqual(p["sitemap_articles"], len(arts))
        self.assertGreater(len(arts), 20000)

    def test_e_not_offline(self):
        path = os.path.join(OUT, "offline", "manifest.json")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                self.assertNotIn("sitemap", f.read())


if __name__ == "__main__":
    unittest.main()
