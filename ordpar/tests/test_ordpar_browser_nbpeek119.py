"""Site-review decisions 119 (Robin, 2026-10-24): a Norwegian-only article's links carry their target's English, as the browser shows it (headless Edge).

The style lab's pick (breaking as the article): on a Norwegian-only
article, a bare link to a translated target with summary glosses shows the glosses in its hover
peek and in the mini's header; a link to one sense of a translated target shows that sense's whole
English definition line in the peek, broken where the article breaks it (after each ";"), in
regular weight (400), wrapping at 22rem for a single long clause, and the mini's header stays the
headword alone; nothing for an untranslated target. Through `browser/nbpeek119.js`, the site's
defaults, with a mouse, at 1280 × 900 and at 390 (a phone's width):

* *skipsur* (52907) → *ur* II (64749), bare: the peek shown, "clock · watch", at the gloss
  peeks' weight (600); the mini's header "ur (II) — clock · watch" (until 2026-11-27 *stø* II's
  *lene* II, whose glosses became one, "to lean", so the join no longer showed; until 2026-12-15
  *dreneringsrør*, 10816, → *rør* I, "pipe · tube": *dreneringsrør* was translated, so its page is
  no longer Norwegian only; *skipsur* has no library row);
* *viljeutsagn* (135214) → *viljen* 2 (68299 #def4): the peek "what one or someone else wants;" and
  "wish" on two lines, weight 400, no wider than 22rem and inside the window; the mini's header
  "viljen (2)" alone (until 2026-12-17 *råme*, 49539, → *rå* IV 2, "wet (right through);" / "damp":
  *råme* was translated, so its link carries its own gloss, "damp"; until 2026-12-09 *stø* II → *stø* IV 1, "to hold up, upright or in place;" / "to support, to
  help": *stø* II was translated, so its links no longer carry the target's line; until 2026-12-15
  *ekvipering*, 12222, → *forretning* 4, "an enterprise, a business that buys and sells;" / "a
  trading house, a shop": *ekvipering* was translated, so its link carries its own gloss, "shop");
* *gørrvom* (136322) → *gørrsekk* 1 (136320 #def2), Norwegian only: no peek; the header the
  headword alone (until 2026-12-17 *sverdside*, 58678, → *spinneside* 1, 56107, translated since;
  until 2026-11-29 *stø* II's *skorde* I 1, 53420, until 2026-12-09 *kappleik*'s
  *bygdedans* 1, 8286, until 2026-12-11 *rosse*'s *flage* 1, 15176, and until 2026-12-15 *koloritt*'s
  *klangfarge* 1, 29898, each translated since, so that its link carries the sense's English line);
* *blysulfid* (6638) → *bly* 1 (6613 #def2), an 86-character line in three clauses: three lines,
  none wider than 22rem (until 2026-12-11 *kuriøs*, 32852, → *rar* 2, 88 characters: *kuriøs* was
  translated, so its link carries its own gloss; *blysulfid* has no library row and no card);
* the minis follow (cut from their pages): the mini of *gosse* (136623, Norwegian only) opened on
  *gosse seg* (136741) carries its *god* (20435) link's peek, "good · well (as an adverb)", the
  glosses of that translated word, two glosses and the second's qualifier (until 2026-12-17 the mini
  of *råske*, 49551, opened on *råme*, with its *fuktighet* link's "moisture · humidity (of the
  air)", translated since; until 2026-12-09 the mini
  of *merkverdig*, 38021, opened on *kuriøs*, with its *underlig* link's "strange, odd": *merkverdig*
  was translated, so its mini is no longer Norwegian only; until 2026-12-15 the mini of
  *herreekvipering*, 23378, opened on *ekvipering*, with its *herreklær* link's "menswear, men's
  clothing", translated since).

The Norwegian-only pages and targets of 2026-12-17 are among the last articles the admission order
reaches, and each is checked to be still untranslated before the browser starts (`examplepins`),
except *skipsur* and *blysulfid*, which the order would reach within about 4,200 and 1,900
admissions: since 2026-12-18 they are a fixture (`fixturepages`), their pages rendered with both
withheld (neither had a library row on 2026-12-17) and served over the build
(`ORDPAR_TEST_OVERLAY`), their links' targets (*ur* II, *bly*) the library's. Under
`ORDPAR_TEST_BASE` the fixture is not served.

`ORDPAR_TEST_BASE` points it at another copy (the live site before the build, snapshot
be80aae5188: fails — no peek on any of *stø* II's links, every header the headword alone).
Skipped without Edge, bun or a build. The page HTML's side: `test_ordpar_nbpeek119.py`.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examplepins  # noqa: E402  (the untranslated examples still untranslated)
import fixturepages  # noqa: E402  (skipsur's and blysulfid's pages rendered untranslated)

# *blysulfid* since 2026-12-11 (*kuriøs* until then); *skipsur* since 2026-12-15 (*dreneringsrør*
# until then); *viljeutsagn*, *gørrvom* and *gosse seg* since 2026-12-17 (*råme*, *sverdside* and
# *råme* again until then); see the docstring
VILJEUTSAGN, BLYSULFID, SKIPSUR, GORRVOM, GOSSE_SEG = 135214, 6638, 52907, 136322, 136741
UR, VILJEN, GORRSEKK, BLY = "/bm-en/64749/", "/bm-en/68299/#def4", "/bm-en/136320/#def2", "/bm-en/6613/#def2"
GOSSE = "/bm-en/136623/"
GLOSSES = "clock · watch"
CASES = [{"page": SKIPSUR, "href": UR}, {"page": VILJEUTSAGN, "href": VILJEN}, {"page": GORRVOM, "href": GORRSEKK},
         {"page": BLYSULFID, "href": BLY}]

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason() or fixturepages.available()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_nbpeek119: skipped —", SKIP)
        return
    examplepins.untranslated(__file__, (VILJEUTSAGN, "viljeutsagn"),
                             (GORRVOM, "gørrvom"), (136320, "gørrsekk"),
                             (GOSSE_SEG, "gosse seg"), (136623, "gosse"))
    # skipsur and blysulfid, a fixture (the docstring)
    FIXTURE = fixturepages.render(__file__, [SKIPSUR, BLYSULFID], [SKIPSUR, BLYSULFID])
    if harness.OVERLAY:
        print("test_ordpar_browser_nbpeek119: its own overlay %s, not %s" % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    for w in (1280, 390):
        RESULT[w] = SITE.check("nbpeek119.js", {"w": w, "cases": CASES, "inMini": [
            {"page": GOSSE_SEG, "href": GOSSE, "inner": "/bm-en/20435/"}] if w == 1280 else []})


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


@unittest.skipIf(SKIP, SKIP or "")
class NbPeeks(unittest.TestCase):

    def case(self, w, href):
        c = [c for c in RESULT[w]["cases"] if c["href"] == href][0]
        self.assertTrue(c["found"], "no link %s at %d px on %s" % (href, w, RESULT[w]["base"]))
        return c, "at %d px on %s: %s" % (w, RESULT[w]["base"], c)

    def test_a_a_bare_link_the_glosses(self):
        for w in RESULT:
            c, where = self.case(w, UR)
            self.assertTrue(c["peek"] and c["peek"]["shown"], where)
            self.assertEqual(c["peek"]["text"], GLOSSES, where)
            self.assertEqual(c["peek"]["weight"], "600", where)
            self.assertEqual(c["head"], "ur (II) — " + GLOSSES, where)

    def test_b_one_sense_the_line_broken_in_regular_weight(self):
        for w in RESULT:
            c, where = self.case(w, VILJEN)
            p = c["peek"]
            self.assertTrue(p and p["shown"], where)
            self.assertEqual(p["text"], "what one or someone else wants;\nwish", where)
            self.assertEqual(p["weight"], "400", where)
            self.assertEqual(p["lines"], 2, where)
            self.assertLessEqual(p["width"], 22 * p["rem"] + 0.5, where)
            self.assertGreaterEqual(p["left"], 0, where)
            self.assertLessEqual(p["right"], p["vw"], where)
            self.assertEqual(c["head"], "viljen (2)", where)

    def test_c_an_untranslated_target_nothing(self):
        for w in RESULT:
            c, where = self.case(w, GORRSEKK)
            self.assertIsNone(c["peek"], where)
            self.assertEqual(c["head"], "gørrsekk (1)", where)

    def test_d_a_long_line_wraps_at_22rem(self):
        for w in RESULT:
            c, where = self.case(w, BLY)
            p = c["peek"]
            self.assertTrue(p and p["shown"], where)
            self.assertEqual(p["text"].count("\n"), 2, where)
            self.assertGreaterEqual(p["lines"], 3, where)
            self.assertLessEqual(p["width"], 22 * p["rem"] + 0.5, where)
            self.assertLessEqual(p["right"], p["vw"], where)

    def test_e_a_norwegian_only_mini_follows(self):
        m = RESULT[1280]["inMini"][0]
        where = "on %s: %s" % (RESULT[1280]["base"], m)
        self.assertTrue(m["opened"] and m["found"], where)
        self.assertEqual(m["peek"], "good · well (as an adverb)", where)


if __name__ == "__main__":
    unittest.main()
