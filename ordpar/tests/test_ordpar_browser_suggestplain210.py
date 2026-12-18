# -*- coding: utf-8 -*-
"""Site decisions 210 (Robin, 2026-12-07): the Norwegian suggestions a plain list, and a
Norwegian-only exact match showing its Norwegian definition (headless Edge).

Through `browser/suggestplain210.js`, at 1,280 px and 390 px, light and dark, against the built site:

* *ønskeplate*: the exact match, one untranslated article, first, its word in the text colour, on
  the right its first Norwegian definition ("grammofonplate som spilles i en ønskekonsert", the
  whole `snip/` line) and no "Norwegian only" tag (*fontene* until the library of 2026-12-09, then
  *epilere* until the library of 2026-12-11, then *krakelere* until the library of 2026-12-17, each
  until it was translated; no article of the dictionary links to *ønskeplate*, and the admission
  order does not reach it);
* *beknip*: the exact match of one untranslated article with no snippet keeps the tag (the row is
  never bare; *dann* until the library of 2026-12-15, when it was translated);
* a plain list: typed *tær*, *yngle*, *yngling*, *gikk*, *fange* and *strekke* with a trailing space
  (*bruke* until the library of 2026-12-17, when one of its two untranslated phrases was translated
  and the other's parent was admitted) (*ha* until
  the library of 2026-12-11, whose list no longer reached an untranslated phrase, then *løpe* until
  the library of 2026-12-15, for the same reason; *bare* until that library too, whose list no
  longer reached an untranslated headword), no rule in the
  dropdown and no label seen; the "Norwegian only" rows and the inflected forms at the bottom each
  still a `role="group"` named "Norwegian only" / "Inflected forms" by its hidden label;
* the arrow keys down *tær*'s whole list: every `aria-activedescendant` an option;
* the similar words after *kjøppte*: the form row *kjøpte* in the text colour, its headword *kjøpe*
  in the accent.

**New behaviour, so it fails before it**: on a build of the branch head before 210
(ff9615770, `ORDPAR_TEST_OUT`) the tag, the labels and the rules are there and the checks fail.
`ORDPAR_210_SHOTS=<dir>` saves the shots (*ønskeplate*, *tær*, *yngling*, *gikk*, the similar words).
*beknip* (5125) and its phrase *komme i beknip* (100909), which the admission order reaches, are
withheld on an index fixture (`fixturepages.render(..., index=True)`, `fixtureindex`) served over
the build, as they had no library row on 2026-12-17, so the row keeps its shape when a batch
reaches them (while they have none, the build's own files; the failing-before claim above not
re-checked with the fixture). The other untranslated examples are ones the admission order does not
reach, left real and checked to be still untranslated before the browser starts (`examplepins`).
Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examplepins  # noqa: E402  (the untranslated examples still untranslated)
import fixturepages  # noqa: E402  (the index side of a fixture: beknip untranslated)

RUNS = [("computer", False, False), ("computer-dark", False, True),
        ("phone", True, False), ("phone-dark", True, True)]
# "strekke " since the library of 2026-12-17: its seven set phrases in the list, one of them
# untranslated (strekke flakt, which the admission order does not reach); "bruke " until then, when
# bruke storslegga (105510) was translated and bruke hjernevindingene (117471) was about to be;
# "løpe " until the library of 2026-12-15, which translated its two (løpe spissrot 129882, løpe som
# en strikkball 130821). "yngling" (both its articles translated) since the library of 2026-12-17:
# two untranslated compounds (ynglingaktig 69590, ynglingalder 69591, which the admission order does
# not reach) and four inflected forms at the bottom; "anker" until then, when its five untranslated
# compounds (ankerkjetting, ankervakt, ankerlanterne, ankerbøye, ankerklo) were translated; "bare" until 2026-12-15, whose
# list then no longer reached an untranslated headword. "beknip" (5125): one article, untranslated,
# found only in its set phrase (100909), so no snippet; neither the article nor the phrase has a
# library row or a place on the admitted list; "dann" until 2026-12-15, when it was translated
# "yngle" since 2026-12-17 (two untranslated compounds, yngledam and yngleknopp, and its inflected
# forms) for the two groups "tær" showed until then, when its "Norwegian only" rows were gone
TYPED = ["ønskeplate", "beknip", "tær", "yngle", "yngling", "gikk", "fange", "strekke "]
SHOOT = ["ønskeplate", "tær", "yngling", "gikk"]
# *ønskeplate* (42745) since 2026-12-17 (*krakelere* 31903, "behandle overflaten på keramikk, porselen
# og lignende så den får et nett av fine sprekker", until then)
ONSKEPLATE = "grammofonplate som spilles i en ønskekonsert"

#: withheld on the index fixture: *beknip* and *komme i beknip* (no library row on 2026-12-17)
UNTRANSLATED = [5125, 100909]

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_suggestplain210: skipped —", SKIP)
        return
    # the examples the admission order does not reach stay real (`examplepins`); beknip on the fixture
    examplepins.untranslated(__file__, (42745, "ønskeplate"),
                             (101884, "strekke flakt"), (69590, "ynglingaktig"), (69591, "ynglingalder"),
                             (69585, "yngledam"), (69586, "yngleknopp"))
    FIXTURE = fixturepages.render(__file__, untranslated=UNTRANSLATED, index=True)
    if harness.OVERLAY:
        print("test_ordpar_browser_suggestplain210: its own overlay %s, not %s"
              % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_210_SHOTS")
    for tag, phone, dark in RUNS:
        args = dict(phone=phone, dark=dark, typed=TYPED, shoot=SHOOT, keys="tær", miss="kjøppte")
        if shots:
            os.makedirs(shots, exist_ok=True)
            args["shots"] = {"dir": shots.replace("\\", "/"), "tag": tag}
        RESULT[tag] = SITE.check("suggestplain210.js", args, timeout=240)


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


@unittest.skipIf(SKIP, SKIP or "")
class ExactMatch210(unittest.TestCase):

    def test_onskeplate_its_norwegian_definition(self):
        for tag, r in RESULT.items():
            first = r["typed"]["ønskeplate"]["options"][0]
            where = (tag, first)
            self.assertEqual(first["word"], "ønskeplate", where)
            self.assertEqual(first["colour"], r["text"], where)
            self.assertFalse(first["tag"], where)
            self.assertTrue(first["nb"], where)
            self.assertEqual(first["side"], ONSKEPLATE, where)
            self.assertEqual([g["options"] for g in r["typed"]["ønskeplate"]["groups"]], [], where)   # in no group

    def test_beknip_no_snippet_keeps_the_tag(self):
        for tag, r in RESULT.items():
            first = r["typed"]["beknip"]["options"][0]
            self.assertEqual(first["word"], "beknip", (tag, first))
            self.assertTrue(first["tag"], (tag, first))
            self.assertEqual(first["side"], "Norwegian only", (tag, first))


@unittest.skipIf(SKIP, SKIP or "")
class PlainList210(unittest.TestCase):

    def test_no_rule_and_no_label_seen(self):
        for tag, r in RESULT.items():
            for t, got in r["typed"].items():
                self.assertTrue(got["open"], (tag, t))
                self.assertEqual(got["rules"], 0, (tag, t))
                for g in got["groups"]:
                    self.assertFalse(g["seen"], (tag, t, g))

    def test_the_groups_keep_their_names(self):
        for tag, r in RESULT.items():
            names = {t: sorted(g["name"] for g in got["groups"]) for t, got in r["typed"].items()}
            self.assertEqual(names["yngling"], ["Inflected forms", "Norwegian only"], (tag, names))
            self.assertIn("Norwegian only", names["yngle"], (tag, names))
            self.assertIn("Inflected forms", names["yngle"], (tag, names))
            self.assertIn("Norwegian only", names["strekke "], (tag, names))
            for t, got in r["typed"].items():
                for g in got["groups"]:
                    self.assertGreater(g["options"], 0, (tag, t, g))

    def test_the_arrow_keys_walk_the_options(self):
        for tag, r in RESULT.items():
            k = r["keys"]
            self.assertGreater(k["n"], 3, tag)
            self.assertTrue(all(s["option"] for s in k["steps"]), (tag, k))
            self.assertEqual(len({s["id"] for s in k["steps"]}), k["n"], (tag, k))


@unittest.skipIf(SKIP, SKIP or "")
class SimilarForm210(unittest.TestCase):

    def test_the_form_in_the_text_colour(self):
        for tag, r in RESULT.items():
            rows = [x for x in r["similar"] if x["word"] == "kjøpte"]
            self.assertTrue(rows, (tag, r["similar"]))
            self.assertEqual(rows[0]["colour"], r["text"], (tag, rows[0]))
            self.assertEqual((rows[0]["head"], rows[0]["headColour"]), ("kjøpe", r["accent"]), (tag, rows[0]))


if __name__ == "__main__":
    unittest.main()
