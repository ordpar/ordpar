# -*- coding: utf-8 -*-
"""The summary gloss as the site reads it: the one gate every site reader of `summary.gloss`
goes through.

A library row's summary gloss (`summary.gloss`, read through `scripts/gloss.py`) shows in the
article head, the meta description, the list view's rows, the suggestions, the English search's
index, a link's peek and the small article's header. A **fixed expression** (`pos_en`
"fixed expression") shows it in none of them (site decisions 200): the gloss such a row may
store belongs to the Anki deck, which keeps reading it through `scripts/gloss.py` directly. On
the site the row behaves as a fixed expression with no gloss, so every surface falls back to
what it shows for one: no gloss line under the headword, the first set-phrase box in the
suggestions, the first sense's English in the rows.

A headword found only in set phrases (`markup.only_in_set_phrases`) is not a fixed expression;
its label is decided by the readers, as before.

`block(row)` stands in for `gloss.block_of(row)` in every reader under `ordpar/`; the rest of
`scripts/gloss.py` (`headline`, `headline_rendered`, `has_gloss`) is called on what it returns,
so a gated row reads as a row with no block.
"""

#: The `pos_en` of a fixed expression, as the library stores it.
FIXED_EXPRESSION = "fixed expression"


def hides_gloss(row):
    """Whether the site treats `row` as having no summary gloss whatever it stores: a fixed
    expression (site decisions 200). False for no row."""
    return bool(row) and row.get("pos_en") == FIXED_EXPRESSION


def block(row):
    """The row's `summary` block as the site reads it: None for a fixed expression (site
    decisions 200) and for a row with no block; otherwise the stored block."""
    if hides_gloss(row):
        return None
    s = (row or {}).get("summary")
    return s if isinstance(s, dict) else None


def has_gloss(row):
    """Whether the site shows a summary gloss for `row`: a non-empty `summary.gloss` on a row
    that is not a fixed expression."""
    b = block(row)
    return bool(b and b.get("gloss"))
