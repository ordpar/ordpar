# -*- coding: utf-8 -*-
"""Fixture pages for the site's tests: chosen articles rendered UNTRANSLATED, whatever the library
says, into a scratch folder a browser test serves over the build (`ORDPAR_TEST_OVERLAY`).

Many tests need an untranslated or Norwegian-only article of a particular shape: a compound list on
a Norwegian-only page, a translated page with an untranslated set phrase, a three-sense article with
examples and an etymology. A real example in the build lasts only until a batch reaches it, and as
the library nears the whole dictionary some shapes have no real example left. A test that cannot
rely on the build renders its own pages here:

    import fixturepages
    fx = fixturepages.render(__file__, pages=[31180, 18958], untranslated=[18958, 10962, 31180])
    harness.OVERLAY = fx.path        # a browser test: these pages served over the build
    html = fx.html(18958)            # a page test: the page as the build would write it, in full
    fx.close()                       # the folder removed (also at exit)

**How an article is made untranslated.** An untranslated article is one with no library row (the
library's core ideas: the English is authored only once a batch reaches the article). So the
articles named in `untranslated` are WITHHELD: the render's store (`sitegen/library.py` `Store`) is
made from the library without their rows, and everything the build reads about them takes the path
it takes for an article no batch has reached: the page drawn from the mirror's Norwegian, a link to
it on another page drawn bare with no English peek, a set phrase of it shown in the untranslated
group of a translated parent (`build_site.Builder.page`), its definition tree read from the mirror
rather than from its capture. A withheld article's own set phrases are withheld with it
(`withheld`), as a batch authors an article and its set phrases together (`exprs=False` withholds
only the articles named, for a state in which some of them were authored first, through another
article that cites them); a set phrase named alone is withheld alone, which gives a translated page
with an untranslated set phrase. Every other row
is the library's, so a page that links a withheld article and is not withheld itself stays
translated. Nothing on disk is changed: `articles.jsonl` is read, never written.

**The same as the build.** The render is the build's own (`build_site.Builder`, the example gate
applied as `main` applies it, the CEFR levels of `ordpar/levels.tsv`, the clip names of
`.cache/ordpar-audio-names.tsv` where that file is here, the names files' map of the build served),
and each page is written as the build writes it (`build_site.write_page`). With nothing withheld a
page comes out byte for byte as the build of the same library and code wrote it. What the build
adds that a fixture does not: the mirror corrections (site decisions 182), applied only to articles
with no library row; `render` refuses to withhold an article that has one, since its page would
then differ from a real untranslated page.

**After rendering**, `render` checks that each withheld article it rendered is untranslated on its
page (`examplepins.page_state`), and fails plainly if not.

**Cost.** The first call in a process reads the library and indexes the mirror (about 12 s);
each further store, one per set of withheld articles, takes a fraction of a second, and a page
about 0.2 s. A test renders only the pages it opens. `site=True` adds the working tree's `/site/`
files and the shell pages, as `test_ordpar_browser_levels187` lays them, for a test of code not yet
built.

Without the mirror (`ordpar/local-paths.json` `mirror`), `available()` gives the reason and
`render` raises `unittest.SkipTest` with it, as the tests that render through `Builder` skip.

**The index side** (`render(..., index=True, words=[...])`, the module `fixtureindex`): word pages,
form pages, the list view's rows, the suggestions and the similar-word rows come from the index
build, which a page render does not reach. With `index=True` the index build's own code is run with
the withheld rows left out, and the index files that differ from the build's, the word and form
pages of the searches that hold a withheld article, and each withheld article's page are laid in
the folder too; `Fixture.site_path` and `Fixture.read` give a site path's file with the folder laid
over the build, for the tests that read files rather than serve them. A withheld article with no
library row changes nothing there, so while a test's examples are still untranslated the index side
is the build's own and costs nothing; `fixtureindex` says what it costs once one has a row.
"""
import atexit
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ORDPAR = os.path.dirname(HERE)
REPO = os.path.dirname(ORDPAR)
if REPO not in sys.path:
    sys.path.insert(0, REPO)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import builtpage  # noqa: E402
import examplepins  # noqa: E402

NAMES = os.path.join(REPO, ".cache", "ordpar-audio-names.tsv")

_BASE = {}
_STORES = {}
_BUILDERS = {}
_OPEN = []


def mirror_path():
    """The mirror's `bm-articles.jsonl` as `ordpar/local-paths.json` names it, or None."""
    try:
        from ordpar import local_paths
        p = local_paths.get("mirror")
    except Exception:
        p = None
    return p if p and os.path.exists(p) else None


def available():
    """None when fixtures can be rendered here, else the reason they cannot."""
    return None if mirror_path() else "no mirror (ordpar/local-paths.json `mirror`)"


#: A fixture is laid over the local build. Against another copy (`ORDPAR_TEST_BASE`, as the push's
#: live check runs the browser tests against ordpar.no) it cannot be served, and the real pages there
#: show the articles as they are; a case that rests on a fixture is skipped there (`needs_fixture`),
#: and checked on every local build by the gate.
ANOTHER_COPY = "a fixture cannot be laid over another copy (ORDPAR_TEST_BASE); checked on the local build"


def on_another_copy():
    """Whether the tests read another copy than the local build (`ORDPAR_TEST_BASE`)."""
    return bool(os.environ.get("ORDPAR_TEST_BASE"))


#: A decorator for a test case that rests on a fixture's withheld rows.
needs_fixture = unittest.skipIf(on_another_copy(), ANOTHER_COPY)


def out_dir():
    """The build the tests read (`ORDPAR_TEST_OUT`, else `ordpar/out/`)."""
    return os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")


def base():
    """`(rows, mirror)`: the library's rows with the example gate applied, as `build_site.main`
    reads them, and the indexed mirror; read once per process. Sets the page-wide tables the build
    sets before its first page (the paradigm shapes, the names files' map of the build served)."""
    if "rows" not in _BASE:
        reason = available()
        if reason:
            raise unittest.SkipTest(reason)
        from ordpar.sitegen import mirror as mirror_mod, gate, deck, page, audio
        rows = deck.store.read_jsonl(deck.fetch.LIBRARY_PATH)
        rows, _held, _by = gate.apply(rows, deck.fetch.LIBRARY_PATH)
        m = mirror_mod.Mirror(mirror_path())
        m.index()
        page.set_shapes(dict(m.shapes))
        if os.path.isdir(out_dir()):
            page.set_names_hash(audio.names_map(out_dir()))
        _BASE["rows"], _BASE["mirror"] = rows, m
    return _BASE["rows"], _BASE["mirror"]


def withheld(untranslated, exprs=True):
    """The rows withheld for `untranslated`: each article and, with `exprs`, the set phrases its
    library row embeds."""
    import fixtureindex
    rows = fixtureindex.rows_of(untranslated) if exprs else {}
    out = set()
    for aid in untranslated:
        out.add(int(aid))
        if exprs:
            out.update((rows.get(int(aid)) or {}).get("exprs") or ())
    return frozenset(out)


def store(untranslated=()):
    """A `library.Store` over the library without the rows of `untranslated` (as `withheld` gives
    them); cached per set."""
    key = frozenset(int(i) for i in untranslated)
    if key not in _STORES:
        from ordpar.sitegen import library
        rows, m = base()
        _STORES[key] = library.Store(m, [r for r in rows if r["id"] not in key])
    return _STORES[key]


def levels_table():
    """The committed CEFR levels (`ordpar/levels.tsv`), read once: id -> level."""
    if "levels" not in _BASE:
        from ordpar.sitegen import levels
        _BASE["levels"] = levels.read()
    return _BASE["levels"]


def _names():
    if "names" not in _BASE:
        from ordpar.sitegen import audio
        _BASE["names"] = audio.Names.read(NAMES) if os.path.exists(NAMES) else None
    return _BASE["names"]


def builder(untranslated=(), levels=True, audio=True, exprs=True):
    """A `build_site.Builder` over `store(withheld(untranslated, exprs))`, with the committed CEFR
    levels (or none) and the clip names where the file is here (or none); cached per kind. Render
    with `page`, which installs the builder's own face for the call: several builders may be alive
    at once."""
    key = (withheld(untranslated, exprs), bool(levels), bool(audio))
    if key not in _BUILDERS:
        from ordpar import build_site
        from ordpar.sitegen import face as face_mod
        st = store(key[0])
        saved = (face_mod.ordbok_gen.xref, face_mod.ordbok_gen.xref_hover,
                 face_mod.ordbok_gen.article_url, face_mod.markup.mini)
        b = build_site.Builder(st, base()[1], "fixture pages")
        face_mod.restore(saved)        # installed only while `page` renders
        if levels:
            b.levels = levels_table()
        if audio:
            b.audio = _names()
        _BUILDERS[key] = b
    return _BUILDERS[key]


def page(b, aid):
    """`b.page(aid)` with `b`'s face installed for the call: the hooks and the face the peeks'
    markup is read from (`face._FACE`) are module-wide, and another builder's would draw this
    store's links from its own library."""
    from ordpar.sitegen import face as face_mod
    saved, last = face_mod.install(b.face), face_mod._FACE[0]
    face_mod._FACE[0] = b.face
    try:
        return b.page(aid)
    finally:
        face_mod.restore(saved)
        face_mod._FACE[0] = last


def corrected_ids():
    """The articles the mirror corrections name (site decisions 182), or an empty set."""
    if "corrected" not in _BASE:
        try:
            from ordpar.sitegen import overlay
            _BASE["corrected"] = {r.get("article") for r in overlay.read(overlay.PATH)}
        except Exception:
            _BASE["corrected"] = set()
    return _BASE["corrected"]


class FixtureError(AssertionError):
    """A fixture that would not show what it is for."""


class Fixture(object):
    """A folder of rendered pages: `path` (lay it over the build), `ids`, `untranslated`."""

    def __init__(self, path, ids, untranslated, rendered):
        self.path, self.ids, self.untranslated = path, list(ids), frozenset(untranslated)
        self.rendered = rendered          # id -> what `Builder.page` returned
        self.index = None                 # with `index=True`: what `fixtureindex.lay` laid

    def site_path(self, path):
        """The file a site path is served from with this folder laid over the build, as the
        browser harness's `OVERLAY` serves it: this folder's where it has the path, else the
        build's. `path` as a site address (`/bm-en/reile/`, percent-encoded or not; a folder
        means its `index.html`) or a path relative to the site root (`index/translated.json`)."""
        from urllib.parse import unquote
        rel = unquote(path).lstrip("/")
        if not rel or path.endswith("/"):
            rel = os.path.join(rel, "index.html")
        mine = os.path.join(self.path, rel)
        return mine if os.path.isfile(mine) else os.path.join(out_dir(), rel)

    def read(self, path):
        """The text of `site_path(path)`."""
        with open(self.site_path(path), encoding="utf-8") as fh:
            return fh.read()

    def file(self, aid):
        return os.path.join(self.path, "bm-en", str(int(aid)), "index.html")

    def raw(self, aid):
        """The page as written (packed, the classes short), as a built page is on disk."""
        with open(self.file(aid), encoding="utf-8") as fh:
            return fh.read()

    def html(self, aid):
        """The page written out in full (`builtpage.full`), as the page tests read a built page."""
        return builtpage.full(self.raw(aid))

    def close(self):
        if self.path and os.path.isdir(self.path):
            shutil.rmtree(self.path, ignore_errors=True)
        if self in _OPEN:
            _OPEN.remove(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def render(owner, pages=(), untranslated=(), site=False, levels=True, audio=True, exprs=True,
           index=False, words=()):
    """Render the articles `pages` into a new scratch folder, the articles `untranslated` withheld
    from the library (module doc), and return the `Fixture`. `owner` names the test (its
    `__file__`). `site=True` also writes the working tree's `/site/` files and the shell pages
    there (the build's front page left out, so the build's own is served). `index=True` lays the
    index side over too (`fixtureindex`): the index files, word pages and form pages in which the
    withheld articles are untranslated, each withheld article's page, and the article pages'
    "N more entries" link as the index build sets it; nothing when no withheld article has a row.
    `words`: the word and form pages (their searches, folded) the test reads; a fixture in which
    one of them would have no page fails plainly, since the build's page would be served."""
    from ordpar import build_site
    name = os.path.splitext(os.path.basename(str(owner)))[0]
    untr = withheld(untranslated, exprs)
    bad = sorted(untr & corrected_ids())
    if bad:
        raise FixtureError("%s: cannot withhold %s: the mirror corrections name them, and the build "
                           "applies those to an untranslated article, which a fixture does not"
                           % (name, bad))
    d = tempfile.mkdtemp(prefix="ordpar-fixture-%s-" % name.replace("test_ordpar_", ""))
    fx = Fixture(d, pages, untr, {})
    _OPEN.append(fx)
    made = []

    def page_of(aid):
        if not made:
            made.append(builder(untr, levels=levels, audio=audio, exprs=False))
        return page(made[0], int(aid))
    try:
        for aid in pages:
            got = page_of(aid)
            if got is None:
                raise FixtureError("%s: no page for %s (no row in the mirror or the library)" % (name, aid))
            fx.rendered[int(aid)] = got
            build_site.write_page(fx.file(aid), got["html"])
        if index:
            import fixtureindex
            try:
                fixtureindex.lay(fx, untr, page_of, opts={"levels": bool(levels), "audio": bool(audio)})
            except fixtureindex.FixtureError as e:
                raise FixtureError("%s: %s" % (name, e))
            gone = sorted(set(words) & set(fx.index.get("removed") or ()))
            if gone:
                raise FixtureError("%s: with %s withheld, %s would have no word page, and the "
                                   "build's would be served" % (name, sorted(untr), gone))
        for aid in sorted(untr):
            if os.path.exists(fx.file(aid)):
                state = examplepins.page_state(aid, out=d)
                if not state or state["translated"] != "0":
                    raise FixtureError("%s: the fixture page of %s is not untranslated: %s" % (name, aid, state))
        if site:
            _site(d)
    except BaseException:
        fx.close()
        raise
    return fx


def _site(d):
    """The working tree's `/site/` files written as the build writes them, and the shell pages."""
    from ordpar import build_site, build_index
    shutil.copytree(os.path.join(ORDPAR, "site"), os.path.join(d, "site"))
    build_site.write_assets(d)
    build_site.write_strings(os.path.join(d, "site", "strings", "en.json"))
    build_index.copy_shell(d, stats=build_index.site_stats(out_dir()))
    front = os.path.join(d, "index.html")      # the build's own front page stays
    if os.path.exists(front):
        os.remove(front)


@atexit.register
def _close_all():
    for fx in list(_OPEN):
        fx.close()
