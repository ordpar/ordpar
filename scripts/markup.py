#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Marker notation -> card HTML: the one place a marker becomes markup.

Stored strings (derived Norwegian, authored English) carry *semantic markers*, never
presentational HTML (``docs/schemas.md`` § Marker notation). This module expands them per
the link-rendering matrix in ``docs/rendering.md``:

    {word}                     ->  <em>word</em>              a mention, static italic
    [english](href "norsk")    ->  two-tier control, English visible (roman)
    {[norsk](href "english")}  ->  two-tier control, Norwegian visible (italic)
    [norsk](href "english")    ->  in a Norwegian string: Norwegian visible (italic)

The visible language depends on **where the string sits**: a link in authored English shows
English unless ``{…}``-wrapped; a link in derived Norwegian (``norwegian=True``) shows the
Norwegian face. Both tiers come from the marker itself — the visible word, a hover *peek* of
the counterpart language (the link's title), and, on a card, a click-opened *mini-article*
of the target's library row (``mini.render``). A mini arms the hover tier only
(``docs/library.md`` § The closure), so a link expanded inside a mini (``hover_only=True``)
never opens a further mini and never reads the target row — the peek is self-contained.

An **untitled** cross-reference, or a titled link whose target has **no library row**, is a
build error on a live card (``strict=True``); the preview renders it visibly flagged
(``strict=False``) rather than silently plain (guardrails 2/6). ``validate`` is the static
half: it rejects *all* raw tags — including ``<br>`` — plus bad hrefs, empty titles,
unbalanced or mislocated braces.
"""
import re
import html
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ordbok_gen as g  # noqa: E402  -- card control markup (g.xref / g.xref_hover)
import mini  # noqa: E402            -- the click-tier mini-article renderer
import gloss  # noqa: E402           -- the citation-gloss synonym cap (stdlib only at import)


class MarkupError(Exception):
    """A marker the renderer refuses to draw silently wrong (untitled / row-less link)."""


def is_see_also(no_segment):
    """True for a derived-Norwegian ``Se: …`` **see-also** def segment — the component
    cross-references ordbokene lists on an expression's *own* article. It is rendered when the
    expression is the main article (a standalone card, or its mini) but **dropped when the
    expression is inlined** into another article's Fixed-expressions block, where pointing back
    is circular (``docs/rendering.md`` § Fixed expressions). Keyed off the Norwegian face so the
    parallel authored English segment is dropped with it. Matches ``Sjå:`` too — ordbokene's
    own data occasionally carries the nynorsk label inside a bokmål article (med mer 103903,
    caught on card 12; Robin, 2026-07-13: embedded expressions never show see-lines)."""
    seg = (no_segment or "").lstrip()
    return seg.startswith("Se:") or seg.startswith("Sjå:")


# --- marker grammar ---------------------------------------------------------
# Expansion escapes first (html.escape(text, quote=False)); markers survive because
# [ ] ( ) { } and " are not escaped. A link is [label](href) with an optional "title".

def _link_pat(label, href, title):
    return (r"\[(?P<%s>[^\]]+)\]\((?P<%s>[^)\s\"]+)(?:\s+\"(?P<%s>[^\"]*)\")?\)"
            % (label, href, title))


_WRAPPED = r"\{" + _link_pat("wl", "wh", "wt") + r"\}"   # {[norsk](h "e")} — Norwegian visible
_BARE = _link_pat("bl", "bh", "bt")                      # [text](h "t")
_MENTION = r"\{(?P<mw>[^{}]*)\}"                          # {word} — a mention
# Ordered alternation: a brace-wrapped link must win over the bare-link and mention branches.
_TOKEN_RE = re.compile("|".join("(?:%s)" % p for p in (_WRAPPED, _BARE, _MENTION)))
# A bare link's English label with balanced, unnested, non-empty mentions inside it (standard-batch
# decisions 2, 2026-11-27): `chock- (intensifying {full})`.
_LABEL_MENTIONS_RE = re.compile(r"^[^{}]*(?:\{[^{}]+\}[^{}]*)*$")
_LABEL_MENTION = re.compile(r"\{([^{}]+)\}")


def label_html(label):
    """A bare link's (already escaped) English label as it is drawn: re-punctuated for prose
    (``prose_sep``) and each ``{mention}`` inside it in italics, as a mention is anywhere."""
    return _LABEL_MENTION.sub(r"<em>\1</em>", prose_sep(label) or "")

_HREF_RE = re.compile(r"^/nob/bm/(?P<id>\d+)(?:#def(?P<defn>\d+))?$")
_LINK_FIND = re.compile(_link_pat("l", "h", "t"))
# ANY tag is illegal — including <br> (guardrail 6). A tag is `<`, an optional `/`, then a letter:
# the literal pair `< >` in ordbokene's own text (parentestegn 44186, vinkelparentes 68539) is
# not one (standard-batch campaign 2 decisions 2, 2026-12-07).
_RAW_TAG_RE = re.compile(r"</?[A-Za-z][^>]*>")
_GLUED_BRACE_RE = re.compile(r"[^\W\d_]\{", re.UNICODE)   # letter glued to `{` — see validate()
# UTF-8 bytes read back as cp1252 — the Windows-shell transport defect (2026-09-05, the
# completion round 1: seven authored strings landed as `{hirÃ°}`, `NordmÃ¸re`, `1â€“1` and
# the whole gate accepted them; only A22 noticed, and only where a mention was involved).
# A two-byte UTF-8 sequence shows as Ã/Â + one Latin-1 char, a three-byte one (curly
# quotes, dashes, `·`) as â€ + one char. Measured over the whole library after the repair:
# zero occurrences in either language, so nothing legitimate is in the way.
_MOJIBAKE_RE = re.compile("[ÃÂ][-¿€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ]|â€")


# --- library + per-card state -----------------------------------------------
# The renderer's caller hands us the library so a click-tier mini renders from the target's
# row. Reveal ids are salted per card (set_card) so a rebuild is byte-identical and ids stay
# unique when several cards share one page (as the card gallery, `preview.py`, put them until
# article-first piece 3 retired it, 2026-12-01).

_LIBRARY = {}
_SALT = "x"
_N = 0


def set_library(rows):
    """Register the library the click tier resolves against (a list of rows or an id->row map)."""
    global _LIBRARY
    _LIBRARY = rows if isinstance(rows, dict) else {r["id"]: r for r in rows}


def set_card(salt):
    """Begin a card: reset the reveal-id counter and salt ids with whatever `salt` the caller
    hands over. `ordbok_gen.render_card` falls back to the row id; its callers passed
    `{card label}-{article index}` (`build_cards.combine`, `preview.py`, which prefixed per
    column on top) until article-first piece 3 retired both (2026-12-01). Not the card freq — that was true before multi-article cards (`rendering.md`)."""
    global _SALT, _N
    _SALT, _N = str(salt), 0


def _next_uid():
    global _N
    _N += 1
    return "%s-%d" % (_SALT, _N)


# --- expansion --------------------------------------------------------------

def expand(text, norwegian=False, hover_only=False, strict=True):
    """Expand marker notation in one string into card HTML.

    ``norwegian`` — the string is derived Norwegian, so a bare link is Norwegian-visible
    (italic). ``hover_only`` — we are inside a mini, so links arm the hover tier only (no
    click, no nested mini). ``strict`` — raise on an untitled / row-less link (a live build);
    when false, render it visibly flagged (the preview).
    """
    if not text:
        return text or ""
    esc = html.escape(text, quote=False)

    def sub(m):
        if m.group("wl") is not None:
            return _render_link(m.group("wl"), m.group("wh"), m.group("wt"),
                                norwegian_visible=True, hover_only=hover_only, strict=strict)
        if m.group("bl") is not None:
            return _render_link(m.group("bl"), m.group("bh"), m.group("bt"),
                                norwegian_visible=norwegian, hover_only=hover_only, strict=strict)
        return "<em>%s</em>" % m.group("mw")

    return _TOKEN_RE.sub(sub, esc)


def _render_link(label, href, title, norwegian_visible, hover_only, strict):
    """One cross-reference. The English side is always the visible word when English is
    visible, the title otherwise — that is the mini-article's gloss."""
    hm = _HREF_RE.match(href)
    if hm is None:
        return _fail("bad cross-reference href %r" % href, label, strict)
    if not title:
        return _fail("untitled cross-reference [%s](%s)" % (label, href), label, strict)
    if norwegian_visible:
        visible_html, peek, gloss = "<em>%s</em>" % label, title, title
    else:
        # a mention inside the English label is drawn in italics, here and in the mini's header
        visible_html, peek = label_html(label), title
        gloss = _LABEL_MENTION.sub(r"<em>\1</em>", label)
    if hover_only:
        # Depth-two: no nested mini (the closure stops here), but the word links straight to
        # ordbokene — to the cited subsense when the href carries a #defN.
        return g.xref_hover(visible_html, peek, g.BASE + href)
    row = _LIBRARY.get(int(hm.group("id")))
    if row is None:
        if strict:
            raise MarkupError("cross-reference to %s has no library row" % href)
        return g.xref(_next_uid(), visible_html, peek, mini.placeholder(href, gloss))
    defn = int(hm.group("defn")) if hm.group("defn") else None
    # The mini's own strings expand hover-only (depth one); strict flows in so a live build
    # still refuses an untitled link buried in a mini. The target row's reference pairs are
    # completed first (minis render authored English — same injection as the card body).
    xe = lambda t, norwegian=False: expand(t, norwegian=norwegian, hover_only=True, strict=strict)
    mini_html = mini.render(pair_view(row, "en"), gloss=gloss, defn=defn, xexpand=xe,
                            expr_rows=[pair_view(_LIBRARY[i], "en")
                                       for i in row.get("exprs", []) if i in _LIBRARY])
    return g.xref(_next_uid(), visible_html, peek, mini_html)


def _fail(msg, label, strict):
    if strict:
        raise MarkupError(msg)
    return '<span class="ordbok-flag" title="%s">%s</span>' % (html.escape(msg, quote=True), label)


# --- markdown (the gallery's copy button) -----------------------------------
# A second, much smaller target for the same grammar: plain Markdown, for pasting an article
# out of the card gallery into a document or a chat (`preview.py`, Robin 2026-09-16; the gallery
# was retired in article-first piece 3, 2026-12-01, and this has no production caller). It is
# the HTML expansion minus the two tiers — a link keeps all three of its parts (visible text,
# the real ordbokene.no URL, the counterpart language as the hover title), and a mention keeps
# its italics — so nothing the card shows is lost, only the controls that need a browser.
# Emphasis is written with `_`, never `*`, so a link or a mention nests cleanly inside the
# `*…*` an example's Norwegian face is wrapped in.

def _md_link(label, href, title, norwegian_visible):
    """One cross-reference as a Markdown link. Visible side per the matrix: the English label
    (re-punctuated by ``prose_sep``, as on the card) with the Norwegian face in the title, or
    the Norwegian face in italics with the English gloss in the title. Serves `to_markdown`
    alone, which has no production caller since article-first piece 3."""
    if _HREF_RE.match(href or "") is None:
        return label
    body = '[%s](%s%s)' % (label if norwegian_visible
                           else _LABEL_MENTION.sub(r"_\1_", prose_sep(label)),
                           g.BASE + href, ' "%s"' % title if title else "")
    return "_%s_" % body if norwegian_visible else body


def to_markdown(text, norwegian=False):
    """Expand marker notation in one string into **Markdown** instead of card HTML.

    ``norwegian`` — as in ``expand``: the string is derived Norwegian, so a bare link is
    Norwegian-visible. Unlike ``expand`` this is never strict: an untitled or unresolvable
    link degrades to plain text rather than raising, because the copy button must produce
    something for any card the gallery can draw, flagged ones included.

    Has no production caller since article-first piece 3 (2026-12-01) retired `preview.py`;
    kept with the drawing code, which the site and the deck still use (`tests/test_markup.py`
    calls it)."""
    if not text:
        return text or ""

    def sub(m):
        if m.group("wl") is not None:
            return _md_link(m.group("wl"), m.group("wh"), m.group("wt"), True)
        if m.group("bl") is not None:
            return _md_link(m.group("bl"), m.group("bh"), m.group("bt"), norwegian)
        return "_%s_" % m.group("mw")

    return _TOKEN_RE.sub(sub, text)


# --- reference pairs (render-time title completion) --------------------------
# Every cross-reference is one pair: a mechanical Norwegian face + one authored English
# gloss (docs/proposals/reference-pairs.md, Robin 2026-07-18). Whichever member a string
# stores visibly, the *other* is injected as the link's title at render time, so nothing
# is stored twice: an authored-English bare link gets the same-unit derived-Norwegian
# face as its hover; a derived-Norwegian definition/etymology link gets the citer's
# gloss (the preview's source column). Stored titles always win — they are the fallback
# tier (an ``ex-en`` link whose href has no face in its own example) and the authored
# gloss on wrapped links.

def inject_pair_titles(text, titles):
    """``text`` with each **untitled bare** link's pair counterpart injected as its title
    (``titles``: href → counterpart). Wrapped links and titled links pass through — a
    wrapped link's title is its authored gloss, and an untitled wrapped link is a
    notation error the validator owns, never silently papered over."""
    if not text or not titles:
        return text

    def sub(m):
        if m.group("bl") is not None and m.group("bt") is None:
            t = titles.get(m.group("bh"))
            if t:
                return '[%s](%s "%s")' % (m.group("bl"), m.group("bh"), t)
        return m.group(0)

    return _TOKEN_RE.sub(sub, text)


def _pair_faces(segs):
    """href → Norwegian face: each bare link's display text in derived-Norwegian ``segs``
    (first occurrence wins; the library has no unit citing one href under two faces)."""
    m = {}
    for seg in segs or []:
        for mo in _TOKEN_RE.finditer(seg or ""):
            if mo.group("bl") is not None:
                m.setdefault(mo.group("bh"), mo.group("bl"))
    return m


def _pair_glosses(segs):
    """href → citer's English gloss in authored-English ``segs``: a bare link's visible
    label, a wrapped link's title — the visible-language rule, same extraction as
    ``citations``."""
    m = {}
    for seg in segs or []:
        for mo in _TOKEN_RE.finditer(seg or ""):
            if mo.group("wl") is not None and mo.group("wt"):
                m.setdefault(mo.group("wh"), mo.group("wt"))
            elif mo.group("bl") is not None:
                m.setdefault(mo.group("bh"), mo.group("bl"))
    return m


HEADLINE_SEP = " · "   # separates whole headline glosses; commas separate within one
PROSE_SEP = "; "       # the same boundary, rendered where English is the VISIBLE side


def prose_sep(gloss):
    """A stored gloss re-punctuated for **running English prose** (Robin, 2026-07-28).

    One boundary, two idiomatic renderings. `·` reads well as a compact list — in a hover
    popup, in the summary browser, in a joined headline set — and badly inside a definition
    line, which is running lexicographic prose where `;` is the norm. The stored form is `·`
    (it must match what `headline_gloss` joins, so a stored gloss and an injected headline set
    are one shape); this is the one-way swap applied at render time, and only where English is
    the visible side. A hover title keeps `·`.

    Scoped to a link's visible **label**, never to the surrounding prose: `;` is ordinary
    punctuation in an example translation or a summary note ("the ship left Rio on 15 Oct.;
    since then no one has seen her") and must survive untouched.
    """
    return gloss.replace(HEADLINE_SEP, PROSE_SEP) if gloss else gloss


# --- the set-phrase label (decisions 82, Robin 2026-11-12; principles.md § B.4) ---------------
# A headword with NO senses of its own and at least one fixed expression carries no summary
# gloss: where its gloss would show on a hover, this label stands. It is the renderer's, stored
# nowhere and never authored (advisory 38 refuses it in an authored title). The wording is
# Robin's ruling of 2026-11-12, the words of the section header the reader sees on both products.
SET_PHRASE_LABEL = "only in set phrases"


def only_in_set_phrases(row):
    """The one predicate for "this row has no senses, only expressions" (decisions 82): a
    library row with no ``senses`` and at least one ``exprs`` id. ``False`` for no row, and for
    a row with neither senses nor expressions (§ B.3: its authored title stands)."""
    return bool(row) and not row.get("senses") and bool(row.get("exprs"))


def cited_as_article(row):
    """The one predicate for "a citation of this row that names no sense is judged against the
    article, never against a summary gloss" (decisions 123 and 127 question 4, Robin,
    2026-11-17/18; `principles.md` § E.4): a **fixed expression** (``pos_en == "fixed
    expression"``). An expression carries no summary gloss of the dictionary's (§ B.4); a gloss
    one happens to hold is the deck's and plays no part. So such a target is never
    "summarised" for a citation: its bare link's hover shows the link's own gloss
    (`headline_gloss` answers ``None``), and the citation check assesses the link under plain
    A8 against every sense (`check_library._citation_summary_hay`, which every tier decision
    asks). ``False`` for no row. `row_headline` (an article's own header) does not ask it."""
    return bool(row) and row.get("pos_en") == "fixed expression"


def headline_gloss(href):
    """The target's **curated summary headline set**, joined for a Norwegian-visible hover —
    or ``None`` when the rule doesn't apply (Robin, 2026-07-22).

    **The set-phrase label first** (decisions 82, 2026-11-12): a bare href whose target row has
    no senses and at least one expression (``only_in_set_phrases``) returns
    ``SET_PHRASE_LABEL``, **whatever gloss the row still stores** — the stored glosses of those
    rows come out in another piece, and the renderer does not wait for it.

    A **bare** href cites the whole word, so the honest hover is the whole curated set
    (``a · b``), not one gloss picked out of it — the same reasoning guardrail 8 already
    applies when it judges a bare citation against the headline. A **``#defN``** href is
    sense-governed and gets nothing here: its gloss is the citing sense's own nuance
    (``finne (IV, 1)`` → "to come across"), which a whole-word headline would drown.
    Targets with no ``summary`` (every mini — guardrail 19 requires a block only on the taken
    lemma articles, and no expression article is owed one, brief-revisions decisions 28,
    2026-11-30; until then on articles composed onto a live card) also return ``None``,
    keeping the authored gloss as the
    fallback. Two-level separation: ``·`` between headline glosses, commas inside one
    (``who, which, that · as · like``).

    **A fixed expression gets nothing here either** (decisions 123 and 127 question 4,
    2026-11-18; `cited_as_article`): whether or not it holds a gloss, the hover on a bare link
    to one shows the link's own authored gloss, so the citation check sees the link and judges
    it against the article. Until then the hover showed the expression's headline where it had
    one (7 links on 2026-11-18)."""
    hm = _HREF_RE.match(href or "")
    if not hm or hm.group("defn"):
        return None
    row = _LIBRARY.get(int(hm.group("id")))
    if only_in_set_phrases(row):
        return SET_PHRASE_LABEL
    if cited_as_article(row):
        return None
    # Through the accessor (`scripts/gloss.py`; decisions 42 gave the join to P4d, built at
    # P2b where the shape is known): the HEADLINE entries only — every entry on a legacy
    # block, verbatim — joined with HEADLINE_SEP. Lazy import: gloss imports this module lazily.
    import gloss as sgloss
    return sgloss.headline_text(sgloss.block_of(row), HEADLINE_SEP)


def row_headline(row, sep=HEADLINE_SEP):
    """`headline_gloss`'s ROW-LEVEL counterpart, for a tool that prints an article's header
    (decisions 82; P6b, 2026-11-13): ``SET_PHRASE_LABEL`` for a set-phrase-only row
    (`only_in_set_phrases`), whatever gloss it still stores; otherwise the row's headline
    entries joined with ``sep`` — ``None`` when the row has no gloss (no block, or a block
    without one)."""
    if only_in_set_phrases(row):
        return SET_PHRASE_LABEL
    import gloss as sgloss  # lazy, as above
    return sgloss.headline_text(sgloss.block_of(row), sep)


# --- the collapse and the source's own connective (decisions 37, 62, 121) ----------------------
# A collapse mention was the project's own device (principles.md § E.2): `the devil – see
# {fanden (I)} and {fan (II)}`, the shared gloss printed once and the same-glossed references
# named after it. It was retired on 2026-11-17 (decisions 121): no collapse is written any more,
# and `collapse_start` now serves the refusal of a new one and advisory 40's report of a stored
# one. Ordbokene's own see-also and compare lines render the same English ("see" for
# `se`, "compare" for `jamfør`/`jf.`), so the English cannot tell the two apart: **the Norwegian
# side decides** — a collapse is a see/compare segment whose parallel Norwegian segment carries
# no connective. The one definition of that connective test; `flags.py` imports it for
# the A16 involvement check (moved here at step 7 P4d, 2026-11-12, so a
# renderer need not import the flag tool). It is run over the raw Norwegian segment, link
# markers included, exactly as `flags` always ran it.
SOURCE_CONNECTIVE = re.compile(r"\b(jamfør|jamfor|jf\.?|se)\b", re.IGNORECASE)

# Where a segment's collapse mentions begin: the connector opening the segment (the whole-segment
# collapse, `see {X} and {Y}`) or following a dash (`gloss – see {X}`). Both connectors are
# recognised: "see" since decisions 62 (2026-10-18), "compare" on rows authored before it, until
# the conformance (`evidence/step7/collapse-see/` in the lexicographical-principles session) runs.
_COLLAPSE_START = re.compile(r"(?:^\s*|\s[–—]\s+)(?:see|compare)\s+(?=\{)", re.IGNORECASE)


def collapse_start(en_seg, no_seg=None):
    """The offset in an authored-English segment where its **collapse mentions** begin, or
    ``None`` when it carries no collapse. ``no_seg`` is the index-paired derived-Norwegian
    segment: one carrying a connective (``SOURCE_CONNECTIVE``) makes the segment ordbokene's
    own see-also or compare line, never a collapse. With **no Norwegian side** (``None``: an
    unpaired unit, or a caller that has none) the English shape alone decides."""
    m = _COLLAPSE_START.search(en_seg or "")
    if m is None:
        return None
    if no_seg is not None and SOURCE_CONNECTIVE.search(no_seg):
        return None
    return m.start()


# --- the target's paradigm: is a Norwegian face inflected? (decisions 15 (d); § D.3) --------
# The method is the inflected-citations measurement's, copied rather than imported (it lives
# under `docs/sessions/2026-09-14-lexicographical-principles/evidence/inflected-citations/
# measure.py`, `paradigm_tagsets` / `lemma_forms` / `classify_face`): the KIND of a face is read
# from ordbokene's own paradigm in the pinned capture, never guessed from an ending (Robin's
# ruling of 2026-09-19: no heuristic should have been needed). Key path in `sources/articles/{id}.json`:
#   lemmas[].lemma                                  the lemma, `[a|b]` alternation as `a/b`
#   lemmas[].paradigm_info[].inflection[].word_form every form of every paradigm
# A face (its baked `(homograph, sense)` suffix stripped) that equals a lemma form — exactly,
# case-insensitively, or after deleting `-`, `'`, `’` — is CITATION FORM. Otherwise a face that
# matches any paradigm form, case-insensitively (NFC), is INFLECTED: any non-lemma reading is
# enough, so the 113 faces ordbokene tags ambiguously (`Pos Plur | Pos Def Sing`) count. A face
# in no paradigm form (a genitive, a phrase face, a source defect) is treated as citation form
# and listed in `NOT_IN_PARADIGM`. Built once per target per process, beside `_LIBRARY`.
SOURCES_DIR = os.path.join(ROOT_DIR, "sources", "articles")
_FACE_SUFFIX_RE = re.compile(r"\s\((?:[IVXLC]+(?:,\s*\d+)?|\d+)\)$")
_ALT_RE = re.compile(r"\[([^\[\]]*)\]")
_PARADIGM = {}           # target id -> (lemma keys, paradigm keys)
NOT_IN_PARADIGM = set()  # (href, face) seen in no paradigm form — treated as citation form

FACE_CITATION, FACE_INFLECTED, FACE_NOT_IN_PARADIGM = "citation", "inflected", "not in paradigm"


def _nfc(s):
    import unicodedata
    return unicodedata.normalize("NFC", s or "")


def _depunct(s):
    return s.replace("-", "").replace("'", "").replace("’", "")


def _expand_forms(form):
    """A lemma form and its `/`-alternations expanded per token (`valse over/ned` -> `valse
    over`, `valse ned`), as the measurement's ``lemma_forms``."""
    form = _nfc(form)
    if not form:
        return []
    out = [form]
    toks = form.split(" ")
    if any("/" in t for t in toks):
        variants = [""]
        for t in toks:
            alts = t.split("/") if "/" in t else [t]
            variants = [(v + " " + a).strip() for v in variants for a in alts]
        out.extend(variants)
    return out


def _paradigm(tid):
    """``(lemma keys, paradigm keys)`` for target ``tid`` — both casefolded NFC sets, the
    lemma keys also with punctuation deleted. Lemma forms come from the library row and the
    capture together; the paradigm from the capture alone. A target with no capture has an
    empty paradigm, so every non-lemma face of it is "not in paradigm"."""
    got = _PARADIGM.get(tid)
    if got is not None:
        return got
    import json
    forms = []
    row = _LIBRARY.get(tid)
    for lem in (row or {}).get("lemmas") or []:
        forms += _expand_forms(lem.get("form") or "")
    cap = None
    try:
        with open(os.path.join(SOURCES_DIR, "%d.json" % tid), encoding="utf-8") as fh:
            cap = json.load(fh)
    except (OSError, ValueError):
        cap = None
    para = set()
    for lem in (cap or {}).get("lemmas") or []:
        text = _ALT_RE.sub(lambda m: m.group(1).replace("|", "/"), lem.get("lemma") or "")
        forms += _expand_forms(text)
        for pi in lem.get("paradigm_info") or []:
            for inf in pi.get("inflection") or []:
                if inf.get("word_form"):
                    para.add(_nfc(inf["word_form"]).casefold())
    lemma_keys = {f.casefold() for f in forms} | {_depunct(f).casefold() for f in forms}
    _PARADIGM[tid] = (lemma_keys, para)
    return _PARADIGM[tid]


def face_kind(href, face):
    """``FACE_CITATION``, ``FACE_INFLECTED`` or ``FACE_NOT_IN_PARADIGM`` for a Norwegian
    ``face`` citing ``href``, read from the target's paradigm (above). A malformed href is
    citation form; a face in no paradigm form is recorded in ``NOT_IN_PARADIGM``."""
    hm = _HREF_RE.match(href or "")
    if hm is None:
        return FACE_CITATION
    bare = _FACE_SUFFIX_RE.sub("", _nfc(face)).strip()
    lemma_keys, para = _paradigm(int(hm.group("id")))
    if bare.casefold() in lemma_keys or _depunct(bare).casefold() in lemma_keys:
        return FACE_CITATION
    if bare.casefold() in para:
        return FACE_INFLECTED
    NOT_IN_PARADIGM.add((href, face))
    return FACE_NOT_IN_PARADIGM


def is_inflected_face(href, face):
    """True when the face takes a non-lemma form of the target's paradigm (§ D.3)."""
    return face_kind(href, face) == FACE_INFLECTED


def _inject_headlines(text, wrapped=False, bare=False):
    """``text`` with the **Norwegian-visible** links' hover titles replaced by the target's
    headline set (``headline_gloss``; the set-phrase label on a target with only expressions).
    ``wrapped``: ``{[face](h "gloss")}`` in authored English (see-also, etymon, mention).
    ``bare``: a titled bare link in derived-Norwegian example text. A target with no headline
    keeps its authored title.

    **One exception, where the pair's authored title stands** — a rendering rule must not
    undo the reference pair (principles.md § D.3): an **inflected face** (decisions 15 (d),
    2026-09-19): a plural or definite face under a singular headline (`skater`,
    `apostelhester`) would lose the one thing the pair was authored to carry. Read from the
    target's paradigm (``face_kind``); both kinds of link. A second exception, a collapse
    mention's title (decisions 37, 2026-09-24), went with the collapse on 2026-11-17
    (decisions 121): a wrapped link after `see` takes the headline like any other."""
    if not text:
        return text

    def sub(m):
        hl = _injected_title(m, wrapped, bare)
        if hl is None:
            return m.group(0)
        if m.group("wl") is not None:
            return '{[%s](%s "%s")}' % (m.group("wl"), m.group("wh"), hl)
        return '[%s](%s "%s")' % (m.group("bl"), m.group("bh"), hl)

    return _TOKEN_RE.sub(sub, text)


def _injected_title(m, wrapped, bare):
    """The renderer's decision for ONE marker token (``m``, a `_TOKEN_RE` match): the headline
    set — or the set-phrase label — that replaces its title, or ``None`` where the stored title
    is what the reader sees. `_inject_headlines` and
    `headline_decisions` both ask it, so the reviewer's view and advisory 8's skip follow the
    page itself (step 7's close, 2026-11-14; until then each kept its own copy)."""
    if wrapped and m.group("wl") is not None:
        face, href = m.group("wl"), m.group("wh")
    elif bare and m.group("bl") is not None and m.group("bt") is not None:
        face, href = m.group("bl"), m.group("bh")
    else:
        return None
    hl = headline_gloss(href)
    if not hl:
        return None
    if is_inflected_face(href, face):
        return None                      # an inflected face keeps the pair's authored gloss
    return hl


def headline_decisions(text, wrapped=False, bare=False):
    """``[(match, headline | None), …]`` — every marker token of ``text`` with the renderer's
    decision on it (`_injected_title`): the headline set or label the reader's hover shows in
    place of the stored title, or ``None`` where the stored title stands (an English-visible
    link, a mention, a target without a headline, an inflected face).
    Arguments as `_inject_headlines`. The one predicate for "does the page hide this stored
    title?" — advisory 8 skips exactly where it answers a headline (`citations_hidden`), and
    the article reviewer marks exactly those (`review_articles._shown`)."""
    if not text:
        return []
    return [(m, _injected_title(m, wrapped, bare)) for m in _TOKEN_RE.finditer(text)]


def pair_view(row, side="en"):
    """A render-ready **copy** of ``row`` with every reference pair completed for ``side``.

    ``side='en'`` (card, mini): authored-English bare links get the same-unit derived-
    Norwegian face as hover title; an example's English gets faces from its own example
    Norwegian (self-contained — examples are parity-excluded, so a stored title is the
    fallback when no face exists there). ``side='no'`` (the preview's source column):
    derived-Norwegian definition/etymology links get the citer's gloss from the parallel
    authored English (Robin, 2026-07-18 — the hover then shows what the deck actually
    renders); example-Norwegian links keep their stored authored titles. The input row is
    never mutated — library rows are shared across a build."""
    import copy
    r = copy.deepcopy(row)

    def fix_unit(unit):
        no, en = unit.get("no") or [], unit.get("en")
        if side == "en":
            if en:
                fm = _pair_faces(no)
                unit["en"] = [_inject_headlines(inject_pair_titles(s, fm), wrapped=True)
                              for s in en]
            # example Norwegian is deck-visible on the card: its authored titles are
            # Norwegian-visible hovers, so they take the headline treatment too.
            for pair in unit.get("ex") or []:
                pair[0] = _inject_headlines(pair[0], bare=True)
            for blk in unit.get("comp") or []:
                for it in blk.get("items") or []:
                    hl = headline_gloss(it.get("href"))
                    if hl:
                        it["en"] = hl
        else:
            gm = _pair_glosses(en) if en else {}
            unit["no"] = [inject_pair_titles(s, gm) for s in no]
        for pair in unit.get("ex") or []:
            if side == "en" and pair[1]:
                pair[1] = inject_pair_titles(pair[1], _pair_faces([pair[0]]))

    ety = r.get("etymology")
    if ety:
        fix_unit(ety)  # same no/en shape as a sense; carries no ex
    for s in r.get("senses") or []:
        fix_unit(s)
        for u in s.get("subs") or []:
            fix_unit(u)
    return r


# --- introspection (for guardrails + reach analysis) ------------------------

def links(text):
    """Every ``[label](href "title")`` marker as ``(label, href, title|None)`` triples."""
    return [(m.group("l"), m.group("h"), m.group("t")) for m in _LINK_FIND.finditer(text or "")]


def hrefs(text):
    """Just the hrefs cited in a string."""
    return [h for _l, h, _t in links(text)]


def visible_prose(text):
    """The string minus every link marker, whole — the prose standing OUTSIDE any link face.

    The A16 unlock's single-ref containment test used this until 2026-08-27 and now uses
    `visible_faces`: deleting labels made the unlock search a surface the DETECTOR does not
    see, so a gloss contained in a sibling link's label ("river" inside "a river bed",
    `elvedrag` def 2) fired A16 on a gloss the unlock could not open, and the collapse's
    cold re-author was served the collapse back as settled (batch 4639-4927 entry 4)."""
    return _LINK_FIND.sub(" ", text or "")


def visible_faces(text, skip_href=None):
    """The string with each link marker reduced to its shown LABEL — the whole visible
    surface, links included; only hrefs and titles drop (contrast `visible_prose`, which
    deletes faces entirely). ``skip_href`` blanks that target's links instead, so a caller
    testing whether a link's own gloss stands elsewhere on the surface never matches the
    link against itself.

    This is the surface the A16 detector quantifies over (its `_visible` reduces links to
    their shown word), and since 2026-08-27 the surface the unlock's containment test
    searches too — the invariant being that A16 never fires on a surface the unlock cannot
    open (Robin, via the Fable review of batch 4639-4927 entry 4)."""
    def _face(m):
        return " " if (skip_href is not None and m.group("h") == skip_href) else m.group("l")
    return _LINK_FIND.sub(_face, text or "")


def citations(text, norwegian=False):
    """``(id, defn, english_gloss)`` per cross-reference, the English side chosen by the
    visible-language rule (so attestation/divergence compare the *English* gloss): a bare link
    in English prose is English-visible → gloss = label; a ``{…}``-wrapped link, or any link in
    a Norwegian string (``norwegian=True``), is Norwegian-visible → gloss = title."""
    out = []
    for m in _TOKEN_RE.finditer(text or ""):
        if m.group("wl") is not None:
            href, gloss = m.group("wh"), m.group("wt")
        elif m.group("bl") is not None:
            href = m.group("bh")
            gloss = m.group("bt") if norwegian else m.group("bl")
        else:
            continue
        hm = _HREF_RE.match(href)
        if hm:
            out.append((int(hm.group("id")),
                        int(hm.group("defn")) if hm.group("defn") else None, gloss))
    return out


def citations_faced(text, norwegian=False):
    """``citations`` plus the pair's **facing**: ``(id, defn, gloss, norwegian_visible)``.

    ``norwegian_visible`` is True when the reader sees the Norwegian and the *gloss* lives in
    the hover — a ``{…}``-wrapped link, or any link inside a Norwegian string. Advisory 8 uses
    it to skip the class whose hover is now derived from the target's headline at render time
    (``headline_gloss``), where the stored gloss is no longer what the deck shows."""
    for m in _TOKEN_RE.finditer(text or ""):
        c = _faced(m, norwegian)
        if c is not None:
            yield c


def _faced(m, norwegian):
    """One token's ``(id, defn, gloss, norwegian_visible)``, or ``None`` (a mention, a bad
    href) — `citations_faced`'s reading, shared with `citations_hidden`."""
    if m.group("wl") is not None:
        href, gloss, no_vis = m.group("wh"), m.group("wt"), True
    elif m.group("bl") is not None:
        href = m.group("bh")
        gloss = m.group("bt") if norwegian else m.group("bl")
        no_vis = norwegian
    else:
        return None
    hm = _HREF_RE.match(href)
    if not hm:
        return None
    return (int(hm.group("id")), int(hm.group("defn")) if hm.group("defn") else None, gloss,
            no_vis)


def citations_hidden(text, norwegian=False, injected=True):
    """``citations_faced`` plus a fifth field: True where the page HIDES the stored gloss behind
    the target's headline set or the set-phrase label (`headline_decisions`, the renderer's own
    test). ``norwegian`` picks the renderer's call as `pair_view` makes it: an English segment
    is injected ``wrapped``, a Norwegian example
    ``bare``. ``injected=False`` for a string the renderer never injects (an added example's
    Norwegian, which `pair_view` does not touch): nothing in it is hidden. Advisory 8's skip
    reads this (step 7's close, 2026-11-14; decisions 95)."""
    if injected:
        decided = headline_decisions(text, wrapped=not norwegian, bare=norwegian)
    else:
        decided = [(m, None) for m in _TOKEN_RE.finditer(text or "")]
    for m, hl in decided:
        c = _faced(m, norwegian)
        if c is not None:
            yield c + (hl is not None,)


def validate(text, where="", require_titles=False, authoring=False):
    """Static notation problems in a stored string (guardrail 6). Empty list == clean.

    ``require_titles`` (pass for **authored-English** strings): every **wrapped**
    (Norwegian-visible) cross-reference must carry a title — its title *is* the authored
    English gloss, the pair's only home. A **bare** link's title is no longer required
    (reference pairs, Robin 2026-07-18): its gloss is the visible label, and the Norwegian
    face is injected at render time (``pair_view``); a *stored* bare-link title is either
    the fallback tier (an ``ex-en`` link with no derivable face) or a leftover the
    unit-level pair check in ``check_library`` flags. Off by default because a
    *derived-Norwegian* link's title (example text) is authored lazily (absent until the
    row is reached — guardrail 2 owns that, reachability-scoped).

    ``authoring`` (with ``require_titles``; since 2026-11-12, decisions 76): also refuse a `·`
    in a bare link's visible label — an English-visible gloss shows ONE sense. Opt-in, for the
    path that writes authored English, never the gate: 44 stored labels carry a span until
    they are re-assessed (`evidence/step7/spans-to-reopen.txt` in the lexicographical-
    principles session), and guardrail 6 over them would turn the gate red. A title (the
    hover, its Norwegian visible) is exempt.

    ``authoring`` also refuses a CITATION gloss carrying more than `gloss.MAX_SYNONYMS` (two)
    synonyms in one sense (brief-revisions decisions 5, Robin 2026-11-27;
    `gloss.citation_over_cap`, which holds the count and the `SYNONYM_CAP_EXEMPT` exemption):
    a bare link's visible label (with ``require_titles``, as the span), and any link's title,
    with or without ``require_titles`` (a title is authored English wherever it is stored,
    an example-text link's included). Authoring only, for the same reason as the span: stored
    glosses over the cap stay legal for the gate."""
    problems = []
    if not text:
        return problems
    for tag in _RAW_TAG_RE.findall(text):
        problems.append("%s: raw HTML %r — markers only, no tags (not even <br>)" % (where, tag))
    if text.count("{") != text.count("}"):
        problems.append("%s: unbalanced {} (%d open, %d close)"
                        % (where, text.count("{"), text.count("}")))
    # A letter glued to `{` is a missing word space, not notation (Robin, 2026-08-24 — the
    # `OldNorse{ǿrr}` incident: a hand repair whose one-liner stripped every space landed a
    # well-formed marker the whole gate accepted, and only the hand-author auto-flag caught
    # it). Measured over the entire library — every field, both languages — the shape occurs
    # ZERO times, so there are no false positives to weigh; anything this fires on is a
    # defect at write time instead of a spawn pair later.
    for m in _GLUED_BRACE_RE.finditer(text):
        problems.append("%s: %r — a letter glued to '{' (missing word space?)"
                        % (where, text[max(0, m.start() - 20):m.end() + 10]))
    for m in _MOJIBAKE_RE.finditer(text):
        problems.append("%s: %r — mojibake (UTF-8 read as cp1252); re-enter the text as "
                        "UTF-8" % (where, text[max(0, m.start() - 20):m.end() + 10]))
    for m in _TOKEN_RE.finditer(text):
        if m.group("mw") is not None:
            continue
        wrapped = m.group("wl") is not None
        label = m.group("wl") if wrapped else m.group("bl")
        href = m.group("wh") if wrapped else m.group("bh")
        title = m.group("wt") if wrapped else m.group("bt")
        if not _HREF_RE.match(href):
            problems.append("%s: href %r not /nob/bm/{id}[#def{N}]" % (where, href))
        if title == "":
            problems.append("%s: empty title on [%s](%s)" % (where, label, href))
        elif title is None and require_titles and wrapped:
            problems.append("%s: untitled wrapped link {[%s](%s)} — the English gloss "
                            "title is mandatory on a Norwegian-visible link" % (where, label, href))
        # Braces go OUTSIDE a link (`{[som](…)}`, never `[{som}](…)`). One exception (Robin,
        # 2026-11-27, standard-batch decisions 2): a BARE link's English label may carry a
        # Norwegian mention inside it, `[chock- (intensifying {full})](…)`, drawn in italics
        # like any mention — a headline entry whose qualifier holds a mention can then be the
        # link's gloss. The label may not open with one (that is the misplaced-brace form, and
        # the site tells a Norwegian-visible link by its leading `<em>`), and a wrapped link's
        # label is Norwegian, so no mention goes inside it.
        if "{" in label or "}" in label:
            if wrapped or label.lstrip().startswith("{") or not _LABEL_MENTIONS_RE.match(label):
                problems.append("%s: brace inside link label [%s] — braces go outside "
                                "(a bare link's English label may hold a {mention} after its "
                                "first word)" % (where, label))
        # `·` is the reserved sense separator in a stored GLOSS (Robin, 2026-07-28), so a `;`
        # there is either an unmigrated row or a misuse. Scoped to the two gloss surfaces — a
        # link's title, and its visible label when the string is authored English — and NOT to
        # the surrounding prose, where `;` is ordinary punctuation: 224 summary note/trap
        # strings and 8 example translations rely on it ("the ship left Rio on 15 Oct.; since
        # then no one has seen her").
        if title and ";" in title:
            problems.append("%s: ';' in the gloss title %r — the stored sense separator is "
                            "'%s' (rendered as ';' only where English is visible)"
                            % (where, title, HEADLINE_SEP.strip()))
        if require_titles and not wrapped and ";" in label:
            problems.append("%s: ';' in the gloss [%s] — the stored sense separator is '%s' "
                            "(rendered as ';' only where English is visible)"
                            % (where, label, HEADLINE_SEP.strip()))
        if authoring:
            problems.extend(_authoring_link_problems(where, label, href, title, wrapped,
                                                     require_titles))
    return problems


def _authoring_link_problems(where, label, href, title, wrapped, require_titles, spare=()):
    """What ``validate(..., authoring=True)`` adds for ONE link, beyond plain `validate`: the
    span and the synonym cap. ``spare`` is a set of ``(href, gloss)`` pairs not to refuse (a
    gloss the slot or row already stores; `authoring_problems`); `validate` passes none.
    Factored out of `validate` unchanged (2026-11-28) so the flag pass's checks share it."""
    problems = []
    sep = HEADLINE_SEP.strip()
    label_gloss = require_titles and not wrapped and (href, label) not in spare
    # One unit on an English-visible gloss (decisions 76, 2026-11-11): the Norwegian side
    # shows one word, so the English shows one sense. Authoring only — see `validate`.
    if label_gloss and sep in label:
        problems.append("%s: '%s' in the gloss [%s] — an English-visible gloss shows one "
                        "sense; choose the one the citing unit invokes" % (where, sep, label))
    # At most two synonyms a sense in a citation gloss (brief-revisions decisions 5,
    # 2026-11-27). Authoring only, like the span above; the count and the exemption are
    # `gloss.citation_over_cap`'s. A bare label is a gloss only in authored English
    # (``require_titles``); a title is one wherever it is stored.
    hm = _HREF_RE.match(href)
    tid = hm.group("id") if hm else None
    if label_gloss and label_over_cap(label, tid):
        problems.append(citation_cap_problem(where, label))
    if title and (href, title) not in spare and title_over_cap(title, tid):
        problems.append(citation_cap_problem(where, title))
    return problems


def gloss_pairs(text):
    """``{(href, gloss)}`` for every citation gloss in an authored-English string: a bare
    link's visible label and any link's title. What `authoring_problems` spares when ``text``
    is the value a slot already stores."""
    out = set()
    for m in _TOKEN_RE.finditer(text or ""):
        if m.group("mw") is not None:
            continue
        wrapped = m.group("wl") is not None
        href = m.group("wh") if wrapped else m.group("bh")
        title = m.group("wt") if wrapped else m.group("bt")
        if not wrapped:
            out.add((href, m.group("bl")))
        if title:
            out.add((href, title))
    return out


def authoring_problems(text, where="", spare=()):
    """The refusals ``validate(text, where, require_titles=True, authoring=True)`` makes beyond
    ``validate(text, where, require_titles=True)`` (the decisions-76 span and the
    brief-revisions decisions 5 synonym cap), except on a ``(href, gloss)`` pair in ``spare``
    (`gloss_pairs` of the value the slot already stores). With no ``spare`` it is exactly
    `stint._check_spans`'s difference. The flag pass's submit and write run it (2026-11-28,
    brief-revisions decisions 7); never the gate."""
    problems = []
    for m in _TOKEN_RE.finditer(text or ""):
        if m.group("mw") is not None:
            continue
        wrapped = m.group("wl") is not None
        label = m.group("wl") if wrapped else m.group("bl")
        href = m.group("wh") if wrapped else m.group("bh")
        title = m.group("wt") if wrapped else m.group("bt")
        problems.extend(_authoring_link_problems(where, label, href, title, wrapped, True,
                                                 spare))
    return problems


def label_over_cap(label, target_id):
    """Whether a bare link's English label is over the citation synonym cap (brief-revisions
    decisions 5). The caller has settled that the label is authored English."""
    return bool(label) and gloss.citation_over_cap(label, target_id)


def title_over_cap(title, target_id):
    """Whether a link's stored title is over the citation synonym cap (brief-revisions
    decisions 5). Every stored title is checked, whether or not the page shows it: a title on a
    link whose hover is replaced by the target's headline set (`headline_decisions`) is capped
    too. Limiting the cap to titles that render would be one condition here."""
    return bool(title) and gloss.citation_over_cap(title, target_id)


def citation_cap_problem(where, gl):
    """The refusal text for a citation gloss over the synonym cap (brief-revisions decisions 5,
    2026-11-27): one text for `validate(..., authoring=True)`, `author_kit.merge_row` and
    `assess.py submit`. Whether ``gl`` is over the cap is `gloss.citation_over_cap`'s call."""
    return ("%s: the citation gloss %r carries more than %d synonyms for one sense — refused: a "
            "citation gloss carries at most %d synonyms a sense (the reader takes the first; a "
            "further one is left out, never given an entry of its own). Keep the one or two "
            "that do what the first cannot."
            % (where, gl, gloss.MAX_SYNONYMS, gloss.MAX_SYNONYMS))
