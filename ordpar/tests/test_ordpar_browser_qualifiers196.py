"""Site decisions 196: the summary gloss's qualifiers in normal weight, explanation entries plain
and upright, mentions in italics, in every place it shows (headless Edge).

Read piece by piece (`browser/qualifiers196.js`) with each piece's computed weight and style, on
a computer in light and dark and on a phone in light:

* the article head of *borgerlig* (7049: three entries, the first and the second with a qualifier
  since its gloss was rewritten on 2026-12-09, the first and the last until then; *vel*, 67402,
  until 2026-11-29, when its gloss lost its qualifiers), *dugnad* (11113: a
  qualifier in its first entry), *alkekonge* (804: two variety labels), *a* (8: "particle used
  only in exclamations, before *meg*", an explanation entry with a mention; 7: an explanation
  entry) and *blåruss* (6713: an explanation entry with a mention, then a qualifier);
* the list view's row of each but 7;
* the suggestions for *borgerlig*, *dugnad*, *alkekonge* and *blåruss* (*a* 8 sits under "+ 4
  more" in "a"'s row);
* the hover peek of *borgerlig* on *borgerlig moral* (118557), of *alkekonge* on 31175 (a Norwegian-only page), of *rødruss*
  (49320: an explanation entry with a mention) on 6713 and of *a* 7 on 104 (no page links to *a* 8);
* on a computer, the small article's header for *borgerlig* opened on 118557.

Pinned in each: every qualifier's words and both its brackets at weight 400; the equivalents
before them at 600 (the head, the rows, the suggestions and the small article's header set the
summary gloss semibold, site decisions 116) or, in a peek, at the peek's own weight, which is
not changed; an explanation entry at 400 and upright, its mention in italics, in an `em`.

`ORDPAR_TEST_OUT` names another built folder (the deploy clone of the live site fails: every
qualifier as heavy as its equivalent, the explanation entries 600, the mention upright in the rows,
suggestions and peeks); `ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site.
`ORDPAR_QUAL196_SHOTS=<folder>` also photographs every place. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

#: place -> [(piece text, weight, style)] that must be found, each a whole text node
QUAL = {
    "7049": [("in politics", "400", "normal"), ("(", "400", "normal"), (")", "400", "normal")],
    "11113": [("unpaid joint work, a Norwegian tradition", "400", "normal")],
    "804": [("British", "400", "normal"), ("US", "400", "normal")],
}
# *borgerlig*'s first equivalent since 2026-12-09 ("non-socialist, centre-right" until then)
EQUIV = {"7049": "non-socialist", "11113": "voluntary work day, community work",
         "804": "little auk"}
EXPL = {
    "8": ("particle used only in exclamations, before", "meg"),
    "49320": ("graduating pupil in red in the", "russ"),
    "6713": ("graduating pupil in blue in the", "russ"),
    "7": ("preposition meaning 'with', 'in', 'on' or 'for', found only in phrases borrowed from "
          "other languages", None),
}
#: which places each article is read in
PLACES = {"7049": ("head", "list", "suggest", "peek", "mini"), "11113": ("head", "list", "suggest"),
          "804": ("head", "list", "suggest", "peek"), "8": ("head", "list"), "49320": ("peek",),
          "7": ("head", "peek"), "6713": ("head", "list", "suggest")}
RUNS = (("light", dict(dark=False, phone=False)), ("dark", dict(dark=True, phone=False)),
        ("phone", dict(dark=False, phone=True)))

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_qualifiers196: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_QUAL196_SHOTS")
    for name, a in RUNS:
        if shots:
            os.makedirs(shots, exist_ok=True)
            a = dict(a, shots={"dir": shots.replace("\\", "/"), "prefix": name})
        RESULT[name] = SITE.check("qualifiers196.js", a)


def tearDownModule():
    if SITE:
        SITE.close()


@unittest.skipIf(SKIP, SKIP or "")
class Qualifiers(unittest.TestCase):

    def pieces(self, run, place, aid):
        if place == "mini" and aid == "7049" and dict(RUNS)[run]["phone"]:     # read on a computer only
            return None
        got = RESULT[run]["places"].get(place + aid)
        self.assertTrue(got, "%s %s%s: nothing found on %s" % (run, place, aid, RESULT[run]["base"]))
        return got

    def find(self, pieces, text):
        for p in pieces:
            if p["t"].strip().lstrip("—").strip().rstrip(",").strip() == text:
                return p
        return None

    def test_a_the_theme_took(self):
        for name, a in RUNS:
            self.assertEqual(RESULT[name]["dark"], a["dark"], name)

    def test_b_qualifiers_plain(self):
        for run, _a in RUNS:
            for aid, want in QUAL.items():
                for place in PLACES[aid]:
                    pieces = self.pieces(run, place, aid)
                    if pieces is None:
                        continue
                    for text, w, st in want:
                        p = self.find(pieces, text)
                        self.assertIsNotNone(p, "%s %s%s: no %r in %s" % (run, place, aid, text, pieces))
                        self.assertEqual((p["w"], p["st"]), (w, st), "%s %s%s: %r is %s on %s"
                                         % (run, place, aid, text, p, RESULT[run]["base"]))

    def test_c_equivalents_keep_their_weight(self):
        for run, _a in RUNS:
            for aid, text in EQUIV.items():
                for place in PLACES[aid]:
                    pieces = self.pieces(run, place, aid)
                    if pieces is None:
                        continue
                    p = self.find(pieces, text)
                    self.assertIsNotNone(p, "%s %s%s: no %r in %s" % (run, place, aid, text, pieces))
                    if place == "peek":
                        # the peek's own weight, whatever it is: a qualifier lighter only where
                        # the equivalent is heavier than normal
                        continue
                    self.assertEqual(p["w"], "600", "%s %s%s: the equivalent %r is %s"
                                     % (run, place, aid, text, p))

    def test_d_explanation_entries_plain_upright_mention_italic(self):
        for run, _a in RUNS:
            for aid, (text, mention) in EXPL.items():
                for place in PLACES[aid]:
                    pieces = self.pieces(run, place, aid)
                    if pieces is None:
                        continue
                    p = self.find(pieces, text)
                    self.assertIsNotNone(p, "%s %s%s: no %r in %s" % (run, place, aid, text, pieces))
                    self.assertEqual((p["w"], p["st"]), ("400", "normal"), "%s %s%s: the explanation "
                                     "entry %s on %s" % (run, place, aid, p, RESULT[run]["base"]))
                    if mention:
                        m = self.find(pieces, mention)
                        self.assertIsNotNone(m, "%s %s%s: no %r in %s" % (run, place, aid, mention, pieces))
                        self.assertEqual((m["st"], m["tag"]), ("italic", "em"), "%s %s%s: the mention %s"
                                         % (run, place, aid, m))
                        self.assertEqual(m["w"], "400", "%s %s%s: the mention %s" % (run, place, aid, m))


if __name__ == "__main__":
    unittest.main()
