#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The summary gloss's ONE accessor: every reader of ``summary.gloss`` goes through here.

WHY ONE MODULE. Decisions 42, 50 and 55 (lexicographical-principles-decisions.md) turn the
gloss from a list of strings into a list of structured ENTRIES with a headline marker, and
decisions 69 (Robin, 2026-11-10) keeps it inside the row's ``summary`` object (layout A).
Twelve scripts read the gloss. If each parsed it itself, the day the shape changed every one
of them would have to change in step; here they ask this module, which knows both shapes, so
the existing 10,137 blocks (today's shape) and a block written in the new shape read alike
until P4e's migration retires the old one.

THE TWO SHAPES

* **Legacy** (every block before P4e): ``gloss`` is a list of entry STRINGS, synonyms
  comma-joined inside one string, any parenthetical written inline:
  ``["base, foot (of an object)", "a stand"]``.
* **Structured** (decisions 42, 43, 55): ``gloss`` is a list of entry DICTS::

      {"syn": ["base", "foot"], "qual": "of an object", "kind": "domain"}
      {"syn": [{"text": "a runner", "qual": "of a sledge", "kind": "domain"}, "a skid"]}
      {"syn": ["voluntary work done jointly by a community"], "expl": True}

  - ``syn`` — the synonyms, most usual first (§ C.2, decisions 41), non-empty. A synonym is
    its English text (the equivalent, an optional element written in place such as
    ``(wheel) rim`` or ``to listen (to)``, an object slot such as ``to fail (someone)``), or a
    dict ``{"text", "qual", "kind"}`` when it carries its OWN qualifier (decisions 55).
  - ``qual`` / ``kind`` — the optional ENTRY-LEVEL qualifier (a parenthetical covering the
    whole entry, decisions 42) and its kind. A ``kind`` never stands without its ``qual``; a
    ``qual`` may stand without its ``kind`` in STORED data (the P4e migration could not tell
    most kinds, and never guessed one), but an authored write must give it
    (`author_kit._qualifier_problems`, ``authored=True``). The same holds on a synonym.
  - ``expl`` — ``True`` for an entry that is a short explanation rather than an equivalent
    (§ B.8, decisions 43): styled italic by the renderer, never typed as parentheses.
    Absent means an equivalent.
  A fixed expression's English set phrase is NOT a gloss entry: it is the stored box on its
  sense (``idiom``, read through ``unit_phrase`` below). From 2026-11-15 to 2026-11-18 an entry
  could carry ``"phrase": true`` for it (decisions 91); the mark was taken back (decisions 123,
  127) and retired with piece 4 of `expression-glosses-way-back.md`, so ``phrase`` is now an
  unknown key, refused like any other (guardrail 18).

  ``KINDS`` is the closed list of a qualifier's kind (decisions 43): ``domain``, ``register``,
  ``specifics`` (the Norwegian specifics of a partial counterpart), ``meaning`` (what kind of
  thing an English term the reader may not know is: `slab (outer board sawn off a log)`; decisions
  98 item 10 and 99 of the lexicographical-principles session, 2026-11-15, `principles.md`
  § B.8), and ``expression`` (left from the retired "(in {…})" form; three stored entries, all
  on expression articles; no packet offers it since 2026-11-15, and it retires with piece D of
  `docs/proposals/planned/expression-glosses.md`), and ``variety`` (2026-11-23, decisions 9 of
  the summary-gloss re-authoring session; `principles.md` § D.4): which English variety a word
  belongs to where the gloss gives one word from each, ``qual`` exactly ``"British"`` or
  ``"US"`` (`VARIETIES`). ``variety`` stands only on a SYNONYM's own qualifier
  (`SYNONYM_ONLY_KINDS`), and only in a pair: one synonym of each value in the entry
  (`author_kit._variety_pair_problems`). The kind is data for the author and the checks: no
  renderer reads it today, so a pair renders "torch (British), flashlight (US)" like any
  synonym qualifier.

  ``grammar`` and ``other`` (2026-11-23, decisions 11 of the summary-gloss re-authoring
  session) stand wherever ``domain`` does, on an entry's qualifier and on a synonym's own.
  ``grammar`` is a restriction on how the word is used ("with a negative", "in the plural",
  "as the last part of compounds"); ``other`` is a qualifier no kind describes, and stands only
  with a ``kind_note`` on the same object (`KIND_NOTE_KINDS`): a non-empty string naming the
  qualifier's type in the author's own words, so that a later kind can be made from the notes
  (`author_kit._qualifier_problems`). No renderer reads ``kind_note`` either; the comparison
  (`flags._gloss_agree`) never looks at it.

  ``object`` (2026-11-24, decisions 31 of the summary-gloss re-authoring session) stands
  wherever ``domain`` does too: a qualifier naming the typical object or objects of a verb
  ("to spend (money, time)", "to reduce (a fraction)"). No value check, no ``kind_note``.

  ``period`` (2026-11-24, decisions 42 of the same session) stands wherever ``domain`` does: a
  qualifier saying the thing belongs to a past time ("historical"), which describes the thing,
  not the word, and so is not ``register`` ("dated" is). No value check, no ``kind_note``.

  THE SECOND QUALIFIER (2026-11-24, decisions 31 of the same session). An entry may carry up to
  two qualifiers, each with its own kind: ``qual`` / ``kind`` / ``kind_note`` stay the first,
  and ``qual2`` / ``kind2`` / ``kind_note2`` are the second, under the same rules (a ``qual2``
  only beside a ``qual``; its ``kind2`` required in every reading, since no stored row carries
  one; never ``variety``). `entry_qualifiers` reads both, in order; ``entry_qualifier`` still
  returns the first alone. A synonym carries one qualifier: ``SYN_KEYS`` has no second set. On
  an authored write the checks also refuse two of one kind (``other`` excepted) and an entry
  with two whose last synonym carries its own (`author_kit._second_qualifier_problems`).

  A block's ``gloss`` is one shape or the other, never a mix (guardrail 18 refuses a mix);
  every function below nonetheless reads entry by entry, so a reader never crashes on one.

THE HEADLINE MARKER (decisions 50). ``summary.gloss_headline`` — an int N, 1 <= N <= the
entry count: entries ``[0:N]`` are the HEADLINE (what a hover or a header shows), the rest
the INVENTORY (stored, sense-tagged, rendered on demand). Absent or ``None`` means every entry
is headline, which is exactly what a legacy block is (decisions 50: today's entries become the
headline, the inventory empty until re-authored).

``gloss_senses`` is unchanged: one list of defn ids per entry, parallel to ``gloss``.

THE JOIN (decisions 42, 55; given to P4d, built here because this is where the shape is
known). Synonyms with ``", "``, a synonym's own qualifier after it in parentheses, the
entry-level qualifiers after the synonyms in ONE parenthesis, joined with ``", "`` ("current,
breath (of air, dated)"), entries with ``markup.HEADLINE_SEP`` (``" · "``). Where the entry
has a qualifier, the LAST synonym's own qualifier joins that parenthesis, its words first
("current, breath (of wind, of air)"), unless its kind is ``variety``, which keeps its own
parenthesis ("paraffin (British), kerosene (US) (dated)": joined, it would read as if only
the US word were dated). An optional element written inside a synonym's text ("devoid (of)")
is text, and is never joined (decisions 31 of the summary-gloss re-authoring session,
2026-11-24: "J¬v"). For a LEGACY entry the rendered string is **the stored string, verbatim** —
never a re-join of its parsed parts. Two reasons, both measured by P2b's stage-1 sizing
(2026-11-10): ``assess._unit_parts`` splits on a top-level "or", so 36 entries do not round
trip (``to brake flax or hemp``; the entry ``or`` parses to nothing); and 6,086 frozen A8
contexts hold ``unit N:  <entry>`` lines built from the verbatim strings, so any change to a
rendered legacy entry would flag them CITED-ground (the etymology precedent,
guardrails-rationale.md § 8).

LEGACY SYNONYMS AND QUALIFIERS ARE APPROXIMATIONS — read this, P3. ``synonyms()`` and
``entry_qualifier()`` on a legacy entry come from ``assess._unit_parts`` / ``_split_part``
(reused, never a third parser), and they are wrong in three known ways: a top-level "or"
inside one gloss splits it in two; a LEADING parenthetical, which decisions 56 makes an
optional element written in place, is returned as a qualifier; and an entry-level qualifier
cannot be told from the last synonym's own, so a legacy entry reports every qualifier at
synonym level and ``entry_qualifier()`` is always ``None``. No kind is ever inferred.
Composition over structured entries reads the fields, not these.

THE ALIGNMENT (2026-11-23). Decisions 40's FORM conformance (`conform_entry`, moved here from
`migrate_gloss.py`) and ``align``, which brings an OLD gloss into line with the newer rules
before the flag pass's Pass 2 judges it (decisions 98 item 8.3): at most two synonyms an entry
— rule R1. Until 2026-12-07 the alignment then applied the conformance too, rule R3; since
then it applies R1 only, and the form is left as stored (headline-pair decisions 13: of 23,601
stored summary glosses R3 would still have changed 6, all wrongly). `conform_entry` stays here
for the migration (`migrate_gloss.py`), now its only user.

Pure functions, stdlib only at import time (``assess`` and ``markup`` are imported lazily,
the first only for a legacy entry's parts); nothing here writes a file, and one thing reads
one: `citation_over_cap`, for a gloss already over the cap, reads the library beside the
scripts once per process to find the target's explanation entries (`explanation_texts`;
`set_explanation_lookup` replaces the read in tests).
"""
import json
import os
import re

#: A qualifier's kind (decisions 43, extended to the synonym-level qualifier by 55; `meaning`
#: added 2026-11-15, decisions 98 item 10 / 99).
#: `variety` added 2026-11-23 (decisions 9 of the summary-gloss re-authoring session).
#: `grammar` and `other` added 2026-11-23 (decisions 11 of the same session).
#: `object` added 2026-11-24 (decisions 31 of the same session).
#: `period` added 2026-11-24 (decisions 42 of the same session).
KINDS = ("domain", "register", "specifics", "meaning", "expression", "variety", "grammar",
         "other", "object", "period")

#: The kinds legal only on a synonym's own qualifier, never on an entry-level one.
SYNONYM_ONLY_KINDS = ("variety",)

#: The kinds an ENTRY-level qualifier may carry.
ENTRY_KINDS = tuple(k for k in KINDS if k not in SYNONYM_ONLY_KINDS)

#: The two values of a `variety` qualifier (decisions 9 of the summary-gloss re-authoring session).
VARIETIES = ("British", "US")

#: The kinds that stand only with a `kind_note` on the same object, and the only kinds a
#: `kind_note` may stand with (decisions 11 of the summary-gloss re-authoring session).
KIND_NOTE_KINDS = ("other",)

#: The keys a structured entry and a structured synonym may carry. An entry's second qualifier,
#: ``qual2`` / ``kind2`` / ``kind_note2``, since 2026-11-24 (decisions 31 of the summary-gloss
#: re-authoring session); a synonym carries one.
ENTRY_KEYS = frozenset(("syn", "qual", "kind", "kind_note", "qual2", "kind2", "kind_note2",
                        "expl"))
SYN_KEYS = frozenset(("text", "qual", "kind", "kind_note"))


# ── the block ───────────────────────────────────────────────────────────────────────────────
def block_of(row):
    """The row's ``summary`` block, or ``None``."""
    s = (row or {}).get("summary")
    return s if isinstance(s, dict) else None


def entries(block):
    """The block's gloss entries as stored (strings or dicts), ``[]`` when there is none."""
    g = (block or {}).get("gloss") if isinstance(block, dict) else None
    return list(g) if isinstance(g, list) else []


def has_gloss(block):
    """Does the block carry a gloss at all — the "is this row summarized?" predicate."""
    return bool(entries(block))


def row_has_gloss(row):
    return has_gloss(block_of(row))


def is_structured_entry(entry):
    return isinstance(entry, dict)


def shape(block):
    """``None`` (no gloss), ``"legacy"`` (every entry a string), ``"structured"`` (every entry a
    dict) or ``"mixed"`` (neither — refused by guardrail 18)."""
    es = entries(block)
    if not es:
        return None
    if all(isinstance(e, str) for e in es):
        return "legacy"
    if all(isinstance(e, dict) for e in es):
        return "structured"
    return "mixed"


def is_legacy(block):
    return shape(block) == "legacy"


# ── one synonym, one entry ──────────────────────────────────────────────────────────────────
def _legacy_parts(entry):
    import assess  # lazy: assess imports most of the pipeline, and a legacy entry is rare work
    return [assess._split_part(p) for p in assess._unit_parts(entry)]


def synonyms(entry):
    """``[(text, qualifier | None, kind | None), …]`` — the entry's synonyms in order.

    Structured: exact. Legacy: an APPROXIMATION from ``assess._unit_parts``/``_split_part``
    (see the module docstring): every parenthetical comes back as a synonym-level qualifier,
    a leading one included, and ``kind`` is always ``None``."""
    if isinstance(entry, dict):
        out = []
        for s in entry.get("syn") or []:
            if isinstance(s, dict):
                out.append((s.get("text") or "", s.get("qual"), s.get("kind")))
            else:
                out.append((s if isinstance(s, str) else "", None, None))
        return out
    if isinstance(entry, str):
        return [(head, q, None) for head, q in _legacy_parts(entry)]
    return []


def synonym_varieties(entry):
    """``[(text, value), …]`` for the synonyms of ``entry`` whose own qualifier is of kind
    ``variety``, in order; ``[]`` on a legacy entry (no kind is ever read from one). ``value``
    is the stored ``qual``, whatever it is — the checks say whether it is one of `VARIETIES`."""
    return [(t, q) for t, q, k in synonyms(entry) if k == "variety"]         if isinstance(entry, dict) else []


def entry_qualifier(entry):
    """``(qualifier, kind)`` for an entry-level qualifier, else ``None``. Always ``None`` on a
    legacy entry: the old shape cannot tell it from the last synonym's own."""
    if isinstance(entry, dict) and entry.get("qual"):
        return (entry["qual"], entry.get("kind"))
    return None


def entry_qualifiers(entry):
    """``[(qualifier, kind, kind_note), …]`` for the entry-level qualifiers, the first
    (``qual``) then the second (``qual2``), each where its text is set; ``[]`` on a legacy entry
    (decisions 31 of the summary-gloss re-authoring session)."""
    if not isinstance(entry, dict):
        return []
    out = []
    for q, k, n in (("qual", "kind", "kind_note"), ("qual2", "kind2", "kind_note2")):
        if entry.get(q):
            out.append((entry[q], entry.get(k), entry.get(n)))
    return out


def joins_entry_qualifiers(syn):
    """Does this synonym, standing LAST in an entry that has a qualifier, share that
    parenthesis (decisions 31 of the summary-gloss re-authoring session, "J¬v")? Yes when it is a
    synonym object with its own ``qual`` of any kind but ``variety``."""
    return isinstance(syn, dict) and bool(syn.get("qual")) and syn.get("kind") != "variety"


def is_explanation(entry):
    """True for an entry marked as an explanation (decisions 43). Never on a legacy entry."""
    return isinstance(entry, dict) and entry.get("expl") is True


def render_synonym(syn):
    """One synonym's English: its text, then its own qualifier in parentheses."""
    if isinstance(syn, dict):
        text = syn.get("text") or ""
        return "%s (%s)" % (text, syn["qual"]) if syn.get("qual") else text
    return syn if isinstance(syn, str) else ""


def render_entry(entry):
    """One entry as a reader sees it. A legacy entry is returned VERBATIM (see the module
    docstring); a structured one is its synonyms joined with ", ", then its entry-level
    qualifiers in ONE parenthesis, joined with ", ". The last synonym's own qualifier leads them
    in that parenthesis unless it is a ``variety`` label (`joins_entry_qualifiers`; THE JOIN in
    the module docstring). With no entry qualifier nothing is joined. The explanation flag does
    not show in this plain string: the italic is the renderer's (P4d)."""
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        syns = list(entry.get("syn") or [])
        quals = ["%s" % q for q, _k, _n in entry_qualifiers(entry)]
        parts = [render_synonym(s) for s in syns]
        if quals and syns and joins_entry_qualifiers(syns[-1]):
            parts[-1] = syns[-1].get("text") or ""
            quals.insert(0, "%s" % syns[-1]["qual"])
        text = ", ".join(parts)
        return "%s (%s)" % (text, ", ".join(quals)) if quals else text
    return ""


#: The kinds of piece `render_entry_parts` returns.
PART_KINDS = ("syn", "sep", "sp", "open", "close", "qual", "synqual", "qsep")


def render_entry_parts(entry):
    """One entry as `render_entry` draws it, cut into ``[(kind, text), …]`` pieces for a
    renderer that styles a qualifier apart from its equivalent; renderer-neutral (no markup,
    the text as stored, ``{…}`` mentions included). ``"".join(t for _k, t in parts)`` is
    ``render_entry(entry)``, always.

    Kinds (`PART_KINDS`): ``syn`` a synonym's words; ``sep`` the ", " between synonyms; ``sp``
    the space before a bracket; ``open`` / ``close`` a bracket; ``qual`` an entry-level
    qualifier's words; ``synqual`` a synonym's own qualifier's words — after its synonym in its
    own brackets, or, by THE JOIN, leading the entry's bracket (the last synonym, any kind but
    ``variety``); ``qsep`` the ", " between joined qualifiers. A legacy entry is one ``syn``
    piece, verbatim; an empty entry is ``[]``. The explanation flag is `is_explanation`'s."""
    if isinstance(entry, str):
        return [("syn", entry)] if entry else []
    if not isinstance(entry, dict):
        return []
    syns = list(entry.get("syn") or [])
    quals = [("qual", "%s" % q) for q, _k, _n in entry_qualifiers(entry)]
    join = bool(quals and syns and joins_entry_qualifiers(syns[-1]))
    if join:
        quals.insert(0, ("synqual", "%s" % syns[-1]["qual"]))
    out = []
    for i, s in enumerate(syns):
        if i:
            out.append(("sep", ", "))
        if isinstance(s, dict):
            text, q = s.get("text") or "", s.get("qual")
        else:
            text, q = (s if isinstance(s, str) else ""), None
        if text:
            out.append(("syn", text))
        if q and not (join and i == len(syns) - 1):
            out += [("sp", " "), ("open", "("), ("synqual", q), ("close", ")")]
    if quals:
        out += [("sp", " "), ("open", "(")]
        for j, (k, q) in enumerate(quals):
            if j:
                out.append(("qsep", ", "))
            if q:
                out.append((k, q))
        out.append(("close", ")"))
    return out


# ── headline and inventory ──────────────────────────────────────────────────────────────────
def headline_count(block):
    """How many leading entries are the headline: ``gloss_headline`` when it is a usable int,
    else every entry (a legacy block, or a block written without the marker)."""
    es = entries(block)
    n = (block or {}).get("gloss_headline") if isinstance(block, dict) else None
    if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= len(es):
        return n
    return len(es)


def headline(block):
    """The headline entries as stored."""
    return entries(block)[:headline_count(block)]


def inventory(block):
    """The entries below the headline marker, as stored (``[]`` on every legacy block)."""
    return entries(block)[headline_count(block):]


def rendered(block):
    """Every entry rendered (headline and inventory), in order."""
    return [render_entry(e) for e in entries(block)]


def headline_rendered(block):
    """The headline entries rendered — for a legacy block, ``list(summary["gloss"])`` exactly.
    This is what the A8 registry records as ``headline`` (check_library), so it must stay
    headline-only and verbatim on legacy blocks."""
    return [render_entry(e) for e in headline(block)]


def inventory_rendered(block):
    return [render_entry(e) for e in inventory(block)]


def headline_text(block, sep=None):
    """The headline joined for display (``a, b · c``), or ``None`` when there is no gloss.
    ``sep`` defaults to ``markup.HEADLINE_SEP``."""
    hl = headline_rendered(block)
    if not hl:
        return None
    if sep is None:
        import markup  # lazy: markup imports this module lazily too
        sep = markup.HEADLINE_SEP
    return sep.join(hl)


# ── sense tags ──────────────────────────────────────────────────────────────────────────────
def senses(block):
    """``gloss_senses`` as stored: a list parallel to the entries, or ``None`` (not yet
    tagged)."""
    t = (block or {}).get("gloss_senses") if isinstance(block, dict) else None
    return t if isinstance(t, list) else None


def entry_senses(block, i):
    """Entry ``i``'s defn list, or ``None`` when the block is untagged or the tag is short."""
    t = senses(block)
    if t is None or i >= len(t) or not isinstance(t[i], list):
        return None
    return t[i]


# ── the phrase of one sense ─────────────────────────────────────────────────────────────────
# A fixed expression's English set phrase is the stored box on its sense (`idiom`, schemas.md
# § idiom), written by the stint author. Every reader that SHOWS or WEIGHS one unit's phrase —
# the card's and the mini's Eng. phrase box, the preview, the cited side's `set_phrase:` line in
# every packet, the checks that count it as the unit's English — asks here. (2026-11-15 to
# 2026-11-18 a marked gloss entry could stand in for the box and was read as a fallback; the
# mark was retired on 2026-11-18, `expression-glosses-way-back.md` piece 4.)
def unit_phrase(row, unit, lookup=None):
    """The set phrase a reader is shown for ``unit`` (a sense or sub of ``row``): the stored
    box (``unit["idiom"]``), or ``None``. ``row`` and ``lookup`` are kept for the callers and
    no longer read (the gloss-entry fallback they fed retired 2026-11-18). Pure."""
    return (unit or {}).get("idiom") or None


def owner_phrase(unit, rows):
    """``unit_phrase`` for a unit handed out by a cited-side helper that may draw it from the
    target row OR from one of its expression rows (`author_kit._target_units`,
    `check_library._bare_cited_units`): the unit's stored box, or ``None``. ``rows`` is kept
    for the callers; it located the owning row for the gloss-entry fallback retired on
    2026-11-18."""
    return unit_phrase(None, unit)


# ── strings to validate ─────────────────────────────────────────────────────────────────────
def strings(entry):
    """Every authored string in one entry — what notation and the no-links rule run over."""
    if isinstance(entry, str):
        return [entry]
    out = []
    if isinstance(entry, dict):
        for s in entry.get("syn") or []:
            if isinstance(s, dict):
                out += [v for v in (s.get("text"), s.get("qual")) if isinstance(v, str)]
            elif isinstance(s, str):
                out.append(s)
        for k in ("qual", "qual2"):
            if isinstance(entry.get(k), str):
                out.append(entry[k])
    return out


# ── decisions 40's conformance and the alignment of an old gloss ──────────────────────────
# Moved here from `migrate_gloss.py` on 2026-11-23 (the summary-gloss re-authoring's build 2),
# unchanged, so that the migration and the flag pass's alignment share one rule.
#: Synonyms on a noun row whose leading `a`/`an` is not a count noun's article but part of a
#: quantifier or set phrase: the conformance leaves them to the hand read.
_A_PHRASE = re.compile(r"^(?:a|an)\s+(?:lot of|couple of|few|fair bit|fair amount|good deal|"
                       r"great deal|good many|number of|bit of|little while|while$)\b", re.I)
_ART = re.compile(r"^(?:a|an)\s+(?=\S)")
#: A synonym's first word that cannot take `to` (a modal, a negation, a past form).
_NO_TO = frozenset("may must can could shall should will would might had ought not "
                   "dare need".split())


def _is_noun(pos):
    return (pos or "").startswith(("noun", "proper noun"))


def _is_verb(pos):
    return (pos or "") == "verb"


def _syn_text(s):
    return s.get("text") if isinstance(s, dict) else s


def _with_text(s, text):
    if isinstance(s, dict):
        s = dict(s)
        s["text"] = text
        return s
    return text


def conform_entry(entry, pos):
    """``(mapping, hand_reason)`` for one STRUCTURED entry: ``{old synonym text: new}`` for the
    mechanical changes (``{}`` when none), and a reason when the hand read must decide (then
    ``mapping`` is the default proposal)."""
    texts = [_syn_text(s) for s in entry.get("syn") or []]
    mapping, hand = {}, None
    # (a) a/an off a noun's synonyms; `the` stays
    for t in texts:
        if not _ART.match(t):
            continue
        if _is_noun(pos) and not _A_PHRASE.match(t):
            mapping[t] = _ART.sub("", t, count=1)
        else:
            hand = hand or ("an article on a %s's synonym, or a quantifier phrase"
                            % (pos or "row without a part of speech"))
    # (b) `to` on each synonym of a verb entry whose `to` is shared
    if len(texts) > 1 and texts[0].startswith("to ") and \
            any(not t.startswith("to ") for t in texts[1:]):
        bare = [t for t in texts[1:] if not t.startswith("to ")]
        risky = [t for t in bare if "(" in t or " or " in t
                 or t.split()[0].lower() in _NO_TO]
        if _is_verb(pos) and not risky:
            for t in bare:
                mapping[t] = "to " + t
        else:
            hand = hand or ("a shared 'to' the rule cannot settle (%s)"
                            % ("not a verb row" if not _is_verb(pos)
                               else "a synonym with 'or', a parenthetical or a modal"))
            if _is_verb(pos):
                for t in bare:
                    if t not in risky:
                        mapping[t] = "to " + t
    return mapping, hand


def apply_mapping(entry, mapping):
    if not mapping:
        return entry
    e = dict(entry)
    e["syn"] = [_with_text(s, mapping.get(_syn_text(s), _syn_text(s))) for s in entry["syn"]]
    return e


#: The most synonyms an entry carries (decisions 88; principles.md § C.2): what the gate's
#: authored reading refuses past, and what `align` keeps.
MAX_SYNONYMS = 2

#: The articles exempt from `MAX_SYNONYMS`, by name: ``{article id: why}`` (summary-gloss
#: re-authoring decisions 39, Robin 2026-11-24). An id is added ONLY on Robin's ruling, one at a
#: time; no rule decides membership. The kit's authored-write refusal
#: (`author_kit._structured_gloss_problems`) and the alignment's R1 (`align`, `exempt=`) both
#: read this one mapping. Every other check on an exempt article's entries applies unchanged.
SYNONYM_CAP_EXEMPT = {
    50355: "seg: one sense, its English person forms (himself, herself, itself, themselves, "
           "oneself) are one meaning split by person, not alternatives (summary-gloss "
           "re-authoring decisions 39, 2026-11-24)",
    51589: "sin I: the reflexive possessive, one meaning whose English words (his, her, its, "
           "their) are chosen by the subject's gender and number, not alternatives "
           "(summary-gloss re-authoring decisions 46, 2026-11-25)",
}


def synonym_cap_exempt(article_id):
    """Whether ``article_id`` is in `SYNONYM_CAP_EXEMPT` (decisions 39). Accepts an int or its
    digit string; anything else is not exempt."""
    try:
        return int(article_id) in SYNONYM_CAP_EXEMPT
    except (TypeError, ValueError):
        return False


#: The sense separator inside a stored citation gloss (`markup.HEADLINE_SEP`, stripped; kept
#: here as a literal so this module stays import-free).
_CITATION_SENSE_SEP = "·"
_OPEN, _CLOSE = "([{", ")]}"


def citation_synonym_counts(text):
    """The synonym count of each sense of a CITATION gloss (a bare link's English label or a
    link's title; brief-revisions decisions 5, 2026-11-27): ``text`` is split on the sense
    separator `·` first, then each segment's TOP-LEVEL comma-separated parts are counted. A
    comma inside brackets of any kind belongs to a qualifier or a mention and does not count
    (``artist (musician, singer)`` is one part); an "or" is not a separator ("more or less" is
    one synonym). Empty parts (a stray trailing comma) are not counted. Returns one int per
    segment, ``[]`` for an empty gloss."""
    if not text:
        return []
    counts = []
    for seg in text.split(_CITATION_SENSE_SEP):
        parts, depth, cur = [], 0, []
        for ch in seg:
            if ch in _OPEN:
                depth += 1
            elif ch in _CLOSE:
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                parts.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        parts.append("".join(cur))
        counts.append(sum(1 for p in parts if p.strip()))
    return counts


def citation_over_cap(text, target_id=None):
    """Whether a citation gloss carries more than `MAX_SYNONYMS` synonyms in any one sense
    (`citation_synonym_counts`), its link's target ``target_id`` not being in
    `SYNONYM_CAP_EXEMPT`. The one test the authored-write refusals share:
    `markup.validate(..., authoring=True)` (and `author_kit.merge_row` and `stint.py submit`
    through it) and `assess.py submit`.

    **An explanation entry of the target, taken whole, is one synonym** (headline-pair reopen
    wave, notes entry 1, Robin 2026-12-07): its commas belong to the explanation
    ('historical coastal cottager, often a fisherman, owning a house on rented land',
    strandsitter 110939), and a whole headline entry is always a legal composition, so the
    cap must not refuse it. Each of the target's explanation texts (`explanation_texts`) found
    in the gloss is folded to one comma-free part before the count. The target's entries are
    read only when the gloss is over the cap as written, so the usual path reads nothing."""
    if synonym_cap_exempt(target_id):
        return False
    if not any(n > MAX_SYNONYMS for n in citation_synonym_counts(text)):
        return False
    texts = explanation_texts(target_id)
    if not texts:
        return True
    folded = _fold_explanations(text, texts)
    return any(n > MAX_SYNONYMS for n in citation_synonym_counts(folded))


def _fold_explanations(text, texts):
    """``text`` with every occurrence of each of ``texts`` (case-insensitive, longest first)
    replaced by one comma-free placeholder word, so that `citation_synonym_counts` counts an
    explanation taken whole as one part."""
    out = text or ""
    for t in sorted((t for t in texts if t), key=len, reverse=True):
        out = re.sub(re.escape(t), "EXPLANATION", out, flags=re.IGNORECASE)
    return out


#: How `explanation_texts` finds a target's explanation entries: ``None`` reads the library
#: beside the scripts (`_library_explanations`) once per process; a test sets its own callable
#: (`set_explanation_lookup`), ``article id -> [text, ...]``.
_EXPL_LOOKUP = None
_EXPL_INDEX = None


def set_explanation_lookup(fn):
    """Set how `explanation_texts` reads a target's explanation entries (``fn(article_id) ->
    list of str``), or ``None`` for the library beside the scripts. For tests, so that no test
    loads the real library."""
    global _EXPL_LOOKUP
    _EXPL_LOOKUP = fn


def explanation_texts(article_id):
    """The English of every entry of ``article_id``'s summary gloss marked as an explanation
    (`is_explanation`): each synonym as `render_synonym` gives it, and the entry as
    `render_entry` gives it when that differs. ``[]`` for no id, no row, or no such entry."""
    try:
        aid = int(article_id)
    except (TypeError, ValueError):
        return []
    if _EXPL_LOOKUP is not None:
        return list(_EXPL_LOOKUP(aid) or [])
    return list(_library_explanations().get(aid, []))


def _library_explanations():
    """``{article id: [explanation text, ...]}`` over the library beside the scripts
    (``../articles.jsonl``), read once per process: only the rows whose summary gloss has an
    explanation entry. A missing or unreadable library gives ``{}``. A process that writes a
    summary gloss and then checks a citation of it in the same run sees the block as it was
    read; no tool does that today."""
    global _EXPL_INDEX
    if _EXPL_INDEX is not None:
        return _EXPL_INDEX
    index = {}
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "articles.jsonl")
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if '"expl"' not in line:
                    continue
                row = json.loads(line)
                texts = []
                for e in entries(block_of(row)):
                    if not is_explanation(e):
                        continue
                    for s in e.get("syn") or []:
                        t = render_synonym(s)
                        if t and t not in texts:
                            texts.append(t)
                    whole = render_entry(e)
                    if whole and whole not in texts:
                        texts.append(whole)
                if texts:
                    index[row["id"]] = texts
    except (OSError, ValueError):
        index = {}
    _EXPL_INDEX = index
    return index


def align_entry(entry, pos, exempt=False):
    """One stored entry aligned with the newer rules, and what changed: ``(entry, rules)``
    where ``rules`` is a subset of ``{"R1"}``. A legacy (string) entry is returned as stored.
    R1 keeps the first `MAX_SYNONYMS` synonyms, each synonym object whole; the form is left as
    stored. ``exempt`` (decisions 39): the entry's article is in `SYNONYM_CAP_EXEMPT`, so R1
    keeps every synonym. ``pos`` is unused since the FORM rule (R3, `conform_entry`) retired
    from the alignment on 2026-12-07 (headline-pair decisions 13); kept for the callers."""
    if not isinstance(entry, dict):
        return entry, set()
    rules = set()
    syn = list(entry.get("syn") or [])
    if len(syn) > MAX_SYNONYMS and not exempt:  # exempt: decisions 39 (`SYNONYM_CAP_EXEMPT`)
        entry = dict(entry)
        entry["syn"] = syn[:MAX_SYNONYMS]
        rules.add("R1")
    return entry, rules


def align_rules(block, pos, exempt=False):
    """The rules `align` would apply to ``block``: a subset of ``{"R1"}`` (R3 retired from the
    alignment 2026-12-07, headline-pair decisions 13). ``exempt`` as in `align`."""
    out = set()
    for e in entries(block):
        out |= align_entry(e, pos, exempt)[1]
    return out


def align(block, pos, exempt=False):
    """The summary gloss's OLD block aligned MECHANICALLY with the newer rules, before the flag
    pass's Pass 2 judges it against a cold re-author's (lexicographical-principles decisions 98
    item 8.3, Robin 2026-11-15; the summary-gloss re-authoring's build 2, 2026-11-23). Pure: it
    returns a NEW block and never touches its argument.

    * **R1** (decisions 88; principles.md § C.2): at most two synonyms an entry — the first two
      as stored, each synonym object whole.
    * NOT aligned: the FORM (R3, decisions 40's conformance — a noun's synonyms bare of
      `a`/`an`, each synonym of a verb entry with its own `to`), retired from the alignment
      2026-12-07 (headline-pair decisions 13): of 23,601 stored summary glosses it would still
      have changed 6, all wrongly (explanation entries and a possessive losing `a`, a non-verb
      given `to`). The form is left as stored; `conform_entry` stays for the migration.
    * NOT aligned: a qualifier without its ``kind`` (P4e § E): no rule can tell the kind, so an
      aligned gloss may keep one, legal in the stored-data reading.

    ``pos`` is the row's ``pos_en``, unused since R3 retired; kept for the callers. Every other
    key of the block (tags, headline marker, note, …) is carried unchanged: R1 adds or removes
    no entry. Idempotent; a block R1 does not touch comes back equal to the one given.

    ``exempt`` (default off; summary-gloss re-authoring decisions 39): the block's article is in
    `SYNONYM_CAP_EXEMPT` (the caller asks `synonym_cap_exempt(row id)`, since the block carries
    no id), so R1 leaves every entry whole."""
    if not isinstance(block, dict):
        return block
    out = dict(block)
    if isinstance(block.get("gloss"), list):
        out["gloss"] = [align_entry(e, pos, exempt)[0] for e in block["gloss"]]
    return out
