# -*- coding: utf-8 -*-
"""Site decisions 220: a single sense's subsenses are numbered where ordbokene.no numbers them,
and nowhere else.

The rule, read from the tree the page's Norwegian was derived from (`body.definitions`):

1. only the direct children of the article's root definition can carry a number: one marked
   `sub_definition: true` is a bullet, one marked false or not marked is numbered;
2. anything nested deeper is a bullet, whatever its mark; a subsense the deriver flattened up
   from deeper (*hva* 24759) is drawn as a bullet under the subsense it came from;
3. a level with a single item has no number.

A page with several senses numbers the senses and bullets every subsense, as before. Every
subsense keeps its `id="defN"` anchor, numbered or not.

Two parts:

* **Unit**, on small fixture trees: `subsenses.for_row` and the rendered fragment
  (`article.fragment(sub_marks=…)`). Always runs.
* **Built**, over `ordpar/out/` (or `ORDPAR_TEST_OUT`); skipped when `index.html` is absent.
  The pinned pages: *spotte* 56300 (bullets), *aksle seg* 100615 (1–3), *hva* 24759 (1–3, one
  bullet under 3), *berg-og-dal-bane* 5383 (senses 1 and 2, no bullet), *absolutt* 77 (as
  before) and the other eleven of the thirteen articles the rule changed. Then a full pass over
  every built article page (about 25 s): every item of a numbered subsense list must be a direct
  child of its tree's root definition, not marked `true`, and every such list must hold two or
  more items. The tree is the committed capture (`sources/articles/<id>.json`) for an article
  with a library row, else the mirror's row (`local_paths.py mirror`); the full pass skips
  without the mirror.
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from ordpar.sitegen import article, classes, face as face_mod, subsenses  # noqa: E402
from ordpar.sitegen import deck  # noqa: E402
from ordpar import local_paths  # noqa: E402
import builtpage  # noqa: E402

OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")
STRINGS = {"homograph": "homograph {n}", "inflection": "Inflection"}
NUM_OL = '<ol class="ordbok-senses ordbok-subsenses">'


# --- fixtures ------------------------------------------------------------------

def _expl(text):
    return {"type_": "explanation", "content": text, "items": []}


def _d(did, text=None, mark=None, kids=()):
    n = {"type_": "definition", "id": did, "elements": ([_expl(text)] if text else []) + list(kids)}
    if mark is not None:
        n["sub_definition"] = mark
    return n


def _tree(aid, roots):
    return {"article_id": aid, "body": {"definitions": roots}}


def _unit(defn, text, subs=None):
    u = {"defn": defn, "no": [text], "en": [text.upper()], "idiom": None, "ex": [], "comp": []}
    if subs is not None:
        u["subs"] = subs
        u["ordinal"] = 1
    return u


def _row(aid, senses):
    return {"id": aid, "lemmas": [{"form": "ord%d" % aid, "homograph": None}], "pos_en": "verb",
            "etymology": {"no": [], "en": None}, "senses": senses, "exprs": []}


# spotte's shape: the root has its own text and two children marked true
T_BULLETS = _tree(1, [_d(3, "rot", False, [_d(1, "adj", True), _d(5, "adv", True)])])
R_BULLETS = _row(1, [_unit(3, "rot", [_unit(1, "adj"), _unit(5, "adv")])])
# aksle seg's shape: the root "Se: …" and three unmarked children
T_SEE = _tree(2, [_d(2, "Se: $", None, [_d(3, "a"), _d(4, "b"), _d(5, "c")])])
R_SEE = _row(2, [_unit(2, "Se: x", [_unit(3, "a"), _unit(4, "b"), _unit(5, "c")])])
# a root with text and children marked false
T_FALSE = _tree(3, [_d(1, "rot", False, [_d(2, "a", False), _d(3, "b", False)])])
R_FALSE = _row(3, [_unit(1, "rot", [_unit(2, "a"), _unit(3, "b")])])
# hva's shape: three unmarked children, the third holding one marked true, flattened up
T_LIFTED = _tree(4, [_d(2, "rot", False, [_d(3, "a"), _d(6, "b"),
                                          _d(8, "c", None, [_d(4, "c1", True)])])])
R_LIFTED = _row(4, [_unit(2, "rot", [_unit(3, "a"), _unit(6, "b"), _unit(8, "c"),
                                     _unit(4, "c1")])])
# a single child
T_SINGLE = _tree(5, [_d(1, "rot", False, [_d(2, "a", False)])])
R_SINGLE = _row(5, [_unit(1, "rot", [_unit(2, "a")])])
# an empty wrapper, one sense under it with two children (depth 2: bullets)
T_DEEP = _tree(6, [_d(1, None, False, [_d(2, "s", False, [_d(3, "a", False), _d(4, "b", False)])])])
R_DEEP = _row(6, [_unit(2, "s", [_unit(3, "a"), _unit(4, "b")])])
# several top senses with subs
T_MULTI = _tree(7, [_d(1, None, False, [_d(2, "s1", False, [_d(3, "a", True), _d(4, "b", False)]),
                                        _d(5, "s2", False)])])
R_MULTI = _row(7, [_unit(2, "s1", [_unit(3, "a"), _unit(4, "b")]), _unit(5, "s2", [])])

ROWS = {r["id"]: r for r in (R_BULLETS, R_SEE, R_FALSE, R_LIFTED, R_SINGLE, R_DEEP, R_MULTI)}
TREES = {1: T_BULLETS, 2: T_SEE, 3: T_FALSE, 4: T_LIFTED, 5: T_SINGLE, 6: T_DEEP, 7: T_MULTI}


class StubStore:
    library = ROWS
    mirror = {}

    def is_embedded_only(self, aid):
        return False


class Marks(unittest.TestCase):
    """`subsenses.for_row`: one `(numbered, parent)` per subsense, per sense."""

    def test_true_children_are_bullets(self):
        self.assertEqual(subsenses.for_row(R_BULLETS, T_BULLETS), [[(False, None), (False, None)]])

    def test_unmarked_children_of_a_see_root_are_numbered(self):
        self.assertEqual(subsenses.for_row(R_SEE, T_SEE), [[(True, None)] * 3])

    def test_false_children_are_numbered(self):
        self.assertEqual(subsenses.for_row(R_FALSE, T_FALSE), [[(True, None)] * 2])

    def test_a_lifted_child_sits_under_its_parent(self):
        self.assertEqual(subsenses.for_row(R_LIFTED, T_LIFTED),
                         [[(True, None), (True, None), (True, None), (False, 2)]])

    def test_deeper_children_are_bullets_whatever_their_mark(self):
        self.assertEqual(subsenses.for_row(R_DEEP, T_DEEP), [[(False, None), (False, None)]])

    def test_a_row_that_does_not_match_its_tree_gets_no_marks(self):
        self.assertIsNone(subsenses.for_row(R_SEE, T_FALSE))
        self.assertIsNone(subsenses.for_row(R_SEE, None))

    def test_a_repeated_definition_id_is_matched_by_position(self):
        # 63992 in the mirror repeats definition id 4; identity, not the id, carries the parent
        t = _tree(8, [_d(1, "rot", False, [_d(4, "a"), _d(4, "b", True), _d(2, "c")])])
        r = _row(8, [_unit(1, "rot", [_unit(4, "a"), _unit(4, "b"), _unit(2, "c")])])
        self.assertEqual(subsenses.for_row(r, t), [[(True, None), (False, None), (True, None)]])

    def test_needs_marks(self):
        self.assertTrue(subsenses.needs_marks(R_SEE))
        self.assertFalse(subsenses.needs_marks(R_SINGLE))
        self.assertFalse(subsenses.needs_marks(R_MULTI))


class Rendered(unittest.TestCase):
    """The fragment drawn with the marks."""

    def setUp(self):
        self.face = face_mod.SiteFace(StubStore())
        self.mk = face_mod.MarkupShim(self.face)
        self.saved = face_mod.install(self.face)
        self.face.set_library(ROWS)
        self.face.set_page(99)

    def tearDown(self):
        face_mod.restore(self.saved)

    def frag(self, aid, marks=True):
        row = ROWS[aid]
        sub_marks = {aid: subsenses.for_row(row, TREES[aid])} if marks else None
        return article.fragment(self.mk.pair_view(row, "no"), deck.markup.pair_view(row, "en"),
                                ROWS, self.mk, STRINGS, paradigm=False, sub_marks=sub_marks)

    def ids(self, html, pattern):
        return re.findall(pattern, html)

    def test_true_children_bullets(self):
        h = self.frag(1)
        self.assertNotIn(NUM_OL, h)
        self.assertEqual(self.ids(h, r'<div class="ordbok-sub" id="def(\d+)">'), ["1", "5"])

    def test_see_root_numbered(self):
        h = self.frag(2)
        self.assertIn(NUM_OL, h)
        self.assertEqual(self.ids(h, r'<li id="def(\d+)">'), ["3", "4", "5"])
        self.assertNotIn('class="ordbok-sub"', h)

    def test_false_children_numbered(self):
        h = self.frag(3)
        self.assertIn(NUM_OL, h)
        self.assertEqual(self.ids(h, r'<li id="def(\d+)">'), ["2", "3"])

    def test_lifted_child_a_bullet_under_its_parent(self):
        h = self.frag(4)
        self.assertEqual(self.ids(h, r'<li id="def(\d+)">'), ["3", "6", "8"])
        li8 = h[h.index('<li id="def8">'):]
        li8 = li8[:li8.index('</li>')]
        self.assertIn('<div class="ordbok-sub" id="def4">', li8)
        self.assertEqual(h.count('id="def4"'), 1)

    def test_single_child_no_number(self):
        h = self.frag(5)
        self.assertNotIn(NUM_OL, h)
        self.assertIn('<div class="ordbok-sub" id="def2">', h)

    def test_deeper_children_bullets(self):
        h = self.frag(6)
        self.assertNotIn(NUM_OL, h)
        self.assertEqual(self.ids(h, r'<div class="ordbok-sub" id="def(\d+)">'), ["3", "4"])

    def test_several_senses_unchanged(self):
        with_marks, without = self.frag(7), self.frag(7, marks=False)
        self.assertEqual(with_marks, without)
        self.assertNotIn(NUM_OL, with_marks)
        self.assertEqual(self.ids(with_marks, r'<li id="def(\d+)">'), ["2", "5"])

    def test_anchors_kept(self):
        for aid, want in ((1, {"3", "1", "5"}), (2, {"2", "3", "4", "5"}),
                          (4, {"2", "3", "6", "8", "4"}), (6, {"2", "3", "4"})):
            self.assertEqual(set(self.ids(self.frag(aid), r'id="def(\d+)"')), want, aid)

    def test_no_marks_numbers_as_before(self):
        # the Anki deck renders without marks (`deck/render.py`): its numbering is its own
        self.assertIn(NUM_OL, self.frag(1, marks=False))

    def test_embedded_set_phrase_with_one_sense(self):
        parent = _row(50, [_unit(51, "x", [])])
        parent["exprs"] = [1]
        rows = dict(ROWS)
        rows[50] = parent
        self.face.set_library(rows)
        h = article.fragment(self.mk.pair_view(parent, "no"), deck.markup.pair_view(parent, "en"),
                             rows, self.mk, STRINGS, paradigm=False,
                             sub_marks={1: subsenses.for_row(R_BULLETS, T_BULLETS)})
        self.assertEqual(self.ids(h, r'<div class="ordbok-sub" id="x1-def(\d+)">'), ["1", "5"])
        h = article.fragment(self.mk.pair_view(parent, "no"), deck.markup.pair_view(parent, "en"),
                             rows, self.mk, STRINGS, paradigm=False)
        self.assertIn(NUM_OL, h)


# --- the built pages -------------------------------------------------------------

TOK = re.compile(r'<(ol|li|div)([^>]*)>|</(ol|li|div)>')

#: the thirteen articles the rule changes (the measurement of 2026-12-15), and what each shows now:
#: the solo sense, then its subsenses — `N[` a numbered list, `n.` a numbered item, `*n` a bullet
CHANGED = {
    14400: "solo:def2 *def4 *def3",
    24759: "solo:def2 N[ def3. def6. def8. *def4 ]",
    24781: "solo:def2 N[ def3. def5. def7. *def4 ]",
    26514: "solo:def1 *def2 *def3",
    27923: "solo:def3 *def4 *def6",
    36844: "solo:def2 *def3 *def6",
    38239: "solo:def3 *def1 *def4",
    51972: "solo:def2 *def1 *def3",
    56300: "solo:def3 *def1 *def5",
    62573: "solo:def2 *def1 *def3",
    64931: "solo:def3 *def1 *def2",
    68806: "solo:def2 *def1 *def3",
    114555: "solo:def2 *def3 *def4",
}
UNCHANGED = {
    100615: "solo:def2 N[ def3. def4. def5. ]",     # aksle seg
    5383: "S[ def5. def3. ]",                       # berg-og-dal-bane
    77: "S[ def2. def5. *def4 ]",                   # absolutt
}


def _page(aid):
    p = os.path.join(OUT, "bm-en", str(aid), "index.html")
    if not os.path.exists(p):
        return None
    return builtpage.read(p)


def outline(page):
    """The senses section's markers, in document order (the module's notation)."""
    i = page.find('<section class="ordbok-sec">', page.find('<div class="ordbok ordpar-article"'))
    seg = page[i:page.find('</section>', i)]
    out = []
    for m in TOK.finditer(seg):
        if m.group(3):
            if m.group(3) == "ol":
                out.append("]")
            continue
        tag, attrs = m.group(1), m.group(2)
        cls = re.search(r'class="([^"]*)"', attrs)
        idv = re.search(r'id="([^"]*)"', attrs)
        cls, idv = (cls.group(1) if cls else ""), (idv.group(1) if idv else "")
        if tag == "ol" and "ordbok-subsenses" in cls:
            out.append("N[")
        elif tag == "ol" and "ordbok-senses" in cls:
            out.append("S[")
        elif tag == "li" and idv:
            out.append(idv + ".")
        elif tag == "div" and "ordbok-sub" in cls and "ordpar-comp" not in cls:
            out.append("*" + idv)
        elif tag == "div" and re.match(r"def\d+$", idv):
            out.append("solo:" + idv)
    return " ".join(out)


@unittest.skipUnless(os.path.exists(os.path.join(OUT, "index.html")),
                     "no build in %s (python ordpar/build_site.py first)" % OUT)
class Built(unittest.TestCase):

    def check(self, table):
        for aid, want in table.items():
            with self.subTest(aid=aid):
                page = _page(aid)
                if page is None:
                    self.skipTest("no page %d in %s" % (aid, OUT))
                self.assertEqual(outline(page), want)

    def test_spotte_bullets(self):
        self.check({56300: CHANGED[56300]})

    def test_aksle_seg_numbered(self):
        self.check({100615: UNCHANGED[100615]})

    def test_hva_numbered_with_a_bullet_under_three(self):
        self.check({24759: CHANGED[24759]})

    def test_berg_og_dal_bane_and_absolutt_unchanged(self):
        self.check({5383: UNCHANGED[5383], 77: UNCHANGED[77]})

    def test_the_thirteen(self):
        self.check(CHANGED)


def _library_ids():
    ids = set()
    rx = re.compile(r'"id":\s*(\d+)')
    with open(os.path.join(ROOT, "articles.jsonl"), encoding="utf-8") as f:
        for line in f:
            m = rx.search(line[:40])
            if m:
                ids.add(int(m.group(1)))
    return ids


def _depths(tree):
    """`{definition id: [(depth, marked true), …]}` — read straight from the tree, apart from the
    module under test."""
    out = {}

    def walk(n, depth):
        out.setdefault(n.get("id"), []).append((depth, n.get("sub_definition") is True))
        for e in n.get("elements") or []:
            if e.get("type_") == "definition":
                walk(e, depth + 1)
    for r in ((tree or {}).get("body") or {}).get("definitions") or []:
        walk(r, 0)
    return out


@unittest.skipUnless(os.path.exists(os.path.join(OUT, "index.html")),
                     "no build in %s (python ordpar/build_site.py first)" % OUT)
class FullPass(unittest.TestCase):
    """Every built article page: no numbered subsense the rule makes a bullet."""

    def test_no_page_numbers_a_bullet(self):
        mirror = local_paths.get("mirror")
        if not mirror or not os.path.exists(mirror):
            self.skipTest("no mirror (ordpar/local-paths.json `mirror`)")
        short = classes.name("ordbok-subsenses")
        quick = re.compile(r'<ol class="?[^">]*\b(?:%s|ordbok-subsenses)\b' % re.escape(short))
        base = os.path.join(OUT, "bm-en")
        lists = {}                              # page id -> [(tree id, [defn, …]), …]
        for d in os.listdir(base):
            if not d.isdigit():
                continue
            try:
                with open(os.path.join(base, d, "index.html"), encoding="utf-8") as f:
                    raw = f.read()
            except OSError:
                continue
            if not quick.search(raw):
                continue
            page = builtpage.full(raw)
            for m in re.finditer(re.escape(NUM_OL) + r"(.*?)</ol>", page, re.S):
                items = re.findall(r'<li id="(?:x(\d+)-)?def(\d+)">', m.group(1))
                tree = int(items[0][0]) if items and items[0][0] else int(d)
                lists.setdefault(int(d), []).append((tree, [int(i[1]) for i in items]))
        self.assertTrue(lists, "no numbered subsense list in the build at all")
        need = {t for v in lists.values() for t, _ in v}
        lib = _library_ids()
        trees = {}
        for t in need:
            if t in lib:
                p = os.path.join(ROOT, "sources", "articles", "%d.json" % t)
                if os.path.exists(p):
                    with open(p, encoding="utf-8") as f:
                        trees[t] = json.load(f)
        rest = need - set(trees)
        with open(mirror, encoding="utf-8") as f:
            for line in f:
                m = re.match(r'\{"id":\s*(\d+)', line)
                if m and int(m.group(1)) in rest:
                    trees[int(m.group(1))] = json.loads(line).get("data")
        bad = []
        for pid, ls in sorted(lists.items()):
            for t, defns in ls:
                if len(defns) < 2:
                    bad.append((pid, t, defns, "a numbered list of one"))
                depths = _depths(trees.get(t))
                for dn in defns:
                    if not any(dep == 1 and not marked for dep, marked in depths.get(dn, [])):
                        bad.append((pid, t, dn, depths.get(dn)))
        self.assertEqual(bad, [], "%d numbered subsenses the rule makes bullets" % len(bad))


if __name__ == "__main__":
    unittest.main()
