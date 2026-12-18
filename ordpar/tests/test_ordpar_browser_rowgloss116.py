"""Site-review decisions 116 (Robin, 2026-10-24): only the summary glosses semibold, the "·" faded (headless Edge).

The ruling: semibold for English equivalents only, and the `·` faded — the summary
glosses (42) at weight 600, at their sizes and colour, wherever a row shows them; English
definition lines stay regular text, also where the article has no summary glosses,
and every Norwegian line too; the " · " between glosses in the muted grey (`--ordpar-muted`,
#757070, night #b9b6b6) "(but still semibold)" — in the weight of the gloss it opens. Read piece
by piece in each place (`browser/rowgloss116.js`), light and dark:

* the suggestions for *tekke* (a gloss list, one-article rows, the "Norwegian only" rows'
  definitions; *fange* until 2026-12-15, see below), *fly* and *ta til etterretning* (101669: translated, no summary gloss — a fixed
  expression with no card of its own has none — so its set phrase in the row, regular);
* Recent and History after searching *renning*, *kjese* (*fly* until 2026-12-09, *lut* until
  2026-12-11), *ta til etterretning*, *husene*, *hus*, *fange*;
* the list view for *renning* (a gloss of several items), *kjese* (*yste*, Norwegian, among the
  glosses) and *ta til etterretning* (its definition line); the inflected-form rows under *husene*;
  favourites (*hus*, *kjese* II, *ta til etterretning*);
* the article head of *hus* (already 600, decisions 42) and the mini's header for *overhus* on
  *hus* (114's 600): their separators. The header is read once the mini's body is in (`aria-busy` gone,
  the mini tagged with the article's `lang`): drawn at the click, it inherits the Norwegian line's
  `lang` until then, which a fixed 300 ms read caught on a slow answer (2026-10-25).

For each place: the named summary glosses 600, the named definition lines 400, every Norwegian
piece 400; every separator in the muted colour and the weight of the piece after it; a separator
present where a summary gloss of several items is shown. Which text is a summary gloss is the
data's (`summary.gloss`; the texts below as the build of 2026-12-11 has them).

Until 2026-11-27, when the summary glosses were re-authored, the examples were partly others: *båtdekk*
(8611) for the translated article with no summary gloss (it now has one, "boat deck"); *fange* II's
English definition in *fange*'s rows (now its gloss, "armful"); the inflected rows under *fanger*,
favourites with *fly* V, and the mini of *bosted*, each with a summary gloss of several items, which
those no longer have (*husene*, *hus* and *overhus* do). The list view for *fly* now shows no gloss
of several items, so no separator is expected there; favourites' rows are the same row snippets.
Until 2026-12-09 the list view was *fly*'s and favourites held *fly* I (15540), Norwegian only:
every *fly* was translated that day ("plane, aircraft" and "pilot, aviator" became "plane" and
"pilot"), so *lut* stands there, two translated articles and two untranslated, and favourites hold
*lut* II (36131, then with no library row). On 2026-12-11 every *lut* was translated, so *renning*
stands there, two translated articles (*renning* I "warp (in weaving)", II "shoot, sucker · sapling")
and one untranslated, and favourites held *renning* III (126129). On 2026-12-17 *renning* III was
translated too: *renning*'s list view keeps its separator, and the Norwegian-only row among translated
ones is *kjese*'s (I "rennet" translated, II "yste" untranslated, 29640) in a place of its own, since
no word of this build has a Norwegian-only row beside a summary gloss of several items; favourites
hold *kjese* II.
**Since 2026-12-18 an index fixture** (`fixturepages.render(..., index=True)`, `fixtureindex`, served
over the build) withholds *renning* III (126129) as it was until 2026-12-17, with no library row, so
*renning*'s list view again shows its Norwegian line ("det å renne") beside the glosses of several
items, the shape no word of the build has; *kjese*'s place stays as well. *kjese* II and
*tekkehalm* (133184) are withheld too, as they had no library row on 2026-12-17, so their places
keep their shapes when a batch reaches them (while they have none, the build's own files).
Until 2026-12-11 the "Norwegian only" row among *fange*'s suggestions was *fanger* (13798, "person eller
gjenstand som fanger (opp) noe"), translated that day; *fangedrakt* (13793) stood there until
2026-12-15, when it was translated too, and with it every word *fange*'s suggestions hold, so no
"Norwegian only" row was left there. The suggestions for *tekke* stand there since (the key keeps
*fange*'s name): the gloss list of *tekke* I-IV, *tekkes* and *tekkelig* one article each, and four
"Norwegian only" rows, among them *tekkehalm* (133184, no library row, no card, not admitted). The
searches for *fange* (Recent, History) are unchanged.
`ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site, the fixture not served (before
the build: fails — every gloss 400, the separator in the text colour; not re-checked with the
fixture). Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixturepages  # noqa: E402  (the index side of a fixture: the examples untranslated)

MUTED = {False: "rgb(117, 112, 112)", True: "rgb(185, 182, 182)"}

#: place -> ([summary glosses: 600], [definition lines, set phrases: 400], a separator expected)
CASES = {
    # the suggestions for *tekke* since 2026-12-15, *tekkehalm*'s definition among them (for *fange*
    # until then: "to catch, to capture", "prisoner", "armful", "captivity" and *fangedrakt*'s
    # "reglementert drakt som fanger bruker i fengsel", *fanger*'s until 2026-12-11)
    "suggestFange": (["to roof", "roof", "roofing", "way with (someone)", "to please, to ingratiate oneself with"],
                     ["langhalm til å kle hustak med"], True),
    "suggestFly": (["to fly", "plane", "pilot"], [], True),
    "suggestExpr": ([], ["to take note of"], False),
    # *kjese*'s glosses since 2026-12-17 (*renning*'s "warp" and "shoot, sucker" from 2026-12-11,
    # *lut*'s "lye" and "stooped" until then)
    "recent": (["rennet", "house"], ["to take note of"], True),
    "history": (["rennet", "house", "to catch, to capture", "prisoner"],
                ["to take note of"], True),
    # the list view for *renning* since 2026-12-11 (the key keeps *lut*'s name; see the docstring):
    # all three translated since 2026-12-17, so its Norwegian line ("det å renne", III) went to
    # *kjese*'s list view: I "rennet" translated, II "yste" Norwegian only (no word of this build
    # has a Norwegian-only row beside a gloss of several items); since 2026-12-18 *renning* III is
    # withheld on the index fixture, so its line is back beside II's glosses
    "listLut": (["warp", "shoot, sucker", "sapling"], ["det å renne"], True),
    "listNb": (["rennet"], ["yste"], False),
    "listExpr": ([], ["to accept as a fact, to note"], False),
    "inflected": (["house", "building"], [], True),
    "favourites": (["house", "building"], ["yste", "to accept as a fact, to note"], True),
    "articleHead": (["house", "building"], [], True),
    # site decisions 196: the qualifier "(in the definite singular)" in normal weight
    # (test_ordpar_browser_qualifiers196); "(as Overhuset)" and "upper house, upper chamber" until 2026-12-09
    "miniHead": (["upper house", "House of Lords"], [], True),
}

#: withheld on the index fixture: *renning* III (126129; no library row until 2026-12-17), *kjese* II
#: (29640) and *tekkehalm* (133184), neither with a library row on 2026-12-17
UNTRANSLATED = [126129, 29640, 133184]

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_rowgloss116: skipped —", SKIP)
        return
    FIXTURE = fixturepages.render(__file__, untranslated=UNTRANSLATED, index=True,
                                  words=["renning", "kjese", "tekke"])
    if harness.OVERLAY:
        print("test_ordpar_browser_rowgloss116: its own overlay %s, not %s" % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    for dark in (False, True):
        RESULT[dark] = SITE.check("rowgloss116.js", dict(dark=dark))


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


def _theme(dark):
    return "dark" if dark else "light"


@unittest.skipIf(SKIP, SKIP or "")
class RowGlosses(unittest.TestCase):

    def _pieces(self, dark, place):
        got = RESULT[dark]["places"].get(place)
        self.assertTrue(got, "%s (%s): nothing found on %s" % (place, _theme(dark), RESULT[dark]["base"]))
        return got

    def _find(self, pieces, text):
        for p in pieces:
            if p["t"].strip().lstrip("—").strip() == text:
                return p
        return None

    def test_a_the_theme_took(self):
        for dark in (False, True):
            self.assertEqual(RESULT[dark]["dark"], dark, _theme(dark))

    def test_b_summary_glosses_semibold(self):
        for dark in (False, True):
            for place, (glosses, _defs, _sep) in CASES.items():
                pieces = self._pieces(dark, place)
                for g in glosses:
                    p = self._find(pieces, g)
                    self.assertIsNotNone(p, "%s (%s): no %r in %s" % (place, _theme(dark), g, pieces))
                    self.assertEqual(p["w"], "600", "%s (%s): the summary gloss %r: %s on %s"
                                     % (place, _theme(dark), g, p, RESULT[dark]["base"]))

    @fixturepages.needs_fixture
    def test_c_definition_lines_regular(self):
        for dark in (False, True):
            for place, (_glosses, defs, _sep) in CASES.items():
                pieces = self._pieces(dark, place)
                for d in defs:
                    p = self._find(pieces, d)
                    self.assertIsNotNone(p, "%s (%s): no %r in %s" % (place, _theme(dark), d, pieces))
                    self.assertEqual(p["w"], "400", "%s (%s): the definition line %r: %s"
                                     % (place, _theme(dark), d, p))
                for p in pieces:
                    if p["lang"] == "nb":
                        self.assertEqual(p["w"], "400", "%s (%s): a Norwegian line: %s" % (place, _theme(dark), p))

    def test_d_separators_faded_in_the_glosss_weight(self):
        for dark in (False, True):
            for place, (_glosses, _defs, want_sep) in CASES.items():
                pieces = self._pieces(dark, place)
                seps = [i for i, p in enumerate(pieces) if p["sep"]]
                if want_sep:
                    self.assertTrue(seps, "%s (%s): no separator in %s" % (place, _theme(dark), pieces))
                for i in seps:
                    p = pieces[i]
                    self.assertEqual(p["c"], MUTED[dark], "%s (%s): the separator's colour: %s on %s"
                                     % (place, _theme(dark), p, RESULT[dark]["base"]))
                    nxt = pieces[i + 1] if i + 1 < len(pieces) else None
                    self.assertIsNotNone(nxt, "%s: a separator with nothing after it" % place)
                    self.assertEqual(p["w"], nxt["w"], "%s (%s): the separator's weight %s, the gloss after it %s"
                                     % (place, _theme(dark), p, nxt))


if __name__ == "__main__":
    unittest.main()
