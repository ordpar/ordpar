# -*- coding: utf-8 -*-
"""Which of a sense's subsenses are numbered, and which sit under another (site decisions 220).

A library row keeps a sense's subsenses as one flat list (`subs`): the deriver walks the source's
definition tree (`body.definitions`, each nested definition an element with
`type_: "definition"`) and lists every definition that carries text, flattening a deeper one up
into the same list. The tree itself says how ordbokene.no shows them:

1. only the direct children of the article's root definition (a member of `body.definitions`)
   can carry a number: one marked `sub_definition: true` is a bullet, one marked false or not
   marked at all is numbered;
2. anything nested deeper is a bullet, whatever its mark;
3. a level with a single item has no number.

`for_row(row, tree)` reads that from the tree a row's Norwegian was derived from and returns, per
sense of the row, one mark per subsense: `(numbered, parent)` — `numbered` per rules 1 and 2,
`parent` the index (in the same flat list) of the subsense this one was flattened up from, or
`None` for one that stands directly under its sense. The article renderer (`article._subs_html`)
draws a sense's subsenses from these marks: the direct ones numbered where rule 1 numbers them,
each flattened one as a bullet under the subsense it came from.

The row and the tree are matched by position, as the deriver walks them (`derive._collect_senses`,
`derive._collect_subs`), and each subsense's definition id is checked against the tree's: an
article whose tree has the same definition id twice is matched by position all the same. Where
the row and the tree disagree (a row derived from another copy of the article), `for_row`
returns `None` and the renderer numbers as it did without marks.

Pure: no I/O. The caller supplies the tree (`library.Store.sub_marks`).
"""
from . import deck

derive = deck.derive


def _defs(node):
    return [e for e in (node or {}).get("elements") or [] if e.get("type_") == "definition"]


def _parents(tree):
    """`{id(node): (parent node or None, depth)}` for every definition in the tree, the members
    of `body.definitions` at depth 0. Keyed by object identity, so a repeated definition id
    cannot mix two nodes up."""
    out = {}

    def walk(node, parent, depth):
        out[id(node)] = (parent, depth)
        for child in _defs(node):
            walk(child, node, depth + 1)
    for root in ((tree or {}).get("body") or {}).get("definitions") or []:
        if isinstance(root, dict):
            walk(root, None, 0)
    return out


def sense_marks(tree):
    """Per sense the deriver collects from `tree`, `(sense id, [(sub id, numbered, parent), …])`
    in the deriver's order (the module doc)."""
    parents = _parents(tree)
    out = []
    for sense in derive._collect_senses(tree):
        subs = derive._collect_subs(sense, (tree or {}).get("article_id"), [])
        index = {id(s): i for i, s in enumerate(subs)}
        marks = []
        for sub in subs:
            parent, depth = parents.get(id(sub), (None, 0))
            numbered = depth == 1 and sub.get("sub_definition") is not True
            # the nearest definition above this one that is itself in the list: the subsense it
            # was flattened up from; reaching the sense first means it stands under the sense
            up = None
            node = parent
            while node is not None and node is not sense:
                if id(node) in index:
                    up = index[id(node)]
                    break
                node = parents.get(id(node), (None, 0))[0]
            marks.append((sub.get("id"), numbered, up))
        out.append((sense.get("id"), marks))
    return out


def for_row(row, tree):
    """`[[(numbered, parent), …] per sense]` for `row`'s senses, read from `tree`, or `None` when
    the two do not match sense for sense and subsense for subsense (the module doc)."""
    if not row or not tree:
        return None
    senses = row.get("senses") or []
    try:
        got = sense_marks(tree)
    except Exception:            # a malformed tree: the renderer's old numbering, never a crash
        return None
    if len(got) != len(senses):
        return None
    out = []
    for s, (sid, marks) in zip(senses, got):
        subs = s.get("subs") or []
        if s.get("defn") != sid or len(subs) != len(marks):
            return None
        if any(u.get("defn") != m[0] for u, m in zip(subs, marks)):
            return None
        out.append([(m[1], m[2]) for m in marks])
    return out


def needs_marks(row):
    """True for a row whose page could show a numbered subsense: one sense with two or more
    subsenses (a page with several senses numbers the senses and bullets every subsense)."""
    senses = (row or {}).get("senses") or []
    return len(senses) == 1 and len(senses[0].get("subs") or []) >= 2
