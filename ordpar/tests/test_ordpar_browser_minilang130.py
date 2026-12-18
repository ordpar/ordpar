"""Site decisions 130 (2026-10-25): the mini's header carries its own language tags, loading and loaded (headless Edge).

Found by the rowgloss116 flake: `mini.js` `header()` drew the header with no `lang` of its own, so
it took whatever surrounded it. While the target's article was loading it sat in the line the link
was on, and the English gloss of a Norwegian line's link was tagged `nb`. Once the body was in it
took the mini's `lang` (the target article's), and a Norwegian headword in an English mini was
tagged `en`. Nothing on screen changed, but a screen reader reads each word in the tagged language.
The fix (Robin's go): the headword is tagged `nb` when it is the Norwegian face (the link's own
word, or the peek after a partner word's swap), and `en` only for an English word with no peek.
Every gloss is tagged `en`.

Through `browser/minilang130.js`, every request delayed 400 ms through CDP, the header read in the
click's own task (`aria-busy` set) and again once the body is in:

* *hus* (24627), *bosted* on the Norwegian line: headword `nb`, gloss " — place of residence, home"
  `en` (every piece);
* *hus*, "a place of residence" on the English line (a partner word; swapped): headword *bosted*
  `nb`, gloss `en`;
* *hus*, the same partner link with its peek removed in the page (no built page has an English link
  with no peek): headword "a place of residence" `en`, no gloss;
* *skipsur* (52907, untranslated): *ur* (II) (a bare link, its target's English glosses):
  headword `nb`, gloss " — clock · watch" `en` (both pieces);
* *viljeutsagn* (135214, untranslated): *viljen* (2) (one sense, `ordpar-nbdef`: the header the
  headword alone); *gørrvom* (136322, untranslated): *gørrsekk* (1) (no peek, its target
  untranslated): headword `nb`, no gloss.

Until 2026-12-09 the last two were *stø* II's *stø* (IV, 1) and *skorde* (I, 1): *stø* II and
*skorde* I were translated, so neither link is a Norwegian-only page's any more. Until 2026-12-15
they were *ekvipering*'s (12222) *forretning* (4) and *rosse*'s (48912) *flage* (1), and the bare
link *dreneringsrør*'s (10816) *rør* (I): *ekvipering*, *rosse*, *flage* and *dreneringsrør* were
translated, so all three links stood on translated pages, the first two with their page's own
gloss ("shop", "a blast"). Until 2026-12-17 they were *råme*'s (49539) *rå* (IV, 2) and
*sverdside*'s (58678) *spinneside* (1): *råme*, *sverdside* and *spinneside* were translated, so
both links stand on translated pages with their own glosses ("damp", "the distaff side"). *viljeutsagn*, *gørrvom* and
*gørrsekk* are among the last articles the admission order reaches, and they are checked to be
still untranslated before the browser starts (`examplepins`). *skipsur* is a fixture since
2026-12-18 (`fixturepages`): its page rendered with it withheld (no library row on 2026-12-17; the
admission order would reach it within about 4,200 admissions) and served over the build
(`ORDPAR_TEST_OVERLAY`), its link to *ur* II the library's; under `ORDPAR_TEST_BASE` the fixture
is not served. On 2026-12-09 the English line's partner
word on *hus* became "a place of residence" ("a dwelling place" until then).

The glosses are the library's of 2026-11-27. Until then *bosted*'s were "place of residence ·
dwelling place" and the English line's partner word "place of residence"; and the bare link was
*stø* II's *lene* (II), whose two glosses became one ("to lean"), so a bare link of two glosses
stands there (*skipsur*'s *ur* (II) since 2026-12-15). What is checked is the tags, not the words.

The header's headword may carry its sound icon (decisions 159, 2026-11-02): the header's text is
read without it (its hidden "Play" / "Spill av" is no word of the header), and the icon is checked
to sit beside the headword, outside its `lang` part, with its English label `en` and its Norwegian
`nb`.

`ORDPAR_TEST_BASE=https://ordpar.no` runs it against the live site (before 130's deploy it fails:
the loading reading on the gloss, `nb`, and the loaded one on the headword, `en`). Skipped without
Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examplepins  # noqa: E402  (the untranslated examples still untranslated)
import fixturepages  # noqa: E402  (skipsur's page rendered untranslated)

LATENCY = 400
# *skipsur* since 2026-12-15 (*dreneringsrør* until then), *viljeutsagn* and *gørrvom* since
# 2026-12-17 (*råme* and *sverdside* until then, *ekvipering* and *rosse* before them; see the
# docstring)
HUS, VILJEUTSAGN, GORRVOM, SKIPSUR = 24627, 135214, 136322, 52907


def _find(href, xen=None):
    """A JS expression: the first article link to `href` outside any mini; `xen` True for the
    English line's partner word, False for anything else (the Norwegian line's link)."""
    cond = "" if xen is None else (" && %sa.parentNode.classList.contains('ordpar-xen')"
                                   % ("" if xen else "!"))
    return ("[...document.querySelectorAll('a.ordbok-xword')].find(a => a.getAttribute('href') === %r"
            " && !a.closest('.ordbok-xmini')%s)" % (href, cond))


CASES = [
    {"name": "nb-line", "page": HUS, "find": _find("/bm-en/7136/", xen=False)},
    {"name": "en-partner", "page": HUS, "find": _find("/bm-en/7136/", xen=True)},
    {"name": "en-nopeek", "page": HUS, "find": _find("/bm-en/7136/", xen=True), "unpeek": True},
    {"name": "untr-bare", "page": SKIPSUR, "find": _find("/bm-en/64749/")},
    {"name": "untr-sense", "page": VILJEUTSAGN, "find": _find("/bm-en/68299/#def4")},
    {"name": "untr-nopeek", "page": GORRVOM, "find": _find("/bm-en/136320/#def2")},
]
# name -> (headword text, its lang, the header's whole text)
WANT = {
    "nb-line": ("bosted", "nb", "bosted — place of residence, home"),
    "en-partner": ("bosted", "nb", "bosted — a place of residence"),
    "en-nopeek": ("a place of residence", "en", "a place of residence"),
    "untr-bare": ("ur (II)", "nb", "ur (II) — clock · watch"),
    "untr-sense": ("viljen (2)", "nb", "viljen (2)"),
    "untr-nopeek": ("gørrsekk (1)", "nb", "gørrsekk (1)"),
}

SITE = None
FIXTURE = None
RESULT = {}
SKIP = harness.skip_reason() or fixturepages.available()


def setUpModule():
    global SITE, FIXTURE
    if SKIP:
        print("test_ordpar_browser_minilang130: skipped —", SKIP)
        return
    examplepins.untranslated(__file__, (VILJEUTSAGN, "viljeutsagn"),
                             (GORRVOM, "gørrvom"), (136320, "gørrsekk"))
    FIXTURE = fixturepages.render(__file__, [SKIPSUR], [SKIPSUR])     # skipsur, a fixture
    if harness.OVERLAY:
        print("test_ordpar_browser_minilang130: its own overlay %s, not %s" % (FIXTURE.path, harness.OVERLAY))
    harness.OVERLAY = FIXTURE.path
    SITE = harness.Site()
    RESULT.update(SITE.check("minilang130.js", dict(latency=LATENCY, cases=CASES,
                                                    shot=os.environ.get("ORDPAR_MINILANG_SHOT", ""))))


def tearDownModule():
    if SITE:
        SITE.close()
    if FIXTURE:
        FIXTURE.close()


@unittest.skipIf(SKIP, SKIP or "")
class HeaderLanguages(unittest.TestCase):

    def check(self, name):
        c = [c for c in RESULT["cases"] if c["name"] == name][0]
        where = "%s on %s (page %s)" % (name, RESULT["base"], c["page"])
        self.assertTrue(c["found"], "no link for " + where)
        hw, hw_lang, text = WANT[name]
        self.assertTrue(c["busy"]["busy"], "the first reading was not while loading: %s %r" % (where, c["busy"]))
        self.assertIsNotNone(c["loaded"], "the mini's body never came: " + where)
        wrong = []          # every wrong tag in both readings, so a failure names them all
        for when in ("busy", "loaded"):
            r = c[when]
            self.assertEqual(r["text"], text, "%s, %s" % (where, when))
            self.assertEqual(r["hw"]["text"], hw, "%s, %s" % (where, when))
            if text != hw:
                self.assertTrue(r["gloss"], "%s, %s: no gloss" % (where, when))
            if r["hw"]["lang"] != hw_lang:
                wrong.append("%s: headword %r tagged %r, not %r" % (when, hw, r["hw"]["lang"], hw_lang))
            wrong += ["%s: gloss piece %r tagged %r, not 'en'" % (when, g["t"], g["lang"])
                      for g in r["gloss"] if g["lang"] != "en"]
            # the headword's sound icon (decisions 159): beside the headword, not in its tagged
            # part, and each label in its own language
            for b in r.get("play", []):
                if b["inHw"] or b["en"] != "en" or b["nb"] != "nb":
                    wrong.append("%s: the header's icon %r (want outside the headword, labels 'en' and 'nb')"
                                 % (when, b))
        self.assertEqual(wrong, [], where)

    def test_a_norwegian_line(self):
        self.check("nb-line")

    def test_b_english_partner_swapped(self):
        self.check("en-partner")

    def test_c_english_link_without_peek(self):
        self.check("en-nopeek")

    def test_d_untranslated_bare_link(self):
        self.check("untr-bare")

    def test_e_untranslated_sense_link(self):
        self.check("untr-sense")

    def test_f_untranslated_link_without_peek(self):
        self.check("untr-nopeek")


if __name__ == "__main__":
    unittest.main()
