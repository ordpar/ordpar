# -*- coding: utf-8 -*-
"""Site decisions 210 (Robin, 2026-12-07): the Norwegian suggestions a plain list, a Norwegian-only
exact match with its Norwegian definition, the similar words' form row in the text colour — what can
be pinned outside a browser (the drawing: `test_ordpar_browser_suggestplain210.py`).

* **The exact match** (`shell.js` `open`, `optionSide`, `fillGlosses`): `open` tells the exact
  match as `suggestSections` does (bare-equal to the text, never a form row) and hands it to
  `optionSide`, whose one untranslated article then shows its Norwegian definition as the section's
  rows do; where its `snip/` file has no line, the held text becomes the "Norwegian only" tag
  (`tag`), never nothing. A set phrase outside the section keeps the tag.
* **A plain list** (`open`, `shell.css`): no `.ordpar-option-sep` drawn and none styled; each
  section a `role="group"` named by its label, the label visually hidden
  (`ordpar-option-label ordpar-visually-hidden`), the "Norwegian only" and the "Inflected forms"
  groups alike; the sheet no longer styles the label; `choose` no longer scrolls a label into view.
* **The similar words' form row** (`lookup.js` `formRow`): no `is-translated` on the row, so its
  form is in the text colour.
* **The Thanks line** (idea 4): no mention of a label.
* **The doc** (`lookup-index.md` § 4 (2), (3)): the sentences that described the label, the rules
  and the exact match's tag are gone, the plain list and the exact match's definition are there.

`ORDPAR_TEST_ROOT` names another copy of the repository to show these failing on the code before
the change (the branch head ff9615770). Stdlib unittest.
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ROOT = os.environ.get("ORDPAR_TEST_ROOT") or REPO
ORDPAR = os.path.join(ROOT, "ordpar")
SITE = os.path.join(ORDPAR, "site")


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class Plain210(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.js = _read(SITE, "shell.js")
        cls.open = cls.js[cls.js.index("    function open(items) {"):cls.js.index("    function pickWord(")]
        cls.side = cls.js[cls.js.index("    function optionSide("):cls.js.index("    function fillGlosses(")]
        cls.fill = cls.js[cls.js.index("    function fillGlosses("):cls.js.index("    function glossList(")]
        cls.css = _read(SITE, "shell.css")
        cls.lookup = _read(SITE, "lookup.js")

    def test_the_exact_match_shows_its_definition(self):
        self.assertIn("return !item.form && bq !== null && lookup.bare(lookup.fold(item.word)) === bq;", self.open)
        self.assertIn("optionSide(item, glosses, li, i >= sec.start && i < sec.end, exactOf(item))", self.open)
        self.assertIn("function optionSide(item, pending, row, nbsec, exact) {", self.side)
        self.assertIn("} else if ((nbsec || exact) && ids.length === 1) {", self.side)
        self.assertIn("tag: !nbsec });", self.side)

    def test_no_snippet_keeps_the_tag(self):
        self.assertIn("if (g.tag) { g.span.parentNode.replaceChild(el('span', 'ordpar-tag', "
                      "t('tag.norwegianOnly')), g.span); }", self.fill)

    def test_no_rule_no_label_seen_the_names_kept(self):
        self.assertNotIn("ordpar-option-sep", self.js)
        self.assertIn("var head = el('div', 'ordpar-option-label ordpar-visually-hidden', name);", self.open)
        self.assertIn("g.setAttribute('role', 'group');", self.open)
        self.assertIn("g.setAttribute('aria-labelledby', id);", self.open)
        self.assertIn("host = group('', 'ordpar-option-nbhead', t('tag.norwegianOnly'));", self.open)
        self.assertIn("host = group('ordpar-option-forms', 'ordpar-option-formslabel', t('suggest.forms'));", self.open)
        self.assertNotIn(".ordpar-option-sep", self.css)
        self.assertNotIn(".ordpar-option-label", self.css)
        choose = self.js[self.js.index("    function choose(i) {"):self.js.index("    var ranked = [];")]
        self.assertNotIn("ordpar-option-label", choose)

    def test_the_similar_form_row_in_the_text_colour(self):
        form_row = self.lookup[self.lookup.index("  function formRow("):self.lookup.index("  /** Wire the random-word")]
        self.assertNotIn("is-translated", form_row)

    def test_the_thanks_line_names_no_label(self):
        with open(os.path.join(ORDPAR, "reader-ideas.jsonl"), encoding="utf-8") as fh:
            ideas = [json.loads(ln) for ln in fh if ln.strip()]
        four = [i for i in ideas if i["idea"] == 4]
        self.assertEqual(len(four), 1)
        self.assertNotIn("Inflected forms", four[0]["text"])
        self.assertNotIn("label", four[0]["text"])

    def test_the_doc(self):
        doc = _read(ORDPAR, "docs", "lookup-index.md")
        for gone in ("keeps its tag at the top", "drawn under a label box", "with a thin rule above it",
                     "under the label \"Inflected forms\"", "the form itself is in the accent"):
            self.assertNotIn(gone, doc)
        self.assertIn("dropdown is a plain list**", doc)
        self.assertIn("shows its first Norwegian definition on the right too", doc)


if __name__ == "__main__":
    unittest.main()
