"""Site-review decisions 118 (Robin, 2026-10-24): a Norwegian-only article's compound lists, as the browser shows them (headless Edge).

On a Norwegian-only page every compound in a compound list is a link to its article, and the
list's label is Norwegian whatever the `formulas` setting — the mirror's own intro, as ordbokene's
page prints it ("som etterledd i ord som", lower case, no colon; read on ordbokene.no's rendered
*krukke* and *stø* II, 2026-10-24). Until then the page drew the deck's source view: plain italics
under "used as a suffix in:". Through `browser/nbcomp118.js`, at 1280×900, under each `formulas`
choice (the default, `en`, `no`, `both`):

* *truen* (62521): its own label "i ord som", *godtruen* -> 20497, *lettruen* -> 107080, *mistruen*
  -> 38705, each link with no peek (as the page's other Norwegian-only references: these targets are
  untranslated, so no English under 119 either); *telg* (60230): "som etterledd i ord som",
  *broddtelg* -> 132637 with no peek, *ormetelg* -> 43372 (translated) with its peek (119). Until
  2026-12-17 *gambit* (18958) and *råme* (49539), and before them *krukke* (32341), *stø* II (58037)
  and *ekvipering* (12222), each overtaken by a batch;
* the same in the mini of each of *gambit* and *råme*, opened on a page that links it
  (*kongegambit* 31180 -> *gambit*, *råske* 49551 -> *råme*, whose one sense holds the list): the
  minis are cut from the target's page (decisions 80);
* a translated page unchanged (*hus*, 24627): its label English under the default, `en` and
  `both`, "som etterledd i ord som" under `no` (decisions 81), and every compound a link with its
  peek, *hundehus* -> 24530 first.

**The Norwegian-only pages are fixtures** (since 2026-12-17; `fixturepages`): the build had only
five Norwegian-only pages with a compound list left, none linked from any page, so no mini of one
could be opened from a link. This test renders *truen*, *telg*, *gambit*, *råme*, *kongegambit* and
*råske* through the build's own renderer with those articles and the compounds above withheld from
the library (each then drawn exactly as an article no batch has reached), and serves them over the
build (`ORDPAR_TEST_OVERLAY`); *hus* is the build's own page. The lists asserted are the ones these
pages showed while they were untranslated in the build.

`ORDPAR_TEST_BASE` points it at another copy (the live site before the build, snapshot
be80aae5188: failed — *krukke*'s and *stø*'s compounds plain text under "used as a suffix in:").
Under it the fixtures are not served, so the Norwegian-only pages are that copy's own. Skipped
without Edge, bun, a build or the mirror. The page HTML's side: `test_ordpar_nbcomp118.py`.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixturepages  # noqa: E402  (the Norwegian-only pages rendered for the test)

GAMBIT, RAME, HUS = 18958, 49539, 24627     # *råme* since 2026-12-15 (*ekvipering* until then)
TRUEN, TELG = 62521, 60230                  # the pages since 2026-12-17 (*gambit* and *råme* until then)
# *hus*'s English label since decisions 151 (2026-10-30; "used as a suffix in:" before the re-derive)
LABEL_NB, LABEL_EN = "som etterledd i ord som", "as a suffix in words such as:"
# page -> (its list's label, [(compound, its target, whether it carries a peek)])
NB_ONLY = {TRUEN: ("i ord som", [("godtruen", 20497, False), ("lettruen", 107080, False),
                                 ("mistruen", 38705, False)]),
           TELG: (LABEL_NB, [("broddtelg", 132637, False), ("ormetelg", 43372, True)])}
# the minis' lists, as the build drew them until 2026-12-17 (now on the fixtures)
MINI_LISTS = {GAMBIT: (LABEL_NB, [("dronninggambit", 10962, False), ("kongegambit", 31180, False)]),
              RAME: (LABEL_NB, [("jordråme", 27869, False)])}
MINIS = [(31180, GAMBIT), (49551, RAME)]
CHOICES = ("default", "en", "no", "both")
# the fixtures: the pages opened or linked from, and every article withheld from the library (each
# list's page and its untranslated compounds; *råske*, untranslated with *råme* until 2026-12-15)
FIXTURE_PAGES = (TRUEN, TELG, GAMBIT, 31180, RAME, 49551)
UNTRANSLATED = (TRUEN, 20497, 107080, 38705, TELG, 132637, GAMBIT, 10962, 31180, RAME, 27869, 49551)

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason() or fixturepages.available()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_nbcomp118: skipped —", SKIP)
        return
    # the examples are fixtures, which no batch can overtake (the docstring)
    FIXTURE = fixturepages.render(__file__, FIXTURE_PAGES, UNTRANSLATED)
    if harness.OVERLAY:
        print("test_ordpar_browser_nbcomp118: its own overlay %s, not %s" % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    RESULT.update(SITE.check("nbcomp118.js", {"pages": [TRUEN, TELG, HUS], "minis": MINIS}))


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


def expected(aid, lists=NB_ONLY):
    label, items = lists[aid]
    return [{"label": label,
             "items": [{"word": w, "href": "/bm-en/%d/" % t, "peek": pk} for w, t, pk in items]}]


@unittest.skipIf(SKIP, SKIP or "")
class NbOnlyCompounds(unittest.TestCase):

    def _where(self, choice, what):
        return "formulas=%s, %s on %s" % (choice, what, RESULT.get("base"))

    def test_a_the_pages_linked_under_the_norwegian_label(self):
        for choice in CHOICES:
            for aid in NB_ONLY:
                got = RESULT["cases"][choice]["pages"][str(aid)]
                self.assertEqual(got, expected(aid), self._where(choice, "page %d" % aid))

    @fixturepages.needs_fixture
    def test_b_the_minis_follow(self):
        for choice in CHOICES:
            for frm, to in MINIS:
                m = RESULT["cases"][choice]["minis"]["%d-%d" % (frm, to)]
                where = self._where(choice, "the mini of %d on %d: %s" % (to, frm, m))
                self.assertTrue(m["opened"], where)
                self.assertEqual(m["lists"], expected(to, MINI_LISTS), where)

    def test_c_a_translated_page_unchanged(self):
        for choice in CHOICES:
            got = RESULT["cases"][choice]["pages"][str(HUS)]
            where = self._where(choice, "page %d: %s" % (HUS, got))
            self.assertTrue(got, where)
            self.assertEqual(got[0]["label"], LABEL_NB if choice == "no" else LABEL_EN, where)
            self.assertEqual(got[0]["items"][0], {"word": "hundehus", "href": "/bm-en/24530/", "peek": True}, where)
            for lst in got:
                for it in lst["items"]:
                    self.assertTrue(it["href"] and it["peek"], where)


if __name__ == "__main__":
    unittest.main()
