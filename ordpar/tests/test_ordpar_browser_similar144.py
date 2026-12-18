"""Site decisions 144 (Robin, 2026-10-27): the similar headwords as rows after a miss (headless Edge).

Through `browser/similar144.js`, at 1,280 px and at 390 px (a phone), light and dark, against the
built site:

* **the misses** *moderatx*, *reilee*, *kitlee* and *kjøppte* (the inflected-form case): the "Similar
  headwords" list is the rows' list (`ordpar-similar-rows`, no pills); each row a link
  (`a.ordpar-option`) with the word in `lang="nb"` (the link itself unmarked, its English is not
  Norwegian), in the accent where it has a translated article and in the text colour where not;
  its word class where it heads one article; the side straight after the word (not at the right
  edge), after a muted em dash; a thin line above every row but the first; no row left pending; no
  sideways scroll. *moderat*: adjective, a semibold gloss; *moderato* (two articles, none
  translated): each homograph's numeral and its Norwegian definition, all `nb`, no "2 articles"
  (*hus* and *husk* on *husx* until 2026-12-11, *bris* and *brisk* on *brisx* until 2026-12-15, *gas*
  and *gast* on *gasx* until 2026-12-17); *reile*: no word class, numbered glosses and "+ N more",
  all English (*fly* on *flyy* until 2026-12-09, *ranke* on *rankee* until 2026-12-11, *kolle* on
  *kollee* until 2026-12-17); *kitle*:
  verb, its Norwegian definition (*huse* on *husx* until 2026-11-29, then *spisse* on *spisee*
  until 2026-12-09, each until it was translated); *kjøpte*: "inflected form of kjøpe". No row mixes English and
  Norwegian.
* **the hit** *katt* (its word page): the bare list, unchanged — each link the word alone,
  `lang="nb"`, a pill.
* **every place**: the 404 shell's search of a mistyped address (`/bm-en/moderatx`) and a miss
  typed into a word page's box (*katt*'s page, *reilee*) draw the same rows;
* **no search reported** (site decisions 104, 2026-11-30: daily readers only): with `ordparEvents`
  stubbed by a recorder of any call, the search typed and a click on the second row and a middle
  click on the first call nothing.
* **the suggestions** for *moderato* (*husk* until 2026-12-11, *brisk* until 2026-12-15, *gast* until
  2026-12-17) and **History** after searching it: the
  Norwegian homograph list (numerals I and II, Norwegian text), not "2 articles".

The examples' untranslated articles (*moderato* I and II, *reile* I and III, *kitle*) are withheld
on an index fixture (`fixturepages.render(..., index=True)`, `fixtureindex`) served over the build
(`ORDPAR_TEST_OVERLAY`): its index files and pages where it has them, the build's elsewhere, so the
rows keep their shapes when a batch reaches those articles (while none has a library row, the
build's own files). Under `ORDPAR_TEST_BASE` the fixture is not served.

A new feature, not a fault: a run against ordpar.no before 144's deploy fails on the rows, which
says nothing more (not re-checked with the fixture). `ORDPAR_144_SHOTS=<dir>` saves the shots (the build's report). Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixturepages  # noqa: E402  (the index side of a fixture: the examples untranslated)

# *moderato* I and II (122827, 122828), *reile* I and III (126161, 126164) and *kitle* (29388) are
# withheld on an index fixture served over the build, as they had no library row on 2026-12-17; see
# the docstring for the examples before them
UNTRANSLATED = [122827, 122828, 126161, 126164, 29388]
MISSES = ["moderatx", "reilee", "kitlee", "kjøppte"]
HIT = "katt"
SUGGEST = "moderato"
RUNS = [("computer", False, False), ("computer-dark", False, True),
        ("phone", True, False), ("phone-dark", True, True)]

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_similar144: skipped —", SKIP)
        return
    FIXTURE = fixturepages.render(__file__, untranslated=UNTRANSLATED, index=True)
    if harness.OVERLAY:
        print("test_ordpar_browser_similar144: its own overlay %s, not %s" % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_144_SHOTS")
    for tag, phone, dark in RUNS:
        args = dict(phone=phone, dark=dark, misses=MISSES, hit=HIT, suggest=SUGGEST)
        if shots:
            os.makedirs(shots, exist_ok=True)
            args["shots"] = {"dir": shots.replace("\\", "/"), "tag": tag}
        RESULT[tag] = SITE.check("similar144.js", args)


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


def _texts(side, **flags):
    return [p["t"] for p in side if all(p.get(k) == v for k, v in flags.items())]


def _homographs(side):
    """Both of *moderato*'s homographs accounted for: I and II listed, or (where the row is too narrow,
    a phone) I listed and "+ 1 more"."""
    hg, more = _texts(side, hg=True), _texts(side, more=True)
    return hg[:2] == ["I", "II"] or (hg == ["I"] and more == ["+ 1 more"])


def _langs(side):
    """The languages of a side's words (not its numerals, not "+ N more", not a tag)."""
    return {p["lang"] for p in side if not p["hg"] and not p["more"] and not p["tag"]}


@unittest.skipIf(SKIP, SKIP or "")
class Misses(unittest.TestCase):

    def rows(self, tag, q):
        got = RESULT[tag]["misses"][q]
        self.assertIsNotNone(got, "no similar section for %r (%s)" % (q, tag))
        return got, {r["word"]: r for r in got["rows"]}

    def test_a_the_rows_list(self):
        for tag in RESULT:
            r = RESULT[tag]
            for q in MISSES:
                got, _rows = self.rows(tag, q)
                self.assertIn("ordpar-similar-rows", got["cls"].split(), (tag, q))
                self.assertEqual(got["display"], "block", (tag, q))
                self.assertLessEqual(got["scroll"], got["inner"], "sideways scroll: %s %s" % (tag, q))
                for i, row in enumerate(got["rows"]):
                    where = (tag, q, row["word"])
                    self.assertTrue(row["row"], where)
                    self.assertFalse(row["pending"], where)
                    self.assertEqual(row["aLang"], "", where)
                    self.assertEqual(row["wordLang"], "nb", where)
                    self.assertTrue(row["href"].startswith("/bm-en/"), where)
                    self.assertEqual(row["colour"], r["accent"] if row["translated"] else r["text"], where)
                    if row["side"]:
                        self.assertEqual(row["dash"], '"—"', where)
                        self.assertNotEqual(row["dashColour"], r["text"], where)     # muted
                        self.assertGreaterEqual(row["gap"], 0, where)
                        self.assertLess(row["gap"], 40, "the side is not after the word: %r" % (where,))
                    self.assertEqual(row["line"], "solid 1px" if i else "", where)
                    if not row["form"]:     # an inflected form's row: the label, then the headword
                        self.assertLessEqual(len(_langs(row["side"])), 1, "English and Norwegian in one row: %r" % (where,))

    def test_b_moderatx(self):
        for tag in RESULT:
            # *moderatx* since the library of 2026-12-17, which translated *gast* (on *gasx*, from
            # 2026-12-15, beside the noun *gas*); *brisk* on *brisx* from 2026-12-11, *husk* on *husx*
            # until then; *moderato* (122827, 122828) is among the last articles the admission order
            # reaches, and *moderat* (38843) beside it is a translated adjective; the same example as
            # test_ordpar_similar144.py's
            _got, rows = self.rows(tag, "moderatx")
            moderat, moderato = rows["moderat"], rows["moderato"]
            self.assertEqual((moderat["pos"], moderat["translated"]), ("adjective", True), tag)
            self.assertTrue(_texts(moderat["side"], sgloss=True), (tag, moderat))
            self.assertEqual(_langs(moderat["side"]), {"en"}, tag)
            # Robin, 2026-10-27: each homograph with its first Norwegian definition, not "2 articles"
            self.assertEqual(moderato["pos"], "", tag)
            self.assertFalse(moderato["translated"], tag)
            self.assertTrue(_homographs(moderato["side"]), (tag, moderato["side"]))
            self.assertEqual(_langs(moderato["side"]), {"nb"}, (tag, moderato["side"]))
            self.assertNotIn("articles", " ".join(_texts(moderato["side"])), tag)
            # the untranslated one-article verb: *kitle* in test_d (*huse* on *husx* until 2026-11-29)

    def test_c_reilee(self):
        for tag in RESULT:
            # several articles, some translated: *reile* (three: II translated, I and III not) since
            # the library of 2026-12-17, which translated the rest of *kolle*'s (on *kollee*, from
            # 2026-12-11); *ranke*'s (on *rankee*) until 2026-12-11, *fly*'s (on *flyy*) until
            # 2026-12-09
            _got, rows = self.rows(tag, "reilee")
            reile = rows["reile"]
            self.assertEqual(reile["pos"], "", tag)
            self.assertTrue(reile["translated"], tag)
            self.assertTrue(_texts(reile["side"], hg=True), (tag, reile["side"]))
            self.assertTrue(any(t.startswith("+ ") for t in _texts(reile["side"], more=True)), (tag, reile["side"]))
            self.assertEqual(_langs(reile["side"]), {"en"}, (tag, reile["side"]))

    def test_d_kitlee(self):
        for tag in RESULT:
            _got, rows = self.rows(tag, "kitlee")
            kitle = rows["kitle"]
            # an untranslated verb heading one article: its word class and its Norwegian definition
            # (*huse* on *husx* until 2026-11-29, when it was translated; then *spisse* on *spisee*
            # until 2026-12-09, when it was too; *kitle* has no library row, no card and is not
            # admitted)
            self.assertEqual((kitle["pos"], kitle["translated"], _langs(kitle["side"])), ("verb", False, {"nb"}),
                             (tag, kitle))

    def test_e_an_inflected_form(self):
        for tag in RESULT:
            _got, rows = self.rows(tag, "kjøppte")
            row = rows["kjøpte"]
            self.assertTrue(row["form"], (tag, row))
            self.assertEqual(row["pos"], "", tag)
            joined = "".join(p["t"] for p in row["side"])
            self.assertIn("inflected form of", joined, (tag, row["side"]))
            self.assertIn("kjøpe", joined, (tag, row["side"]))


@unittest.skipIf(SKIP, SKIP or "")
class TheHitKeepsItsList(unittest.TestCase):

    def test_katt(self):
        for tag in RESULT:
            got = RESULT[tag]["hit"]
            self.assertIsNotNone(got, tag)
            self.assertNotIn("ordpar-similar-rows", got["cls"].split(), tag)
            self.assertEqual(got["display"], "flex", tag)
            self.assertTrue(got["rows"], tag)
            for row in got["rows"]:
                self.assertFalse(row["row"], (tag, row))
                self.assertEqual(row["text"], row["word"], (tag, row))
                self.assertEqual(row["aLang"], "nb", (tag, row))
                self.assertNotIn(row["bg"], ("rgba(0, 0, 0, 0)", "transparent"), (tag, row))
                self.assertNotEqual(row["radius"], "0px", (tag, row))


@unittest.skipIf(SKIP, SKIP or "")
class EveryPlace(unittest.TestCase):
    """The 404 shell (a mistyped address searched there) and a word page's box (a miss answered in
    place) draw the same rows."""

    def test_the_404_shell_and_a_word_page(self):
        for tag in RESULT:
            for place, got in RESULT[tag]["places"].items():
                self.assertIn("ordpar-similar-rows", got["cls"].split(), (tag, place, got))
                self.assertGreater(got["rows"], 0, (tag, place, got))


@unittest.skipIf(SKIP, SKIP or "")
class NoSearchReported(unittest.TestCase):

    def test_the_search_and_the_choices_call_nothing(self):
        for tag in RESULT:
            L = RESULT[tag]["listener"]
            words = L["words"]
            self.assertGreater(len(words), 1, tag)                   # the rows were there to click
            self.assertEqual(L["calls"], [], (tag, L))
            self.assertEqual(L["path"], "/bm-en/", tag)              # the navigation held off


@unittest.skipIf(SKIP, SKIP or "")
class SuggestionsAndHistory(unittest.TestCase):

    def check(self, got, where):
        self.assertIsNotNone(got, where)
        self.assertFalse(got["translated"], where)
        self.assertTrue(_homographs(got["side"]), (where, got["side"]))
        self.assertEqual(_langs(got["side"]), {"nb"}, (where, got["side"]))
        self.assertNotIn("articles", " ".join(_texts(got["side"])), where)

    def test_the_suggestions_for_moderato(self):
        for tag in RESULT:
            self.check(RESULT[tag]["suggest"], (tag, "suggestions"))

    def test_history_with_moderato(self):
        for tag in RESULT:
            self.check(RESULT[tag]["history"], (tag, "history"))


if __name__ == "__main__":
    unittest.main()
