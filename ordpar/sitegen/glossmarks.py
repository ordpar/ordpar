# -*- coding: utf-8 -*-
"""The summary gloss's markup: qualifiers in normal weight, explanation entries plain, mentions
italic, in every place the site shows the gloss.

The summary gloss (`summary.gloss`, read through `scripts/gloss.py`) shows in the article head,
the list view's rows, the search suggestions (and the rows that reuse them: Recent, History,
Favourites, the similar headwords after a miss, a word page's rows), the hover peek of a
cross-reference and the small article's header. Each place draws it the same way:

* a qualifier's words in `<span class="ordpar-gq">`, each bracket around them in
  `<span class="ordpar-gb">` — an entry's qualifier and a synonym's own alike (a `variety`
  label included), set in normal weight by the sheet (`shell.css`) while the equivalents keep
  the weight of the line they sit in;
* an explanation entry (`expl`) whole in `<span class="ordpar-gexpl">`, normal weight, upright;
* a mention (`{meg}`) as `<em>`, its braces dropped.

The pieces come from `gloss.render_entry_parts` (THE JOIN, cut by kind), so the text is always
`gloss.render_entry`'s: the markup adds tags, never words.

Two forms of the same thing:

* **HTML** for what the build writes itself: the article head (`head_entries`, the mention
  expansion the head always used, applied piece by piece), a peek (`peek_html`) and a word
  page's row (`marked_html`).
* **Marks** for what the browser draws from the index's `snip/` files (`plain_marks`,
  `encode`, `clip`): the snippet stays the plain text it always was, and beside it a short list
  of character ranges into that text — `p` a bracketed qualifier from "(" to ")", `x` an
  explanation entry, `m` a mention's word — written as one string, ``"p9-41 x0-20 m14-17"``.
  The list view cuts the snippet (`build_index.snippet_text`) and the marks are clipped to what
  it keeps (`clip`), so a cut never breaks the markup and no tag is ever counted as a character.
  `lookup.js` `appendGlossText` draws them, as `marked_html` does here.

Pure functions; nothing here reads or writes a file. The deck's modules (`sitegen.deck`) are
imported on first use, so the index build, which only clips and draws marks, does not load them.
"""
import html
import re


def _deck():
    from . import deck
    return deck

#: The class of a piece of `gloss.render_entry_parts`, by kind; a synonym, a ", " between
#: synonyms and the space before a bracket carry none.
QUAL_CLASS = "ordpar-gq"
BRACKET_CLASS = "ordpar-gb"
EXPL_CLASS = "ordpar-gexpl"
_QUAL_KINDS = ("qual", "synqual", "qsep")

#: A mention, as the marker notation writes it (`markup.py`: `{word}`).
_MENTION = re.compile(r"\{([^{}]*)\}")


def _span(cls, inner):
    return '<span class="%s">%s</span>' % (cls, inner)


def entry_html(entry, expand):
    """One entry's HTML: each piece of `render_entry_parts` through `expand` (text -> HTML, the
    caller's mention expansion), the brackets and the qualifier words between them in their
    spans (a run of qualifiers and their ", " in one span), an explanation entry wrapped whole."""
    out, quals = [], []

    def flush():
        if quals:
            out.append(_span(QUAL_CLASS, "".join(quals)))
            del quals[:]

    for kind, text in _deck().gloss.render_entry_parts(entry):
        if kind in _QUAL_KINDS:
            quals.append(expand(text))
            continue
        flush()
        if kind in ("open", "close"):
            out.append(_span(BRACKET_CLASS, expand(text)))
        else:
            out.append(expand(text))
    flush()
    s = "".join(out)
    return _span(EXPL_CLASS, s) if _deck().gloss.is_explanation(entry) else s


def mentions_html(text):
    """`text` escaped, each `{mention}` an `<em>` without its braces (a stray brace dropped):
    `markup.expand`'s drawing of a mention, for a gloss, which holds no link."""
    out, pos = [], 0
    for m in _MENTION.finditer(text or ""):
        out.append(html.escape(text[pos:m.start()].replace("{", "").replace("}", ""), quote=False))
        out.append('<em lang="nb">%s</em>' % html.escape(m.group(1), quote=False))  # site decisions 196: a mention is Norwegian
        pos = m.end()
    out.append(html.escape((text or "")[pos:].replace("{", "").replace("}", ""), quote=False))
    return "".join(out)


def _site_block(row):
    """The row's summary block as the site reads it (`sitegloss.block`; site decisions 200: none
    for a fixed expression)."""
    from . import sitegloss
    return sitegloss.block(row)


def head_entries(row, expand):
    """The article head's gloss: one HTML string per headline entry (`entry_html`), `[]` where
    the row has none."""
    return [entry_html(e, expand) for e in _deck().gloss.headline(_site_block(row))]


def peek_html(row):
    """The row's headline entries as a peek shows them: `entry_html` with mentions in italics,
    joined by `markup.HEADLINE_SEP` as plain text (a peek fades nothing). '' where none."""
    return _deck().markup.HEADLINE_SEP.join(
        entry_html(e, mentions_html) for e in _deck().gloss.headline(_site_block(row)))


_TAG = re.compile(r"<[^>]+>")


def strip_tags(s):
    """The text of HTML `s` (tags dropped, entities left as they are)."""
    return _TAG.sub("", s or "")


# --- marks: the plain text and the ranges in it ----------------------------------------------

def _plain_piece(text):
    """`(plain, [(start, end)])`: a piece with its mentions' braces dropped, and each mention's
    word as a range in it; None where the piece holds a link marker (a gloss holds none)."""
    if "](" in text or "[" in text:
        return None
    out, spans, pos, at = [], [], 0, 0
    for m in _MENTION.finditer(text):
        before = text[pos:m.start()].replace("{", "").replace("}", "")
        out.append(before)
        at += len(before)
        spans.append((at, at + len(m.group(1))))
        out.append(m.group(1))
        at += len(m.group(1))
        pos = m.end()
    out.append(text[pos:].replace("{", "").replace("}", ""))
    return "".join(out), spans


def plain_marks(entries, plain):
    """The marks of a gloss whose headline `entries` the site shows as the plain text `plain`
    (`article.snippet`: the rendered entries joined by `markup.HEADLINE_SEP`, markers reduced to
    their words). `[(kind, start, end)]`, sorted by start (an enclosing range first): `p` a
    bracketed qualifier, "(" to ")" inclusive; `x` an explanation entry; `m` a mention's word.
    `[]` where the text the pieces give is not `plain` exactly (a link marker, a stray space):
    the row then shows the gloss as before, in one weight."""
    sep = _deck().markup.HEADLINE_SEP
    text, marks, pos = [], [], 0
    for i, e in enumerate(entries):
        if i:
            text.append(sep)
            pos += len(sep)
        start, opened = pos, None
        for kind, piece in _deck().gloss.render_entry_parts(e):
            got = _plain_piece(piece)
            if got is None:
                return []
            p, spans = got
            if kind == "open":
                opened = pos
            marks.extend(("m", pos + s, pos + t) for s, t in spans if t > s)
            text.append(p)
            pos += len(p)
            if kind == "close" and opened is not None:
                marks.append(("p", opened, pos))
                opened = None
        if _deck().gloss.is_explanation(e) and pos > start:
            marks.append(("x", start, pos))
    if "".join(text) != plain:
        return []
    return sorted(marks, key=lambda m: (m[1], -m[2]))


def encode(marks):
    """Marks as the `snip/` files carry them: ``"p9-41 x0-20"`` ('' for none)."""
    return " ".join("%s%d-%d" % m for m in marks)


def decode(s):
    out = []
    for tok in (s or "").split():
        a, _, b = tok[1:].partition("-")
        out.append((tok[0], int(a), int(b)))
    return out


def clip(marks, text, cut):
    """`marks` (a string, `encode`) for the snippet `cut` that `build_index.snippet_text` made
    of `text`: unchanged when nothing was cut, else each range clipped to the characters kept
    (the "…" after them is outside every range) and a range wholly past them dropped; '' when
    the cut changed the text before its end (its whitespace normalized), where the marks would
    no longer fall on their words."""
    if not marks:
        return ""
    if cut == text:
        return marks
    kept = cut[:-1] if cut.endswith("…") and len(text) > len(cut) - 1 else cut
    if not text.startswith(kept):
        return ""
    n = len(kept)
    return encode([(k, s, min(e, n)) for k, s, e in decode(marks) if s < n and min(e, n) > s])


def _ranges(text, marks, sep):
    """The nested ranges `marked_html` and `lookup.js` draw: the separators, then each mark
    (a `p` as its bracket, its words, its closing bracket where the text still has it)."""
    n, out = len(text), []
    if sep:
        i = text.find(sep)
        while i >= 0:
            out.append(("s", i, i + len(sep)))
            i = text.find(sep, i + len(sep))
    for k, s, e in marks:
        e = min(e, n)
        if s >= e:
            continue
        if k == "p":
            close = e - s > 1 and text[e - 1] == ")"
            out.append(("b", s, s + 1))
            if (e - 1 if close else e) > s + 1:
                out.append(("q", s + 1, e - 1 if close else e))
            if close:
                out.append(("b", e - 1, e))
        else:
            out.append((k, s, e))
    return sorted(out, key=lambda r: (r[1], -r[2]))


_OPEN = {"s": '<span class="ordpar-gsep">', "b": '<span class="%s">' % BRACKET_CLASS,
         "q": '<span class="%s">' % QUAL_CLASS, "x": '<span class="%s">' % EXPL_CLASS, "m": '<em lang="nb">'}
_CLOSE = {"m": "</em>"}


def marked_html(text, marks, sep=None):
    """The plain `text` as HTML with its `marks` (`decode`d, or a string) drawn, escaped; with
    `sep` (" · ") each separator in `<span class="ordpar-gsep">` too. A range that would cross
    the one around it is left out. The same drawing as `lookup.js` `appendGlossText`."""
    if isinstance(marks, str):
        marks = decode(marks)
    out, stack, at = [], [], 0

    def to(p):
        nonlocal at
        if p > at:
            out.append(html.escape(text[at:p], quote=False))
            at = p

    for k, s, e in _ranges(text, marks, sep):
        while stack and stack[-1][1] <= s:
            to(stack[-1][1])
            out.append(_CLOSE.get(stack.pop()[0], "</span>"))
        if stack and e > stack[-1][1]:
            continue
        to(s)
        out.append(_OPEN[k])
        stack.append((k, e))
    while stack:
        to(stack[-1][1])
        out.append(_CLOSE.get(stack.pop()[0], "</span>"))
    to(len(text))
    return "".join(out)
