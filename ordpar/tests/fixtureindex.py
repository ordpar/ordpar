# -*- coding: utf-8 -*-
"""The index side of a fixture (`fixturepages.render(..., index=True)`): the search index's files,
the word pages and the form pages as the index build writes them when chosen articles are
untranslated.

Word pages, form pages, the list view's rows, the suggestions and the similar-word rows come from
`build_index.py`, which reads the library and the mirror over the whole dictionary: the shards'
inflected-form order and word-page flags, `translated.json`, the `snip/` files, the `headwords/`
and `tails/` files, the English files and the pages themselves. Withholding an article's library
row from a page render (`fixturepages`) does not reach any of them. So this module runs the index
build's own code with the rows withheld:

* **The mirror pass** (the build's `main` up to its tables: the library pass, the mirror, the
  search scope, the tables, the frequency figures, the inflected-form order's figures, the
  snippets, the levels) is made once for a set of inputs (`base`, about a minute) and kept in the
  cache, so the next process, whatever it withholds, reads it in seconds.
* **The withheld state**: the library pass's rows and the translated ids without the withheld
  articles, and the snippets of the withheld articles replaced by the ones their untranslated
  pages give (`build_site.write_snippets` over the pages `fixturepages` renders); `search_scope`
  is run again, and a withheld article that would change what search covers is refused (the
  kept unlisted articles, site decisions 46).
* **`build_index.write_index`** writes the whole index into a scratch folder, unchanged; while
  it runs, its second read of the frequency list (for the form pages' candidates) is answered
  from the first read's counts, the same figures (`_freq_from`). Then
  **`build_index.write_word_pages`** writes the word and form pages of every search whose
  answer holds a withheld article, over the build's own `site/` files and article pages, so a
  one-article word page takes its article page's title as the build's does (the sitemap's
  article list read as empty for the call: the sitemap it writes in the scratch folder is thrown
  away, and so it does not look for 85,000 article pages that are not there).
* **What the fixture keeps**: the index files that differ from the build's (`index.json`, the
  manifest no script reads, left out), the word and form pages written, and the set of searches
  that have a word page (the article pages' "N more entries" link, `wordpages.patch_article`,
  which `lay` applies to every page in the fixture folder).

**Only what a withheld row changes.** An article named that has no library row is untranslated
already, and the build's own files show it so: with no withheld row, nothing is built and the
fixture serves the build (`Fixture.site_path` falls back to it). So a test whose examples are
still untranslated pays nothing; the build runs only once a batch has reached one of them.

**The cost, and the cache.** A build with rows withheld takes about two minutes the first time
after a change to its inputs (the mirror pass and the index build), and one to two minutes for
another set of rows once the mirror pass is cached; its outputs are kept under
`.cache/ordpar-index-fixtures/` (gitignored), keyed by the rows withheld and by every input the
build reads (the library, the mirror, the frequency list, the snippets, the levels, the two
overrides files, the served build's `build.json` and `index.json`, and the source of
`build_index.py`, `build_site.py`, `ordpar/sitegen/` and the scripts they import), so a later test
file with the same rows withheld, or the same file run again, lays the cached files in well under a
second. A changed input is a new key; entries not used for 14 days are removed when a new one is
written.

**Not carried**: a page the build has that the withheld state would not (a word page whose first
article becomes untranslated) cannot be hidden by an overlay; `lay` names such pages in the
fixture's `index["removed"]` and a test that needs one gone must not rest on the overlay.
"""
import hashlib
import json
import os
import pickle
import shutil
import sys
import tempfile
import time
import unittest
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
REPO = os.path.dirname(ORDPAR)
if REPO not in sys.path:
    sys.path.insert(0, REPO)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

LIBRARY = os.path.join(os.environ.get("ORDBOK_DATA_DIR") or REPO, "articles.jsonl")
CACHE = os.path.join(REPO, ".cache", "ordpar-index-fixtures")
CACHE_DAYS = 14
#: the build's own manifest: no script of the site reads it, and the build rewrites it after the
#: word pages with their counts, so a fixture leaves it out
SKIP_FILES = {"index.json"}

_BASE = {}
_ROWS = {}


class FixtureError(AssertionError):
    """An index fixture that would not show the state asked for."""


# --------------------------------------------------------------------------- the library, light

def row_ids():
    """The ids of the library's rows (`articles.jsonl`), read once per process (a fraction of a
    second: only each line's id is parsed)."""
    if "ids" not in _ROWS:
        ids = set()
        with open(LIBRARY, "rb") as fh:
            for line in fh:
                if line.startswith(b'{"id": '):
                    ids.add(int(line[7:line.index(b",")]))
                elif line.strip():
                    ids.add(json.loads(line)["id"])
        _ROWS["ids"] = ids
    return _ROWS["ids"]


def rows_of(ids):
    """`{id: row}` for the library rows of `ids` (those with one), parsing only those lines."""
    want = {int(i) for i in ids} - set(_ROWS.get("rows", {}))
    if want:
        got = _ROWS.setdefault("rows", {})
        with open(LIBRARY, "rb") as fh:
            for line in fh:
                if line.startswith(b'{"id": '):
                    i = int(line[7:line.index(b",")])
                    if i in want:
                        got[i] = json.loads(line)
        for i in want:
            got.setdefault(i, None)
    return {int(i): _ROWS["rows"][int(i)] for i in ids if _ROWS["rows"].get(int(i)) is not None}


# --------------------------------------------------------------------------- the inputs and the key

def out_dir():
    return os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")


def _paths():
    from ordpar import build_index as BI
    from ordpar import local_paths
    return {"mirror": local_paths.get("mirror"), "freq": local_paths.get("freq"),
            "snippets": BI.SNIPPETS_PATH, "levels": BI.LEVELS_PATH,
            "freq_overrides": BI.OVERRIDES_PATH, "form_overrides": BI.FORM_OVERRIDES_PATH}


def available():
    """None when an index fixture can be built here, else the reason it cannot."""
    p = _paths()
    for k in ("mirror", "freq", "snippets"):
        if not p.get(k) or not os.path.exists(p[k]):
            return "no %s for the index build (%s)" % (k, p.get(k))
    if not os.path.isdir(os.path.join(out_dir(), "index")):
        return "no built index in %s" % out_dir()
    return None


def _sha(path, h=None):
    h = h or hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h


def _sources():
    """The code the index build and the page render run: `build_index.py`, `build_site.py`,
    `ordpar/sitegen/*.py`, `local_paths.py` and the scripts they import from `scripts/`."""
    out = [os.path.join(ORDPAR, n) for n in ("build_index.py", "build_site.py", "local_paths.py")]
    sg = os.path.join(ORDPAR, "sitegen")
    out += sorted(os.path.join(sg, n) for n in os.listdir(sg) if n.endswith(".py"))
    out += sorted(os.path.join(REPO, "scripts", n) for n in ("coverage.py", "gloss.py")
                  if os.path.exists(os.path.join(REPO, "scripts", n)))
    out.append(os.path.join(HERE, "fixtureindex.py"))
    return out


def key(eff, searches=()):
    """The cache key of a build with the rows `eff` withheld (and the pages of `searches` written
    too): those and every input."""
    h = hashlib.sha1()
    h.update(json.dumps([sorted(eff), sorted(searches)], ensure_ascii=False).encode())
    return _inputs(h)


def base_key():
    """The cache key of the mirror pass (`base`): every input."""
    h = hashlib.sha1()
    h.update(b"the mirror pass")
    return _inputs(h)


def _inputs(h):
    _sha(LIBRARY, h)
    p = _paths()
    for k in ("mirror", "freq"):                       # large and read-only: size and time
        st = os.stat(p[k])
        h.update(("%s %d %d" % (k, st.st_size, st.st_mtime_ns)).encode())
    for k in ("snippets", "levels", "freq_overrides", "form_overrides"):
        if p.get(k) and os.path.exists(p[k]):
            _sha(p[k], h)
    for rel in ("build.json", os.path.join("index", "index.json")):
        f = os.path.join(out_dir(), rel)
        if os.path.exists(f):
            _sha(f, h)
    for f in _sources():
        _sha(f, h)
    return h.hexdigest()[:20]


# --------------------------------------------------------------------------- the mirror pass

def _pack(t):
    """`base`'s tables in a form `pickle` takes: the two shard maps' factories are lambdas."""
    out = dict(t)
    for k in ("heads", "forms"):
        out[k] = {key: dict(m) for key, m in t[k].items()}
    return out


def _unpack(t):
    for k in ("heads", "forms"):
        m = defaultdict(lambda: defaultdict(list))
        for key, inner in t[k].items():
            m[key] = defaultdict(list, inner)
        t[k] = m
    return t


def base():
    """The index build's tables, as `build_index.main` makes them before `write_index`: read once
    per process, from the cache (`base-<key>.pickle`, a few seconds) where an earlier process made
    them from the same inputs, else made (about a minute) and kept there for the next."""
    if "tables" in _BASE:
        return _BASE["tables"]
    reason = available()
    if reason:
        raise unittest.SkipTest(reason)
    path = os.path.join(CACHE, "base-%s.pickle" % base_key())
    if os.path.exists(path):
        t0 = time.time()
        try:
            with open(path, "rb") as fh:
                _BASE["tables"] = _unpack(pickle.load(fh))
            _BASE["tables"]["seconds"] = round(time.time() - t0, 1)
            _BASE["tables"]["from_cache"] = True
            return _BASE["tables"]
        except Exception:                  # a torn or unreadable file: made again below
            _BASE.pop("tables", None)
    tables = _make_base()
    os.makedirs(CACHE, exist_ok=True)
    tmp = "%s.tmp-%d" % (path, os.getpid())
    try:
        with open(tmp, "wb") as fh:
            pickle.dump(_pack(tables), fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, path)
        for e in os.scandir(CACHE):        # the mirror passes of other inputs
            if e.name.startswith("base-") and e.path != path and e.name.endswith(".pickle"):
                try:
                    os.remove(e.path)
                except OSError:
                    pass
    except OSError:
        pass
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return tables


def _make_base():
    """`base`, made from the inputs (the build's `main` up to its tables)."""
    from ordpar import build_index as BI
    from ordpar.sitegen import levels as levels_mod
    p = _paths()
    t0 = time.time()
    stats = {}
    translated, library = BI.library_pass(LIBRARY)
    raw = list(BI.read_mirror(p["mirror"], None))
    entries, tr, listing = BI.search_scope(p["mirror"], raw, library, translated, stats)
    form_tags = {}
    heads, forms, words = BI.build_tables(entries, None, stats, form_tags)
    form_overrides = BI.read_form_overrides(p["form_overrides"])
    overrides = BI.read_overrides(p["freq_overrides"])
    facts = BI.read_facts(p["mirror"])
    wanted = set().union(*({BI.fold(f) for f in list(e[1]) + list(e[4])} for e in entries))
    counts = BI.read_freq(p["freq"], wanted)
    freq = BI.article_freq(entries, p["freq"], stats, "own", counts=counts, facts=facts)
    examples = BI.read_examples(p["mirror"], listing, [e[0] for e in entries])
    order_freq = BI.form_share(entries, counts, examples)
    rules = BI.freq_rules(overrides, BI.symbol_shared(entries, facts))
    note = BI.freq_note(p["freq"], "own", p["freq_overrides"], overrides, rules)
    early = BI.site_stats(out_dir())
    _BASE["tables"] = {
        "translated_raw": translated, "library": library, "raw": raw,
        "scope": [e[0] for e in entries], "translated": tr, "stats": stats,
        "heads": heads, "forms": forms, "words": words, "form_tags": form_tags,
        "form_overrides": form_overrides, "freq": freq, "order_freq": order_freq, "rules": rules,
        "note": note, "counts": counts, "wanted": wanted,
        "snippets": BI.read_snippets(p["snippets"]),
        "dict_all": ((early or {}).get("articles") or {}).get("all"),
        "levels": levels_mod.read(p["levels"]) if p.get("levels") else None,
        "seconds": round(time.time() - t0, 1), "from_cache": False}
    return _BASE["tables"]


class _freq_from(object):
    """While `write_index` runs, `build_index.read_freq` answered from the counts of the mirror
    pass for any set of forms within the ones it read (`page_plan`'s form-page candidates, every
    one an inflected form's fold): the same figures, without reading the list again."""

    def __init__(self, counts, wanted):
        self.counts, self.wanted = counts, wanted

    def __enter__(self):
        from ordpar import build_index as BI
        self.real = BI.read_freq
        counts, wanted, real = self.counts, self.wanted, self.real

        def read_freq(path, want):
            if not set(want) <= wanted:
                return real(path, want)
            out = defaultdict(int)
            for w in want:
                if w in counts:
                    out[w] = counts[w]
            return out
        BI.read_freq = read_freq
        return self

    def __exit__(self, *exc):
        from ordpar import build_index as BI
        BI.read_freq = self.real


# --------------------------------------------------------------------------- one build

def _snippets_of(gots):
    """The snippets file's entries for rendered pages (`build_site.write_snippets`, read back as
    `build_index.read_snippets` reads the file): `{id: tuple}`."""
    from ordpar import build_site
    from ordpar import build_index as BI
    d = tempfile.mkdtemp(prefix="ordpar-fixsnip-")
    try:
        path = os.path.join(d, "s.json")
        build_site.write_snippets(path, [(aid, got, 0) for aid, got in gots.items()], True)
        return BI.read_snippets(path)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def affected(heads, forms, eff):
    """The searches whose answer holds a withheld article: every folded form of a shard, headword
    or inflected, whose bare form is that of a form of a withheld article (`Index.lookup` reads
    one shard and groups its forms by their bare form)."""
    from ordpar import build_index as BI
    marked = set()
    for table in (heads, forms):
        for key, m in table.items():
            for f, ids in m.items():
                if eff.intersection(ids):
                    marked.add((key, BI.bare(f)))
    out = set()
    for table in (heads, forms):
        for key, m in table.items():
            for f in m:
                if (key, BI.bare(f)) in marked:
                    out.add(BI.fold(f))
    return out


def _word_page(path):
    if not os.path.isfile(path):
        return False
    with open(path, encoding="utf-8") as fh:
        return "data-ordpar-word=" in fh.read()


def build(eff, untr, gots, dest, opts=None, searches=()):
    """Build the index side with the rows `eff` withheld into `dest` (a new folder): `index/`
    (the files that differ from the build's), `bm-en/<search>/index.html` (the word and form pages
    of the searches `affected` names), `plan-words.json` and `meta.json`. `untr` is every id
    withheld (with those that have no row); `gots` the withheld articles' rendered pages
    (`Builder.page`), for their snippets and their article pages; `searches` more searches whose
    pages are written too (the module's own check against the build)."""
    from ordpar import build_index as BI
    from ordpar import build_site
    t0 = time.time()
    b = base()
    t_base = time.time() - t0
    eff = frozenset(eff)
    library = {k: v for k, v in b["library"].items() if k not in eff}
    translated_raw = [i for i in b["translated_raw"] if i not in eff]
    stats = dict(b["stats"])
    p = _paths()
    entries, translated, _listing = BI.search_scope(p["mirror"], b["raw"], library, translated_raw, stats)
    if [e[0] for e in entries] != b["scope"]:
        moved = sorted(set(b["scope"]) ^ {e[0] for e in entries})
        raise FixtureError("withholding %s changes what search covers (site decisions 46: %s); "
                           "a fixture does not rebuild the mirror pass for that" % (sorted(eff), moved[:10]))
    snippets = dict(b["snippets"])
    snippets.update(_snippets_of({i: g for i, g in gots.items() if i in eff}))
    stage = tempfile.mkdtemp(prefix="ordpar-fixindex-")
    try:
        with _freq_from(b["counts"], b["wanted"]):
            man = BI.write_index(stage, b["heads"], b["forms"], b["words"], translated, stats,
                                 b["freq"], b["note"], snippets, BI.SNIPPET_MAX, b["rules"], library,
                                 form_tags=b["form_tags"], freq_path=p["freq"],
                                 order_freq=b["order_freq"], order_overrides=b["form_overrides"],
                                 order_overrides_path=p["form_overrides"],
                                 dict_articles=b["dict_all"], levels=b["levels"])
        plan = man["_plan"]
        t_index = time.time() - t0 - t_base
        built_index = os.path.join(out_dir(), "index")
        staged_index = os.path.join(stage, "index")
        differ, staged = [], set()
        for root, _dirs, files in os.walk(staged_index):
            for n in files:
                rel = os.path.relpath(os.path.join(root, n), staged_index).replace(os.sep, "/")
                staged.add(rel)
                if rel in SKIP_FILES:
                    continue
                mine, theirs = os.path.join(staged_index, rel), os.path.join(built_index, rel)
                if not os.path.exists(theirs) or os.path.getsize(mine) != os.path.getsize(theirs):
                    differ.append(rel)
                    continue
                with open(mine, "rb") as f1, open(theirs, "rb") as f2:
                    if f1.read() != f2.read():
                        differ.append(rel)
        gone = []
        for root, _dirs, files in os.walk(built_index):
            for n in files:
                rel = os.path.relpath(os.path.join(root, n), built_index).replace(os.sep, "/")
                if rel not in staged and rel not in SKIP_FILES:
                    gone.append(rel)
        # the word and form pages of the searches that hold a withheld article
        aff = affected(b["heads"], b["forms"], eff) | set(searches)
        sub = {"words": {q: v for q, v in plan["words"].items() if q in aff},
               "forms": {q: v for q, v in plan["forms"].items() if q in aff}}
        bm_built = os.path.join(out_dir(), "bm-en")
        removed = sorted(q for q in aff if q not in sub["words"] and q not in sub["forms"]
                         and _word_page(os.path.join(bm_built, q, "index.html")))
        pages = os.path.join(stage, "pages")
        shutil.copytree(os.path.join(out_dir(), "site"), os.path.join(pages, "site"))
        os.makedirs(os.path.join(pages, "bm-en"), exist_ok=True)
        for pg in sub["words"].values():
            for a in pg["arts"]:
                target = os.path.join(pages, "bm-en", str(a["id"]), "index.html")
                if a["id"] in gots:
                    build_site.write_page(target, gots[a["id"]]["html"])
                elif os.path.exists(os.path.join(bm_built, str(a["id"]), "index.html")):
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    shutil.copyfile(os.path.join(bm_built, str(a["id"]), "index.html"), target)
        # the sitemap's article list read as empty for the call: the build's sitemap and its own
        # article pages are not this fixture's, and the stage holds only the pages seeded above
        from ordpar.sitegen import wordpages as W
        real_sitemap, W.sitemap_articles = W.sitemap_articles, lambda _out, _path: []
        try:
            BI.write_word_pages(pages, dict(sub, counts={}, unrepresentable={}, variants=[]),
                                snippets, BI.SNIPPET_MAX)
        finally:
            W.sitemap_articles = real_sitemap
        t_pages = time.time() - t0 - t_base - t_index
        # the cache entry
        os.makedirs(dest)
        for rel in differ:
            target = os.path.join(dest, "index", rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(os.path.join(staged_index, rel), target)
        written = sorted(set(sub["words"]) | set(sub["forms"]))
        for q in written:
            target = os.path.join(dest, "bm-en", q, "index.html")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(os.path.join(pages, "bm-en", q, "index.html"), target)
        for i, got in gots.items():         # the withheld articles' own pages, as rendered
            if i in eff:
                build_site.write_page(os.path.join(dest, "articles", str(i), "index.html"), got["html"])
        with open(os.path.join(dest, "plan-words.json"), "w", encoding="utf-8") as fh:
            json.dump(sorted(plan["words"]), fh, ensure_ascii=False)
        meta = {"withheld_rows": sorted(eff), "withheld": sorted(untr), "files": sorted(differ),
                "gone": sorted(gone), "searches": sorted(aff), "pages": written,
                "removed": removed, "articles_opts": opts,
                "seconds": {"mirror_pass": round(t_base, 1), "index": round(t_index, 1),
                            "pages": round(t_pages, 1), "total": round(time.time() - t0, 1)},
                "made": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with open(os.path.join(dest, "meta.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
        return meta
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _prune():
    """Remove the cache entries not used for `CACHE_DAYS` days."""
    if not os.path.isdir(CACHE):
        return
    cut = time.time() - CACHE_DAYS * 86400
    for e in os.scandir(CACHE):
        try:
            if e.is_dir() and os.path.getmtime(os.path.join(e.path, "meta.json")) < cut:
                shutil.rmtree(e.path, ignore_errors=True)
        except OSError:
            pass


def cached(eff, untr, gots_for, opts=None, searches=()):
    """`(folder, meta, was_cached)`: the cache entry for the rows `eff` withheld (and the pages of
    `searches`), built first if it is not there (`gots_for()` renders the withheld pages only
    then)."""
    k = key(eff, searches)
    final = os.path.join(CACHE, k)
    meta_path = os.path.join(final, "meta.json")
    if os.path.exists(meta_path):
        os.utime(meta_path)
        with open(meta_path, encoding="utf-8") as fh:
            return final, json.load(fh), True
    os.makedirs(CACHE, exist_ok=True)
    tmp = os.path.join(CACHE, "%s.tmp-%d" % (k, os.getpid()))
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        meta = build(eff, untr, gots_for(), tmp, opts, searches)
        try:
            os.rename(tmp, final)
        except OSError:                    # another process wrote the same entry meanwhile
            if not os.path.exists(meta_path):
                raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _prune()
    with open(meta_path, encoding="utf-8") as fh:
        return final, json.load(fh), False


def lay(fx, untr, page_of, opts=None):
    """Lay the index side of the rows `untr` withheld over the fixture folder `fx.path`: the
    cached index files and word and form pages, each withheld article's page (rendered through
    `page_of(id)` where the fixture has none), and every article page in the folder patched as the
    index build patches the build's (`wordpages.patch_article`). Sets and returns `fx.index`."""
    from ordpar import build_site
    from ordpar.sitegen import wordpages as W
    t0 = time.time()
    eff = frozenset(untr) & row_ids()
    if not eff:
        fx.index = {"withheld_rows": [], "files": [], "pages": [], "removed": [], "cached": None,
                    "seconds": round(time.time() - t0, 2)}
        return fx.index
    reason = available()
    if reason:
        raise unittest.SkipTest(reason)
    gots = {}

    def gots_for():
        for i in sorted(eff):
            if i not in gots:
                got = page_of(i)
                if got is not None:
                    gots[i] = got
        return gots
    folder, meta, was = cached(eff, untr, gots_for, opts)
    for sub in ("index", "bm-en"):
        src = os.path.join(folder, sub)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(fx.path, sub), dirs_exist_ok=True)
    for i in sorted(eff):                  # each withheld article's own page, untranslated
        kept = os.path.join(folder, "articles", str(i), "index.html")
        if not os.path.exists(fx.file(i)) and i not in gots and meta.get("articles_opts") == opts \
                and os.path.exists(kept):
            os.makedirs(os.path.dirname(fx.file(i)), exist_ok=True)
            shutil.copyfile(kept, fx.file(i))       # rendered with the same options when cached
        elif not os.path.exists(fx.file(i)):
            got = gots.get(i) or page_of(i)
            if got is not None:
                fx.rendered[i] = got
                build_site.write_page(fx.file(i), got["html"])
    with open(os.path.join(folder, "plan-words.json"), encoding="utf-8") as fh:
        has_page = set(json.load(fh)).__contains__
    bm = os.path.join(fx.path, "bm-en")
    patched = 0
    for e in os.scandir(bm) if os.path.isdir(bm) else ():
        if e.name.isdigit() and os.path.isfile(os.path.join(e.path, "index.html")):
            p = os.path.join(e.path, "index.html")
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            new = W.patch_article(text, int(e.name), "/%s/%s/" % (W.PAIR, e.name), has_page)
            if new is not None:
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new)
                patched += 1
    fx.index = dict(meta, cached=was, patched=patched, seconds_lay=round(time.time() - t0, 2))
    # the withheld articles are untranslated in the index the fixture serves
    tr = set(json.loads(fx.read("index/translated.json")))
    still = sorted(eff & tr)
    if still:
        raise FixtureError("the fixture's index still counts %s as translated" % still)
    return fx.index
