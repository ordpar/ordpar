"""Site decisions 156 (P6, P7), in the browser (headless Edge, `browser/ordered156.js`): the sound
icons of pages marked by structure and named in order, and the changeover from the pages before.

On the built site (`ordpar/out/`, or `ORDPAR_TEST_OUT`):
* **the article pages** *A* (1), *abbed* (13), *abortus provocatus* (62), *bru, bro* (7663),
  *forutanelse* (17213), *ferdselsvei* (14383), *gå* (21740), *hus* (24627): every icon of the
  article numbered (`#<n>`), the article's count of values equal to the names in order's
  (`out/audio/o/<k>.json`), and each icon's value the clip the text-keyed names give the text it
  voices (read from the page as the build reads it) — so the script's structure and the build's
  agree on every element, a definition line's segments included; `which` names a clip;
* **a small article** opened on *hus* for *hjem* (23742): its icons numbered in *hjem*'s own
  order, each value its text's clip;
* **looked-up articles**: the search answering *hus*, its list's row opened, and the word page
  *bru*: each article's icons as on its own page;
* **the guard**: with *hus*'s names in order one value short (an overlay), a press on its headword
  asks for no clip and the icon shows it failed — a page and a names file that disagree never
  play the wrong word.

**The changeover** (a page built before, served beside the new scripts and names): *hus* and
*gå* marked as before (`audio.mark`, a bare `data-a` on each voiced text, the quotes and end tags
back), in an overlay: their icons keyed by text, as many as the new pages', each its text's clip
from the text-keyed files the build still writes (`audio.TEXT_KEYED`).

Fails on the build deployed before part A (its icons keyed by text, no names in order). Skipped
without Edge, bun or a build; the changeover and the guard without the names file.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import harness  # noqa: E402
import builtpage  # noqa: E402
from ordpar.sitegen import audio  # noqa: E402

IDS = [1, 13, 62, 7663, 17213, 14383, 21740, 24627]
SKIP = harness.skip_reason()
R = {}


def load(sub, aid, base=None):
    if sub == audio.ORDERED:             # named by its content, `<k>.<hash>.json` (the files Worker, 156)
        p = audio.ordered_path(base or harness.OUT, audio.file_of(aid))
    else:
        p = os.path.join(base or harness.OUT, "audio", *([sub] if sub else []), "%d.json" % audio.file_of(aid))
    if not p or not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f).get(str(aid))


def old_page(aid):
    """The built page as a build before part A wrote it: quotes put back, end tags back, the
    marks as `mark` writes them."""
    with open(os.path.join(harness.OUT, "bm-en", str(aid), "index.html"), encoding="utf-8") as f:
        t = f.read()
    t = re.sub(r'\sdata-(?:n|a="[01]+")(?=[\s>])|\sdata-a-cells=(?:"[^"]*"|[^\s>]+)', "", t)
    t = builtpage.full(t)
    names = audio.Names.read(NAMES)
    t, _e, _c = audio.mark(t, aid, names, both=True)
    return t


NAMES = os.environ.get("ORDPAR_TEST_AUDIO_NAMES") or os.path.join(
    os.path.dirname(os.path.dirname(HERE)), ".cache", "ordpar-audio-names.tsv")


def setUpModule():
    if SKIP:
        print("test_ordpar_browser_ordered156: skipped —", SKIP)
        return
    site = harness.Site()
    try:
        R["new"] = site.check("ordered156.js", {"ids": IDS, "which": True,
                                                "mini": {"page": 24627, "target": 23742},
                                                "search": {"path": "/bm-en/#q=hus", "row": 24627}},
                            timeout=300)
        R["word"] = site.check("ordered156.js", {"ids": [], "search": {"path": "/bm-en/bru/"}}, timeout=300)
    finally:
        site.close()
    if not os.path.exists(NAMES):
        return
    if harness.base_override():
        # the old pages and the short names file are laid over the build this harness serves
        # (`harness.OVERLAY`); a remote site (`ORDPAR_TEST_BASE`, the check after a push) is not
        # served by it, so those two runs would read today's pages: local builds only (2026-12-06)
        return
    tmp = tempfile.mkdtemp()
    try:
        for aid in (24627, 21740):
            d = os.path.join(tmp, "bm-en", str(aid))
            os.makedirs(d)
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n") as f:
                f.write(old_page(aid))
        # the guard: hus's names in order one value short
        # (under the name the build's script names: `<k>.<hash>.json`, the files Worker, 156)
        k = audio.file_of(24627)
        built = audio.ordered_path(harness.OUT, k)
        with open(built, encoding="utf-8") as f:
            o = json.load(f)
        o["24627"] = o["24627"][1:]
        os.makedirs(os.path.join(tmp, "audio", audio.ORDERED))
        with open(os.path.join(tmp, "audio", audio.ORDERED, os.path.basename(built)), "w", encoding="utf-8") as f:
            json.dump(o, f)
        harness.OVERLAY = tmp
        site = harness.Site()
        try:
            # the old pages are in the long class names and link the long copies at `/site/` (part
            # B): the check as written, its names long
            R["old"] = site.check("ordered156.js", {"ids": [24627, 21740]}, timeout=300, mapped=False)
        finally:
            site.close()
        # the guard needs the new page under the short file: no old page in its way
        shutil.rmtree(os.path.join(tmp, "bm-en", "24627"))
        site = harness.Site()
        try:
            R["guard"] = site.check("ordered156.js", {"ids": [], "guard": 24627}, timeout=300)
        finally:
            site.close()
    finally:
        harness.OVERLAY = None
        shutil.rmtree(tmp, ignore_errors=True)


_LEGACY = {}


def legacy(aid):
    """The article's names by text, the reference every icon is checked against: the text-keyed
    file where the build still publishes one, else the copy a whole build keeps outside `out/`
    (`audio.TEXT_KEYED_KEPT`; `audio.TEXT_KEYED` is off since the push after the first with the
    names in order, site decisions 156)."""
    if aid not in _LEGACY:
        got = load(None, aid)
        if got is None:
            got = load(None, aid, base=audio.TEXT_KEYED_KEPT)
        _LEGACY[aid] = got or {}
    return _LEGACY[aid]


def check_icons(case, aid, got, ordered=True):
    leg = legacy(aid)
    od = load(audio.ORDERED, aid) or []
    slots = [v for v in od if not isinstance(v, dict)]
    case.assertTrue(got["icons"], aid)
    for ic in got["icons"]:
        if ic["kind"] == "minihead":
            continue
        want = leg.get(("\t" if ic["kind"] == "def" else "") + (ic["t"] or ""))
        case.assertIsNotNone(want, (aid, ic))
        if ordered:
            case.assertTrue(ic["pos"] and ic["k"].startswith("#"), (aid, ic))
            case.assertEqual(slots[int(ic["k"][1:])], want, (aid, ic))
        else:
            case.assertFalse(ic["pos"], (aid, ic))
            case.assertEqual(ic["k"], ("\t" if ic["kind"] == "def" else "") + ic["t"], (aid, ic))
    return len(slots)


@unittest.skipIf(SKIP, SKIP)
class Ordered(unittest.TestCase):
    def test_pages(self):
        pages = R["new"]["pages"]
        for aid in IDS:
            got = pages[str(aid)]
            n = check_icons(self, aid, got)
            self.assertEqual(got["count"], n, aid)
            self.assertEqual(len(got["icons"]), n, aid)       # every value a button
            self.assertRegex((got.get("which") or {}).get("src", ""), r"/ordpar-[0-9a-f]{16}\.mp3$", aid)

    def test_small_article(self):
        m = R["new"]["mini"]
        self.assertTrue(m["clicked"])
        self.assertTrue(m["icons"])
        check_icons(self, 23742, {"icons": m["icons"]})

    def test_search_page(self):
        for case, aid in (("new", "24627"), ("word", "7663")):
            s = R[case]["search"]
            self.assertIn(aid, s, case)
            for a, got in s.items():
                n = check_icons(self, int(a), got)
                self.assertEqual(got["count"], n, a)

    def test_guard(self):
        if "guard" not in R:
            self.skipTest("no names file, or a remote site (the overlay serves a local build only)")
        g = R["guard"]["guard"]
        self.assertTrue(g["pressed"])
        self.assertIsNone(g["last"])
        self.assertTrue(g["failed"])


@unittest.skipIf(SKIP, SKIP)
class Changeover(unittest.TestCase):
    def test_old_pages_with_new_scripts(self):
        if "old" not in R:
            self.skipTest("no names file, or a remote site (the overlay serves a local build only)")
        for aid in (24627, 21740):
            old, new = R["old"]["pages"][str(aid)], R["new"]["pages"][str(aid)]
            self.assertIsNone(old["count"], aid)            # read as before: not numbered
            check_icons(self, aid, old, ordered=False)
            self.assertEqual(len(old["icons"]), len(new["icons"]), aid)


if __name__ == "__main__":
    unittest.main()
