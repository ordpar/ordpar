# -*- coding: utf-8 -*-
"""Site decisions 209 (Robin, 2026-12-07): inflected forms in the Norwegian search's suggestions,
drawn (headless Edge).

Through `browser/suggestforms209.js`, at 1,280 px and 390 px, light and dark, against the built site:

* *gikk*: one row, the form at the top (rule 1), its word in the TEXT colour though *gå* is
  translated, semibold, no word class; on the right "inflected form of" in the muted grey, then
  *gå* semibold in the accent (`lang="nb"`); its `data-q` the form; a rule-1 row in no group;
  *menn* the same at the top of 20 rows;
* *bare*: the form rows after the headwords in their own group, named "Inflected forms" (never
  inside the "Norwegian only" group), then the set phrases — no phrase above a form; since site
  decisions 210 no visible label and no rule (`test_ordpar_browser_suggestplain210.py`);
* *tær*: the rule-1 row's headwords *tå* and *tære* joined by " · ", each in the accent where
  translated;
* a form row pressed (*gikk*) searches the form (its "is an inflected form of" section shows), and
  History and Recent keep *gikk* (`n` 0), drawn "inflected form of gå" with *gå* semibold in the
  accent, the form in the text colour;
* the similar words after the miss *kjøppte*: the row *kjøpte*, its headword *kjøpe* semibold in the
  accent (the one style);
* under Norwegian only with the rows on Norwegian definitions (`nbrows`), *bare*'s form rows still
  "inflected form of …";
* no sideways scroll.

**New behaviour, so it fails on the build before it**: run against a build of the code before
site decisions 209 (`ORDPAR_TEST_OUT`), there are no form rows and the checks fail.
`ORDPAR_209_SHOTS=<dir>` saves the shots. Skipped without Edge, bun or a build.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser"))
import harness  # noqa: E402

RUNS = [("computer", False, False), ("computer-dark", False, True),
        ("phone", True, False), ("phone-dark", True, True)]
TYPED = ["gikk", "menn", "bare", "tær"]

SITE = None
RESULT = {}
SKIP = harness.skip_reason()


def setUpModule():
    global SITE
    if SKIP:
        print("test_ordpar_browser_suggestforms209: skipped —", SKIP)
        return
    SITE = harness.Site()
    shots = os.environ.get("ORDPAR_209_SHOTS")
    for tag, phone, dark in RUNS:
        args = dict(phone=phone, dark=dark, typed=TYPED, pick="gikk", miss="kjøppte",
                    nbrows="bare" if tag == "computer" else "")
        if shots:
            os.makedirs(shots, exist_ok=True)
            args["shots"] = {"dir": shots.replace("\\", "/"), "tag": tag}
        RESULT[tag] = SITE.check("suggestforms209.js", args, timeout=240)


def tearDownModule():
    if SITE:
        SITE.close()


def options(got):
    return [x for x in got["items"] if x["kind"] == "option"]


@unittest.skipIf(SKIP, SKIP or "")
class Dropdown209(unittest.TestCase):

    def test_a_rule_1_row_at_the_top(self):
        for tag, r in RESULT.items():
            for t in ("gikk", "menn"):
                got = r["typed"][t]
                rows = options(got)
                first = rows[0]
                where = (tag, t, first)
                self.assertTrue(got["open"], where)
                self.assertEqual(first["word"], t, where)
                self.assertTrue(first["form"], where)
                self.assertEqual(first["q"], t, where)
                self.assertEqual(first["role"], "option", where)
                self.assertEqual(first["colour"], r["text"], where)         # the text colour
                self.assertEqual(first["weight"], "600", where)
                self.assertFalse(first["pos"], where)
                self.assertTrue(first["side"].startswith("inflected form of "), where)
                self.assertEqual(first["formofColour"], r["muted"], where)
                self.assertTrue(first["heads"], where)
                for h in first["heads"]:
                    self.assertEqual((h["colour"], h["weight"], h["lang"]), (r["accent"], "600", "nb"), where)
                self.assertNotIn("forms", [x.get("group") for x in got["items"] if x["kind"] == "label"], where)
                self.assertTrue(got["scroll"], where)
            self.assertEqual(options(r["typed"]["gikk"])[0]["heads"][0]["w"], "gå", tag)
            self.assertEqual(options(r["typed"]["menn"])[0]["heads"][0]["w"], "mann", tag)
            self.assertEqual(len(options(r["typed"]["menn"])), 20, tag)

    def test_the_group_and_the_order(self):
        for tag, r in RESULT.items():
            items = r["typed"]["bare"]["items"]
            labels = [x for x in items if x["kind"] == "label"]
            forms_label = [x for x in labels if x["group"] == "forms"]
            self.assertEqual([x["text"] for x in forms_label], ["Inflected forms"], (tag, labels))
            self.assertFalse(any(x["visible"] for x in labels), (tag, labels))   # site decisions 210
            self.assertNotIn("rule", [x["kind"] for x in items], tag)
            rows = options(r["typed"]["bare"])
            form_at = [i for i, x in enumerate(rows) if x["form"]]
            phrase_at = [i for i, x in enumerate(rows) if " " in x["word"]]
            self.assertTrue(form_at and phrase_at, (tag, rows))
            self.assertLess(max(form_at), min(phrase_at), (tag, [x["word"] for x in rows]))
            for x in rows:
                if x["form"]:
                    self.assertEqual(x["group"], "forms", (tag, x))
                    self.assertEqual(x["colour"], r["text"], (tag, x))
                    self.assertEqual(x["q"], x["word"], (tag, x))
                else:
                    self.assertNotEqual(x["group"], "forms", (tag, x))

    def test_several_headwords_joined_by_a_middle_dot(self):
        for tag, r in RESULT.items():
            first = options(r["typed"]["tær"])[0]
            self.assertTrue(first["form"], (tag, first))
            self.assertEqual(sorted(h["w"] for h in first["heads"]), ["tå", "tære"], (tag, first))
            self.assertEqual(first["seps"], [" · "], (tag, first))
            self.assertIn("tå · tære", first["side"].replace("tære · tå", "tå · tære"), (tag, first))


@unittest.skipIf(SKIP, SKIP or "")
class Chosen209(unittest.TestCase):

    def test_a_form_row_searches_the_form(self):
        for tag, r in RESULT.items():
            got = r["picked"]
            self.assertEqual(got["q"], "gikk", tag)
            self.assertEqual(got["box"], "gikk", tag)
            self.assertTrue(any("gikk" in h for h in got["inflected"]), (tag, got["inflected"]))

    def test_history_and_recent_keep_it(self):
        for tag, r in RESULT.items():
            self.assertIn({"q": "gikk", "n": 0}, [{"q": e["q"], "n": e["n"]} for e in r["picked"]["history"]], tag)
            rec = [x for x in options(r["recent"]) if x["word"] == "gikk"]
            self.assertTrue(rec, (tag, r["recent"]))
            self.assertTrue(rec[0]["side"].startswith("inflected form of gå"), (tag, rec[0]))
            self.assertEqual(rec[0]["colour"], r["text"], tag)
            self.assertEqual([(h["w"], h["colour"], h["weight"]) for h in rec[0]["heads"]], [("gå", r["accent"], "600")], tag)
            hist = [x for x in r["history"] if x["word"] == "gikk"]
            self.assertTrue(hist, (tag, r["history"]))
            self.assertTrue(hist[0]["side"].startswith("inflected form of gå"), (tag, hist[0]))
            self.assertEqual((hist[0]["headColour"], hist[0]["headWeight"]), (r["accent"], "600"), tag)


@unittest.skipIf(SKIP, SKIP or "")
class OneStyle209(unittest.TestCase):

    def test_the_similar_words_form_row(self):
        for tag, r in RESULT.items():
            rows = [x for x in r["similar"] if x["word"] == "kjøpte"]
            self.assertTrue(rows, (tag, r["similar"]))
            row = rows[0]
            self.assertTrue(row["side"].startswith("inflected form of kjøpe"), (tag, row))
            self.assertEqual([(h["w"], h["colour"], h["weight"]) for h in row["heads"]],
                             [("kjøpe", r["accent"], "600")], (tag, row))

    def test_norwegian_only_rows(self):
        r = RESULT["computer"]
        rows = [x for x in options(r["nbrows"]) if x["form"]]
        self.assertTrue(rows, r["nbrows"])
        for x in rows:
            self.assertTrue(x["side"].startswith("inflected form of "), x)


if __name__ == "__main__":
    unittest.main()
