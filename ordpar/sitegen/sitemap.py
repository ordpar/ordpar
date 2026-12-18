# -*- coding: utf-8 -*-
"""The sitemap: `/sitemap.xml` is a sitemap index over several sitemap files at the site's root
(site decisions 128, 190, 156). Both builds write it through `write` alone: the article build
(`build_site.write_sitemap`, the site pages and every translated article page) and then the
index build (`build_index.write_word_pages`, the same with every form page).

* `sitemap-pages.xml`: the site's own pages (home, About, Help, Coming, More, the change
  lists, Thanks where built), then the form pages, in the order given;
* `sitemap-articles-<n>.xml`: the translated article pages `/bm-en/<id>/` by article id band,
  `BAND` ids each (band 1 the ids below 50,000, band 2 those from 50,000 to 99,999, …), in id
  order. A band holds at most `BAND` ids, so its file can never pass `MAX_URLS`, and a page
  stays in the same file from build to build. A band with no article gets no file.

Every address is absolute and listed once over all the files; no `<lastmod>` (the build knows
no true date per page). A `sitemap-*.xml` in the folder that the index does not list is
removed. `problems` names any file over the protocol's limits, which both builds treat as a
failure. `robots.txt` (`ordpar/root/`) names `/sitemap.xml`.

Reading: `listed_files` (the files an index lists), `read_files` and `read_locs` (each file
and every address, through the index; from a folder with `from_folder`, or over HTTP),
`article_ids` (the article ids of the article files alone).
"""
import html
import os
import re

from . import head as head_mod

SITE_URL = head_mod.SITE_URL
PAIR = "bm-en"
INDEX = "sitemap.xml"
PAGES = "sitemap-pages.xml"
ARTICLES = "sitemap-articles-%d.xml"
#: The article ids one article file covers
BAND = 50000
#: The sitemaps protocol's limits: addresses and uncompressed bytes per sitemap file, and
#: entries per sitemap index
MAX_URLS = 50000
MAX_BYTES = 50000000
MAX_FILES = 50000
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"

_STALE_RE = re.compile(r"^sitemap-.*\.xml$")
_LOC_RE = re.compile(r"<loc>([^<]+)</loc>")
_INDEX_LOC_RE = re.compile(r"<sitemap>\s*<loc>([^<]+)</loc>")
_ARTICLE_FILE_RE = re.compile(r"^sitemap-articles-\d+\.xml$")
_ARTICLE_URL_RE = re.compile(r"^%s/%s/(\d+)/$" % (re.escape(SITE_URL), PAIR))


def band(aid):
    """The article file an id belongs to: 1 for ids below `BAND`, 2 for the next `BAND`, …"""
    return int(aid) // BAND + 1


def _urlset(urls):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="%s">\n' % NS
            + "".join("<url><loc>%s</loc></url>\n" % html.escape(u) for u in urls)
            + "</urlset>\n").encode("utf-8")


def _index(names):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="%s">\n' % NS
            + "".join("<sitemap><loc>%s/%s</loc></sitemap>\n" % (SITE_URL, n) for n in names)
            + "</sitemapindex>\n").encode("utf-8")


def _write(path, blob):
    with open(path, "wb") as f:
        f.write(blob)
    return len(blob)


def write(out, site_paths, article_ids):
    """Write `out/sitemap.xml` (the index) and the sitemap files it lists: `site_paths` (site
    paths such as "/about/" or a form page's "/bm-en/<fold>/", in order) in `PAGES`, and every
    id of `article_ids` as `/bm-en/<id>/` in its band's `ARTICLES` file, in id order; each
    address once over all the files. Then remove every other `sitemap-*.xml` in `out`.
    -> {"urls": addresses over all files, "bytes": bytes of the files and the index,
    "files": the files listed, "index_bytes", "per_file": {name: {"urls", "bytes"}},
    "removed": [names], "problems": `problems(...)`}."""
    seen = set()
    pages = []
    for p in site_paths:
        u = SITE_URL + p
        if u not in seen:
            seen.add(u)
            pages.append(u)
    bands = {}
    for aid in sorted(set(int(a) for a in article_ids)):
        u = SITE_URL + "/%s/%d/" % (PAIR, aid)
        if u not in seen:
            seen.add(u)
            bands.setdefault(band(aid), []).append(u)
    files = [(PAGES, pages)] + [(ARTICLES % n, bands[n]) for n in sorted(bands)]
    per_file = {}
    for name, urls in files:
        per_file[name] = {"urls": len(urls), "bytes": _write(os.path.join(out, name), _urlset(urls))}
    names = [n for n, _u in files]
    index_bytes = _write(os.path.join(out, INDEX), _index(names))
    removed = []
    for e in sorted(os.listdir(out)):
        if _STALE_RE.match(e) and e not in per_file and os.path.isfile(os.path.join(out, e)):
            os.remove(os.path.join(out, e))
            removed.append(e)
    result = {"urls": sum(v["urls"] for v in per_file.values()),
              "bytes": sum(v["bytes"] for v in per_file.values()) + index_bytes,
              "files": len(names), "index_bytes": index_bytes, "per_file": per_file,
              "removed": removed}
    result["problems"] = problems(result)
    return result


def problems(result):
    """What in `write`'s result passes the protocol's limits: a file over `MAX_URLS` addresses
    or `MAX_BYTES` bytes, an index over `MAX_FILES` entries or `MAX_BYTES` bytes. -> [messages]."""
    out = []
    for name, v in sorted(result["per_file"].items()):
        if v["urls"] > MAX_URLS:
            out.append("%s holds %d addresses, over the %d one sitemap file may hold"
                       % (name, v["urls"], MAX_URLS))
        if v["bytes"] > MAX_BYTES:
            out.append("%s is %d bytes, over the %d one sitemap file may be"
                       % (name, v["bytes"], MAX_BYTES))
    if result["files"] > MAX_FILES:
        out.append("%s lists %d sitemap files, over the %d one sitemap index may list"
                   % (INDEX, result["files"], MAX_FILES))
    if result["index_bytes"] > MAX_BYTES:
        out.append("%s is %d bytes, over the %d one sitemap index may be"
                   % (INDEX, result["index_bytes"], MAX_BYTES))
    return out


def listed_files(index_text):
    """The file names a sitemap index lists (its `<sitemap><loc>` entries on this site, the
    site's address taken off); [] for a text that is not an index."""
    if "<sitemapindex" not in index_text:
        return []
    names = []
    for u in _INDEX_LOC_RE.findall(index_text):
        u = html.unescape(u)
        names.append(u[len(SITE_URL) + 1:] if u.startswith(SITE_URL + "/") else u)
    return names


def read_files(read):
    """The files the sitemap index lists, each with its text and its addresses: `read(name)`
    gives the text of a file at the site's root ("sitemap.xml", "sitemap-pages.xml", …; from
    disk or over HTTP), or None. In the index's order, a missing file with text None and no
    addresses. -> [(name, text, [urls])]; [] without an index."""
    index = read(INDEX)
    if index is None:
        return []
    got = []
    for name in listed_files(index):
        text = read(name)
        got.append((name, text, [html.unescape(u) for u in _LOC_RE.findall(text or "")]))
    return got


def read_locs(read):
    """Every address the sitemap lists, through the index (`read_files`): the files in the
    index's order, each file's addresses in its order. -> [urls]."""
    return [u for _n, _t, urls in read_files(read) for u in urls]


def from_folder(out):
    """A `read` for `read_locs` over a built folder."""
    def read(name):
        p = os.path.join(out, name)
        if not os.path.isfile(p):
            return None
        with open(p, encoding="utf-8") as f:
            return f.read()
    return read


def article_ids(out):
    """The article ids the article files the index in `out` lists hold (never the index's own
    entries, never `sitemap-pages.xml`), sorted; [] without an index."""
    read = from_folder(out)
    index = read(INDEX)
    if index is None:
        return []
    ids = []
    for name in listed_files(index):
        if not _ARTICLE_FILE_RE.match(name):
            continue
        for u in _LOC_RE.findall(read(name) or ""):
            m = _ARTICLE_URL_RE.match(html.unescape(u))
            if m:
                ids.append(int(m.group(1)))
    return sorted(ids)
