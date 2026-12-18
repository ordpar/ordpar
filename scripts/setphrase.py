#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The set-phrase box's HIDE RULE: one predicate, shared by the renderers and the packets.

A set-phrase box (the stored key ``idiom``, "Eng. phrase" on the card, ``set_phrase`` in the
packets) whose text repeats an item of its own unit's visible English is **not drawn** — on the
deck card (``ordbok_gen.unit_phrase``) and on the mini-article (``mini._idiom_line``, through
the same function). Nothing is stored: the rule is computed each time the box would be drawn,
so when the unit's English changes and the test no longer matches (a citation check rewrites the
link's gloss, say), the box is drawn again with no step by anyone. The agents that write or
judge the unit's English still see the box, with ``HIDDEN_MARK`` beside it, so it cannot come
back unseen next to English nobody checked it against (Robin, 2026-11-29; standard-batch
``decisions.md`` 17, "Entry 9, revised"; ``docs/rendering.md`` § Idiom lines).

The test is advisory 24's, exactly (``check_library.adv24_phrase_dup``; ``docs/guardrails.md``
§ 24): equality between the box string and an item of the unit's visible English, where each
whole visible segment counts as an item as well as its comma/semicolon items — never
containment; case and runs of whitespace folded on both sides. "Visible" is the reader's
surface: a link reduced to its shown word, a ``{…}`` mention unwrapped (``visible``, a copy of
``check_library._visible``). Stdlib only, so the renderer, the packet builders and the gate can
all import it without a cycle (``markup`` imports ``ordbok_gen`` and ``mini``)."""
import re

#: A link marker, wrapped or bare, titled or not: the reader sees its label (group 1). The
#: same pattern as ``check_library._VLINK``.
_VLINK = re.compile(r"\{?\[([^\]]+)\]\([^)\s\"]+(?:\s+\"[^\"]*\")?\)\}?")
_MENTION = re.compile(r"\{([^{}]*)\}")

#: The inline mark a packet prints after a box that passes the predicate. It must read on its
#: own: no lane text explains it.
HIDDEN_MARK = "(not shown on the card: repeats the line's English)"


def visible(seg):
    """The visible text of an ``en`` segment — links reduced to their shown word, mentions
    unwrapped (``check_library._visible``)."""
    s = _VLINK.sub(r"\1", seg or "")
    return _MENTION.sub(r"\1", s)


def _fold(s):
    return " ".join(s.split()).lower()


def line_items(en):
    """The comparison items of an ``en`` segment list: each whole visible segment, and each of
    its comma/semicolon items, whitespace- and case-folded."""
    items = set()
    for seg in (en or []):
        vis = visible(seg)
        items.add(_fold(vis))
        for item in re.split(r"[,;]", vis):
            items.add(_fold(item))
    return items


def box_repeats_line(unit, en=None):
    """True when ``unit``'s set-phrase box (``idiom``) equals an item of its visible English —
    the box is then not drawn. ``en`` overrides the unit's own ``en`` list: a packet passes the
    segments it actually shows (a blanked one as ``None``, a redacted link as its redaction), so
    the mark never tells an agent what a blank hides. False for a unit without a box. Pure."""
    box = (unit or {}).get("idiom")
    if not box or not isinstance(box, str):
        return False
    return _fold(box) in line_items((unit or {}).get("en") if en is None else en)


def mark(unit, en=None):
    """``" " + HIDDEN_MARK`` when ``box_repeats_line(unit, en)``, else ``""`` — the suffix a
    packet appends to its ``set_phrase:`` line."""
    return " " + HIDDEN_MARK if box_repeats_line(unit, en) else ""
