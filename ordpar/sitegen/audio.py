# -*- coding: utf-8 -*-
"""The audio's build side (site decisions 159, 2026-11-02): which texts of a page have a clip, the
mark the page carries for each, and the clip names apart from the pages.

**The names.** The build reads ONE names file by a path argument (`build_site.py --audio-names`,
as it takes `--mirror`), written by the private side before a build (`scripts/ordpar_audio_names.py`,
outside `ordpar/`): one line per name, `text TAB d|- TAB *|article id TAB 90% clip TAB 80% clip`,
each clip its 16 hex or `-` (a v2 file, `# ordpar audio names v2`; a v1 file has no fifth column,
so no 80% clip, and is read too). Every recording is made at 90% or at 80% of the voice's usual
pace, and a text may have either or both (site decisions 204). The text is the page's text
stripped and with runs of whitespace collapsed (`norm`); `d` a definition line's names where they
differ from the text's other names; an article id where an article-scoped fix names the text
otherwise in that article; `-` for a clip: not uploaded, and where both are `-`, no button.
Two lookups, by the same order (`Names.get`): `get` gives the 90% clip's name, as a v1 file did
(the deck's cards play it), `get_both` both. A text the file lacks has no clip: no mark, no
button. Nothing here knows how a clip is named, nor where the clips are.

**The mark** (how the page knows which texts have a clip before it draws a button): the build
writes `data-a` on each voiced element of the page whose text the names file holds — the
headword's main form and each other spelling (each `.ordbok-lemma` of the `h1` but the ", "
between them; site decisions 160, 2026-11-02), and of every later lemma group, a `p.ordpar-hw`
(160's follow-up, 2026-11-03), each set phrase's term
(`.ordbok-expr-term`), each Norwegian definition line (`.ordbok-def`; `data-a="101"` where only
some of its segments, the parts the page joins with ";" and a line break, have a clip: one digit
a segment), each example's quote (an example's first `<span>`). The page script
(`ordpar/site/audio.js`) turns every mark into a play button as the article, a small article
or a looked-up article is drawn — before the width fits, with no request — and finds the clip's
name in the names file of the article's range when a recording is wanted (a press, or a
pointer resting on an icon where the Loading setting allows it; site decisions 170). The marks are
attributes only: no text, so nothing a reader of the page's text sees changes (the description,
the snippets, the copy and share features, search engines).

**The site's marks by structure** (site decisions 156, P6 and P7, 2026-12-06; `mark_ordered`): the
site's pages carry no `data-a` on a text with a clip. The page script finds the voiced elements by
the rules above, the page marks only a text with no clip (`data-n`) and a definition line some of
whose segments have none (`data-a="101"`, the segments split as the script splits them,
`def_segments`), and the names are written in the elements' order (`out/audio/o/<k>.<hash>.json`,
`write_ordered`: each file named by its content's hash, `HASH_LEN` hex of its SHA-256, and the map
`k -> hash` written into the shipped script, `names_map` and `page.set_names_hash`, so a page's
script and the names files it reads always come from one build, wherever each is served from). `mark`, which the deck's cards use, is unchanged; a page with its bare `data-a` is
read by the script as before, with the text-keyed files (`TEXT_KEYED`).

**The tables' mark** (site decisions 170, Robin 2026-11-06): the inflection tables are drawn in
the browser, so their cells carry no mark; the paradigm island does instead, `data-a-cells` on its
`<script>`: one character a form of the island (`island_forms`, in its order), the bits of
`CELL_CODE.index(char)` saying after which of `FRAMES` (bit 0 bare, 1 "å ", 2 "har ", 3 "en ", 4
"ei ", 5 "et ") the form's text is a key of the article's entry (a form with either clip, on the
site), trailing "0"s dropped; no
attribute where no form has one (`table_code`, read back by `table_keys`). So it holds exactly the
keys the script matched a cell against when it read them from the names file (a cell's ruled text:
each form alone, "ei/en" voiced *ei*, the imperative without its "!"; never the participle table),
and the script draws the tables' icons with no request. Its own attribute, not `data-a`, which
the script turns into a button wherever it stands.

**The names files** (the measurement's (b2), keyed by text): `out/audio/<k>.json`, one per 500
consecutive article ids (`k = (id - 1) // 500`), `{"<id>": {"<text>": "<value>"}}` with a
definition line's key led by a TAB (a page's text is stripped, so no text starts with one). The
value (`value`): the 90% clip's 16 hex where the text has no 80% clip, else `"<90% hex>,<80% hex>"`,
or `",<80% hex>"` with no 90% clip; the page script plays the one the reader's speed asks for
(`mark(..., both=True)`, the site's build; site decisions 204). Without `both` (the deck) an entry
holds the 90% clips alone, each as its hex, and a text with only an 80% clip is not marked. An
article's entry holds the names of the texts its page marks and of every form its tables can draw
(each paradigm form bare and after each frame: å, har, en, ei, et). The offline copy holds none
of them (the clips are not offline either).

The page reading follows the measurement's reader (`evidence/audio-measure/sitetexts.py`, 159's
measurement, 2026-11-01), written again here for the build: the same elements, the hover's peek
and the screen readers' readings dropped from each text.
"""
import gzip
import hashlib
import html
import json
import os
import re

#: The names file's first line, as `scripts/ordpar_audio_names.py` writes it: v1 has four columns
#: (the 90% clip only), v2 five (the 80% clip too; site decisions 204, the exporter's format now).
#: `HEADERS`: every first line the build reads, each with its number of columns
HEADER = "# ordpar audio names v1"
HEADER_V2 = "# ordpar audio names v2"
HEADERS = ((HEADER, 4), (HEADER_V2, 5))
#: Article ids to a names file
PER = 500
#: The names files' folder under `out/`, and the address the page script fetches
FOLDER = "audio"
#: A definition line's key in a names file: the text led by this (never the start of a text)
DEF = "\t"
#: The frames a table form can be drawn after (inflection.js: en, ei/en, et, å, har; ei/en is
#: voiced ei, the imperative's "!" dropped — the audio session's decisions 17)
FRAMES = ("", "å ", "har ", "en ", "ei ", "et ")
#: The tables' mark (module doc): the island's attribute, and its 64 characters, a form's frame bits
CELLS_ATTR = "data-a-cells"
CELL_CODE = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_"

_WS = re.compile(r"\s+")
_WORD = re.compile(r"\w")


def norm(text):
    """The text as a browser shows it: stripped, every run of whitespace one space."""
    return _WS.sub(" ", text or "").strip()


def file_of(aid):
    """The names file an article's names are in: 1-500 -> 0, 501-1000 -> 1, ..."""
    return (int(aid) - 1) // PER


_HEX = re.compile(r"[0-9a-f]{16}")


def _pair(v):
    """A stored value as `(90% hex or None, 80% hex or None)`: a line with no 80% clip is kept as
    its one name (hex, "-" or None), a line with one as the pair."""
    if isinstance(v, tuple):
        return v
    return (None if v in (None, "-") else v, None)


class Names(object):
    """The names file, read once: `get(text, aid, definition)` -> the 90% clip's 16 hex or None;
    `get_both(text, aid, definition)` -> `(90% hex or None, 80% hex or None)`."""

    def __init__(self, common=None, scoped=None, source=None, header=None):
        # (flag, text) -> hex or "-"; (flag, text, aid) -> hex or None; either as the pair
        # (h90 or None, h80 or None) where the line names an 80% clip
        self.common = common or {}
        self.scoped = scoped or {}
        self.source = source
        self.header = header

    @classmethod
    def read(cls, path):
        common, scoped, header, width = {}, {}, None, None
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                line = line.rstrip("\n")
                if not line:
                    continue
                if line.startswith("#"):
                    if header is None:
                        header = line
                        width = next((w for h, w in HEADERS if line.startswith(h)), None)
                        if width is None:
                            break
                    continue
                if width is None:
                    break
                parts = line.split("\t")
                if len(parts) != width or parts[1] not in ("d", "-"):
                    raise ValueError("%s:%d: not a names line: %r" % (path, n, line[:80]))
                text, flag, where, name = parts[:4]
                h80 = parts[4] if width == 5 else "-"
                for h in (name, h80):
                    if h != "-" and not _HEX.fullmatch(h):
                        raise ValueError("%s:%d: not a clip name: %r" % (path, n, h))
                if where == "*":
                    common[(flag, text)] = name if h80 == "-" else \
                        (None if name == "-" else name, h80)
                else:
                    scoped[(flag, text, int(where))] = (None if name == "-" else name) \
                        if h80 == "-" else (None if name == "-" else name, h80)
        if width is None:
            raise ValueError("%s: not an ordpar names file (its first line must start %s)"
                             % (path, " or ".join(repr(h) for h, _w in HEADERS)))
        return cls(common, scoped, path, header)

    def __len__(self):
        return len(self.common) + len(self.scoped)

    def _find(self, text, aid, definition):
        """The value of the first line found (`get`'s order), or None where none is."""
        key = norm(text)
        if not key:
            return None
        aid = None if aid is None else int(aid)
        order = ((("d", key, aid), ("-", key, aid)) if definition else (("-", key, aid),))
        for k in order:
            if aid is not None and k in self.scoped:
                return self.scoped[k]
        for k in ((("d", key), ("-", key)) if definition else (("-", key),)):
            if k in self.common:
                return self.common[k]
        return None

    def get(self, text, aid=None, definition=False):
        """The 90% clip's name. A definition line in article A is looked up as `d A`, then `- A`,
        then `d *`, then `- *`; any other text as `- A`, then `- *` (the exporter writes a `d`
        line only where a definition line's names differ, and an article's line only where its
        names do). The first line found decides; `-` there means no clip."""
        return _pair(self._find(text, aid, definition))[0]

    def get_both(self, text, aid=None, definition=False):
        """`(90% hex or None, 80% hex or None)`, by `get`'s order: the first line found decides
        both (site decisions 204)."""
        return _pair(self._find(text, aid, definition))


# --- reading a built page (the measurement's reader, for the build) ---------------------------

_TAG = {}


def _tag_re(tag):
    if tag not in _TAG:
        _TAG[tag] = re.compile(r"<(/?)%s\b[^>]*>" % tag)
    return _TAG[tag]


def balanced_end(s, start, tag):
    """The index just past the element of `tag` whose start tag begins at `start`."""
    depth = 0
    for m in _tag_re(tag).finditer(s, start):
        if m.group(0).endswith("/>"):
            continue
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.end()
    return len(s)


def drop_spans(s, cls_pat):
    """`s` with every <span> whose class matches `cls_pat` removed, contents and all."""
    pat = re.compile(r'<span class="[^"]*\b(?:%s)\b[^"]*"[^>]*>' % cls_pat)
    while True:
        m = pat.search(s)
        if not m:
            return s
        s = s[:m.start()] + s[balanced_end(s, m.start(), "span"):]


_ANY_TAG = re.compile(r"<[^>]+>")
#: peeks, hidden readings and (site decisions 187) the CEFR level box, which a set phrase's term
#: holds after its words: none of them is part of a text read aloud
_HIDDEN = r"ordbok-xpeek|sr-only|ordpar-visually-hidden|ordpar-level"


def visible(fragment):
    """The words a reader sees in an HTML fragment (peeks and hidden readings out)."""
    return html.unescape(_ANY_TAG.sub("", drop_spans(fragment, _HIDDEN)))


def inner(s, m, tag):
    """The inner HTML of the element whose start tag is match `m`."""
    end = balanced_end(s, m.start(), tag)
    close = s.rfind("</%s" % tag, m.end(), end)
    return s[m.end():close if close >= 0 else end]


_ARTICLE = re.compile(r'<div class="ordbok ordpar-article"[^>]*>')
_HW = re.compile(r'<(h1|p) class="ordpar-hw"[^>]*>')
_LEMMA = re.compile(r'<span class="ordbok-lemma">')
# a definition line and an example's quote: on the site the Norwegian of a pair carries
# `data-nosnippet` (site decisions 205, `article.NB_NOSNIPPET`); the deck's fragments do not
_DEF = re.compile(r'<span class="ordbok-def"(?: lang="nb")?(?: data-nosnippet)?>')
_COMP = re.compile(r'<div class="ordbok-sub ordpar-comp">')
_UNTR = re.compile(r'<div class="ordpar-untr"')
_LI = re.compile(r'<li><span(?: lang="nb")?(?: data-nosnippet)?>')
_EXPR = re.compile(r'<div class="ordbok-expr"(?: data-level="\w+")?>')   # its level: site decisions 188
_EXPR_ID = re.compile(r'\bid="x(\d+)-')
_TERM = re.compile(r'<span class="ordbok-expr-term"(?: lang="nb")?>')
_ISLAND = re.compile(r'<script type="application/json" id="ordpar-paradigm">(.*?)</script>', re.S)
_BR = re.compile(r";<br>")


def island_forms(island_text):
    """Every word form of a compact paradigm island (`slim.compact_paradigm`), in order, once."""
    try:
        data = json.loads(island_text)
    except ValueError:
        return []
    seen, out = set(), []
    for lem in data if isinstance(data, list) else []:
        for par in (lem[1:] if isinstance(lem, list) else []):
            for f in (par[1:] if isinstance(par, list) else []):
                if isinstance(f, str) and f.strip() and f not in seen:
                    seen.add(f)
                    out.append(f)
    return out


def table_code(forms, keys):
    """The tables' mark (module doc) for the island's `forms` (`island_forms`) and the article's
    entry `keys`: one character a form, trailing "0"s dropped; "" where no form is a key."""
    out = []
    for f in forms:
        v = 0
        for i, frame in enumerate(FRAMES):
            if norm(frame + f) in keys:
                v |= 1 << i
        out.append(CELL_CODE[v])
    return "".join(out).rstrip("0")


def table_keys(forms, code):
    """The keys the tables' mark `code` names for the island's `forms` (as `audio.js` reads it)."""
    keys = set()
    for f, c in zip(forms, code or ""):
        v = CELL_CODE.find(c)
        for i, frame in enumerate(FRAMES):
            if v > 0 and v >> i & 1:
                keys.add(norm(frame + f))
    return keys


def value(h90, h80):
    """An entry's value for a text's two clips (module doc): the 90% clip's hex where it has no
    80% one, else `"<h90>,<h80>"` (`",<h80>"` with no 90% clip); None where it has neither."""
    if not h80:
        return h90 or None
    return "%s,%s" % (h90 or "", h80)


def mark(page, aid, names, expr_ids=None, both=False):
    """The page with a `data-a` mark on each voiced element whose text has a clip (module doc),
    and the article's names-file entry `{key: hex}`. `expr_ids`: `{term: id}` for the page's set
    phrases (a block's id is read from its own `x<id>-` anchors first), so a set phrase's texts are
    named as that article's — an article-scoped fix is the only difference it makes. `both` (the
    site's build; site decisions 204): a text with either clip, the 90% or the 80%, is marked, and
    its entry's value names both (`value`); without it only the 90% clip counts, and the value is
    its hex (the deck's cards).
    -> (page, entry, counts)."""
    counts = {"head": 0, "spellings": 0, "groups": 0, "expr": 0, "def": 0, "def_lines": 0, "ex": 0, "cell_names": 0,
              "tables": 0, "table_forms": 0, "missing": 0, "collisions": 0}
    if both:
        counts.update({"with_80": 0, "only_80": 0})
    a = _ARTICLE.search(page)
    if not a or names is None:
        return page, {}, counts

    def look(text, where, definition=False):
        if not both:
            return names.get(text, where, definition=definition)
        h90, h80 = names.get_both(text, where, definition=definition)
        return value(h90, h80)
    a0 = a.start()
    art = page[a0:balanced_end(page, a0, "div")]
    inserts = []                 # (offset in art of a start tag's ">", the attribute)
    entry = {}
    expr_ids = expr_ids or {}

    def put(key, name, definition):
        k = (DEF if definition else "") + norm(key)
        if k in entry and entry[k] != name:
            counts["collisions"] += 1
            return
        if both and k not in entry and "," in name:
            counts["with_80"] += 1
            counts["only_80"] += name.startswith(",")
        entry[k] = name

    # the set phrases' blocks, each named with its own id
    blocks = []
    for m in _EXPR.finditer(art):
        end = balanced_end(art, m.start(), "div")
        block = art[m.start():end]
        im = _EXPR_ID.search(block)
        eid = int(im.group(1)) if im else None
        if eid is None:
            tm = _TERM.search(block)
            eid = expr_ids.get(norm(visible(inner(block, tm, "span")))) if tm else None
        blocks.append((m.start(), end, eid or aid))

    def owner(pos):
        for s, e, eid in blocks:
            if s <= pos < e:
                return eid
        return aid

    # the headword: its main form and each other spelling (site decisions 160); the ", " between
    # them is a `.ordbok-lemma` of its own (`ordbok_gen._head_lemmas`), passed over. Every lemma
    # group of the head, not only the `h1`: a group with its own word class is a `p.ordpar-hw`
    # after it (`article.py` `head_html`; *forutanelse* / *forutaning* 17213), its spellings
    # counted as `groups` (160's follow-up, 2026-11-03)
    first = True
    for g, h in enumerate(_HW.finditer(art)):
        hs = h.end()
        he = balanced_end(art, h.start(), h.group(1))
        for lm in _LEMMA.finditer(art, hs, he):
            text = visible(inner(art, lm, "span"))
            if not _WORD.search(text):
                continue
            name = look(text, aid)
            if name:
                inserts.append((lm.end() - 1, " data-a"))
                put(text, name, False)
                counts["head" if first else "groups" if g else "spellings"] += 1
            elif norm(text):
                counts["missing"] += 1
            first = False
    # the set phrases' terms
    for m in _TERM.finditer(art):
        text = visible(inner(art, m, "span"))
        name = look(text, owner(m.start()))
        if name:
            inserts.append((m.end() - 1, " data-a"))
            put(text, name, False)
            counts["expr"] += 1
        elif norm(text):
            counts["missing"] += 1
    # the definition lines: not a compound list's; on a translated page (root lang="en") a line
    # with no lang of its own is English (`slim.drop_redundant_lang`), unless it sits in the
    # untranslated set phrases' `ordpar-untr` (lang="nb")
    comp = [(m.start(), balanced_end(art, m.start(), "div")) for m in _COMP.finditer(art)]
    untr = [(m.start(), balanced_end(art, m.start(), "div")) for m in _UNTR.finditer(art)]
    root_en = ' lang="en"' in art[:80]
    for m in _DEF.finditer(art):
        if any(s <= m.start() < e for s, e in comp):
            continue
        if root_en and 'lang="nb"' not in m.group(0) and not any(s <= m.start() < e for s, e in untr):
            continue
        segs = _BR.split(drop_spans(inner(art, m, "span"), _HIDDEN))
        who, bits = owner(m.start()), ""
        for seg in segs:
            text = visible(seg)
            name = look(text, who, definition=True)
            if name:
                put(text, name, True)
                counts["def"] += 1
            elif norm(text):
                counts["missing"] += 1
            bits += "1" if name else "0"
        if "1" in bits:
            inserts.append((m.end() - 1, " data-a" if "0" not in bits else ' data-a="%s"' % bits))
            counts["def_lines"] += 1
    # the examples: the quote alone, without its explanation
    for m in _LI.finditer(art):
        quote = drop_spans(inner(art, m, "span"), r"ordbok-exexpl")
        text = visible(quote)
        name = look(text, owner(m.start()))
        if name:
            inserts.append((m.end() - 1, " data-a"))
            put(text, name, False)
            counts["ex"] += 1
        elif norm(text):
            counts["missing"] += 1
    # the inflection tables' forms, drawn in the browser: every form bare and after each frame
    isl = _ISLAND.search(art)
    if isl:
        forms = island_forms(isl.group(1))
        for f in forms:
            for frame in FRAMES:
                text = frame + f
                name = look(text, aid)
                if name and norm(text) not in entry:
                    entry[norm(text)] = name
                    counts["cell_names"] += 1
                    if both and "," in name:
                        counts["with_80"] += 1
                        counts["only_80"] += name.startswith(",")
        # the tables' mark (site decisions 170): which of those keys the entry holds, from any
        # source, as the script matched a cell against the whole entry
        code = table_code(forms, entry)
        if code:
            inserts.append((isl.start(1) - 1, ' %s="%s"' % (CELLS_ATTR, code)))
            counts["tables"] += 1
            counts["table_forms"] += sum(1 for c in code if c != "0")
    if not inserts:
        return page, entry, counts
    out, last = [], 0
    for pos, attr in sorted(inserts):
        out.append(art[last:pos])
        out.append(attr)
        last = pos
    out.append(art[last:])
    new_art = "".join(out)
    return page[:a0] + new_art + page[a0 + len(art):], entry, counts


# --- the site's marks by structure and its names in order (site decisions 156, P6 and P7) -----

_TAG_ANY = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9-]*)\b[^>]*>")
_SEMI_END = re.compile(r";\s*\Z")
_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
              "track", "wbr"}


def def_segments(inner_html):
    """A definition line's segments, split as `audio.js` splits it: at each `<br>` that is a
    child of the line itself and follows a text node ending in ";" (and white space). -> the
    segments' HTML, the ";" left at the end of each but the last."""
    segs, start, depth, prev_end = [], 0, 0, 0
    for m in _TAG_ANY.finditer(inner_html):
        close, name = m.group(1), m.group(2).lower()
        if name == "br" and not close and depth == 0:
            text = inner_html[prev_end:m.start()]
            if text and _SEMI_END.search(html.unescape(text)):
                segs.append(inner_html[start:m.start()])
                start = m.end()
        elif name not in _VOID_TAGS and not m.group(0).endswith("/>"):
            depth += -1 if close else 1
        prev_end = m.end()
    segs.append(inner_html[start:])
    return segs


def _seg_text(seg):
    """A segment's voiced text: what a reader sees, its closing ";" dropped (`audio.js` `place`)."""
    return norm(_SEMI_END.sub("", visible(seg)))


def mark_ordered(page, aid, names, expr_ids=None):
    """The site's marks (site decisions 156, P6, amending 159) and the article's names in order
    (P7). `audio.js` finds the voiced elements by structure — by the rules `mark` reads them
    with: each spelling of a headword line (`h1.ordpar-hw` or a later `p.ordpar-hw`) that holds a
    word, each set phrase's term, each Norwegian definition line outside a compound list (on a
    translated page only those tagged `nb` or inside `ordpar-untr`), each example's quote — so the
    page marks only the exceptions: `data-n` on a voiced element with no clip at all, and
    `data-a="101"` on a definition line only some of whose segments (split as `def_segments`)
    have one. A segment is named as `mark` names it (`look`, both clips, an article's own fix
    first; a set phrase's texts with its own id).

    -> (page, entry, ordered, counts): `entry` the article's names keyed by text, exactly as
    `mark(..., both=True)` gives them (the text-keyed names files, `write_files`); `ordered` the
    values of every button the page's marks make, in the order of the elements in the page (a
    definition line's segments in turn), then — where the tables have a mark (`data-a-cells`) —
    one object `{text: value}` of exactly the keys that mark names (`table_keys`). [] for an
    article with nothing voiced."""
    counts = {"head": 0, "spellings": 0, "groups": 0, "expr": 0, "def": 0, "def_lines": 0, "ex": 0,
              "cell_names": 0, "tables": 0, "table_forms": 0, "missing": 0, "collisions": 0,
              "with_80": 0, "only_80": 0, "no_clip": 0, "part_lines": 0, "slots": 0}
    a = _ARTICLE.search(page)
    if not a or names is None:
        return page, {}, [], counts

    def look(text, where, definition=False):
        h90, h80 = names.get_both(text, where, definition=definition)
        return value(h90, h80)
    a0 = a.start()
    art = page[a0:balanced_end(page, a0, "div")]
    inserts = []                 # (offset in art of a start tag's ">", the attribute)
    items = []                   # (offset of the element's start tag, [value or None, ...])
    entry = {}
    expr_ids = expr_ids or {}

    def put(key, name, definition):
        k = (DEF if definition else "") + norm(key)
        if k in entry and entry[k] != name:
            counts["collisions"] += 1
            return
        if k not in entry and "," in name:
            counts["with_80"] += 1
            counts["only_80"] += name.startswith(",")
        entry[k] = name

    blocks = []
    for m in _EXPR.finditer(art):
        end = balanced_end(art, m.start(), "div")
        block = art[m.start():end]
        im = _EXPR_ID.search(block)
        eid = int(im.group(1)) if im else None
        if eid is None:
            tm = _TERM.search(block)
            eid = expr_ids.get(norm(visible(inner(block, tm, "span")))) if tm else None
        blocks.append((m.start(), end, eid or aid))

    def owner(pos):
        for s, e, eid in blocks:
            if s <= pos < e:
                return eid
        return aid

    def one(m, text, who, kind):
        """A voiced element with one text: its value, or `data-n`."""
        name = look(text, who) if norm(text) else None
        if name:
            put(text, name, False)
            counts[kind] += 1
        else:
            inserts.append((m.end() - 1, " data-n"))
            counts["no_clip"] += 1
            counts["missing"] += bool(norm(text))
        items.append((m.start(), [name] if name else []))

    first = True
    for g, h in enumerate(_HW.finditer(art)):
        he = balanced_end(art, h.start(), h.group(1))
        for lm in _LEMMA.finditer(art, h.end(), he):
            text = visible(inner(art, lm, "span"))
            if not _WORD.search(text):
                continue
            one(lm, text, aid, "head" if first else "groups" if g else "spellings")
            first = False
    for m in _TERM.finditer(art):
        one(m, visible(inner(art, m, "span")), owner(m.start()), "expr")
    comp = [(m.start(), balanced_end(art, m.start(), "div")) for m in _COMP.finditer(art)]
    untr = [(m.start(), balanced_end(art, m.start(), "div")) for m in _UNTR.finditer(art)]
    root_en = ' lang="en"' in art[:80]
    for m in _DEF.finditer(art):
        if any(s <= m.start() < e for s, e in comp):
            continue
        if root_en and 'lang="nb"' not in m.group(0) and not any(s <= m.start() < e for s, e in untr):
            continue
        who, bits, vals = owner(m.start()), "", []
        for seg in def_segments(inner(art, m, "span")):
            text = _seg_text(seg)
            name = look(text, who, definition=True) if text else None
            if name:
                put(text, name, True)
                counts["def"] += 1
                vals.append(name)
            elif text:
                counts["missing"] += 1
            bits += "1" if name else "0"
        if "1" not in bits:
            inserts.append((m.end() - 1, " data-n"))
            counts["no_clip"] += 1
        else:
            counts["def_lines"] += 1
            if "0" in bits:
                inserts.append((m.end() - 1, ' data-a="%s"' % bits))
                counts["part_lines"] += 1
        items.append((m.start(), vals))
    for m in _LI.finditer(art):
        quote = drop_spans(inner(art, m, "span"), r"ordbok-exexpl")
        one(m, visible(quote), owner(m.start()), "ex")
    ordered = []
    for _pos, vals in sorted(items, key=lambda it: it[0]):
        ordered.extend(vals)
    counts["slots"] = len(ordered)
    isl = _ISLAND.search(art)
    if isl:
        forms = island_forms(isl.group(1))
        for f in forms:
            for frame in FRAMES:
                text = frame + f
                name = look(text, aid)
                if name and norm(text) not in entry:
                    entry[norm(text)] = name
                    counts["cell_names"] += 1
                    if "," in name:
                        counts["with_80"] += 1
                        counts["only_80"] += name.startswith(",")
        code = table_code(forms, entry)
        if code:
            inserts.append((isl.start(1) - 1, ' %s="%s"' % (CELLS_ATTR, code)))
            counts["tables"] += 1
            counts["table_forms"] += sum(1 for c in code if c != "0")
            ordered.append({k: entry[k] for k in sorted(table_keys(forms, code))})
    if not inserts:
        return page, entry, ordered, counts
    out, last = [], 0
    for pos, attr in sorted(inserts):
        out.append(art[last:pos])
        out.append(attr)
        last = pos
    out.append(art[last:])
    return page[:a0] + "".join(out) + page[a0 + len(art):], entry, ordered, counts


# --- the names files ------------------------------------------------------------------------

#: The names in order (site decisions 156, P7): `out/audio/o/<k>.<hash>.json`, the same split by 500 ids,
#: `{"<id>": [value, …, {text: value}]}` (`mark_ordered`). The page script reads these for a page
#: marked by structure; a page marked as before (bare `data-a`) still reads `out/audio/<k>.json`
ORDERED = "o"
#: Whether the build also writes the text-keyed files (`out/audio/<k>.json`): a page from a build
#: before the ordered names, still open in a tab or held by an installed copy until it updates,
#: reads only those (with the script it came with). Off since the push after the first that carried
#: the names in order (site decisions 156): such a page plays nothing until it is reloaded
TEXT_KEYED = False
#: Where a whole build keeps the text-keyed files while `TEXT_KEYED` is off: the gitignored
#: `ordpar/.build/`, never published, read by the tests as the reference the names in order are
#: checked against (`test_ordpar_browser_ordered156.py`)
TEXT_KEYED_KEPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".build",
                               "audio-text-keyed")


#: The names in order are named by their content (site decisions 156, the files Worker):
#: `<k>.<hash>.json`, the hash the first HASH_LEN hex digits of the file's SHA-256, so a file never
#: changes under its name and the script's map (`names_map`) names exactly the files of its build
HASH_LEN = 10
_ORDERED_NAME = re.compile(r"(\d+)\.([0-9a-f]{%d})\.json" % HASH_LEN)
_ANY_NAME = re.compile(r"(\d+)(?:\.[0-9a-f]{%d})?\.json" % HASH_LEN)


def content_hash(blob):
    """A names file's hash in its name: the first HASH_LEN hex digits of its bytes' SHA-256."""
    return hashlib.sha256(blob).hexdigest()[:HASH_LEN]


def ordered_name(k, blob):
    """The file name of the names in order for block `k` with the bytes `blob`: `<k>.<hash>.json`."""
    return "%d.%s.json" % (k, content_hash(blob))


def names_map(out):
    """The map the shipped script carries (site decisions 156): a list whose item `k` is the hash
    of `out/audio/o/<k>.<hash>.json`, '' for a block with no file; [] when there are none. Read
    from the folder as it stands, so a partial build's map names the files it left alone too."""
    folder = os.path.join(out, FOLDER, ORDERED)
    got = {}
    if os.path.isdir(folder):
        for n in os.listdir(folder):
            m = _ORDERED_NAME.fullmatch(n)
            if m:
                got[int(m.group(1))] = m.group(2)
    return [got.get(k, "") for k in range(max(got) + 1)] if got else []


def ordered_path(out, k):
    """The path of block `k`'s names in order in `out`, or None when the build wrote none."""
    h = (names_map(out) + [""] * (k + 1))[k]
    return os.path.join(out, FOLDER, ORDERED, "%d.%s.json" % (k, h)) if h else None


def write_ordered(out, entries, replace):
    """Write `out/audio/o/<k>.<hash>.json` from `entries` (`{aid: ordered}`, `mark_ordered`; an
    empty list removes the article), as `write_files` writes the text-keyed ones, each file named
    by its content (`ordered_name`) and every other file of its block removed. -> `measure_files`
    of that folder."""
    return write_files(out, entries, replace, sub=ORDERED)


def _dump(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def write_files(out, entries, replace, sub=None):
    """Write `out/audio/<k>.json` from `entries` (`{aid: {key: hex}}`; an empty entry removes the
    article). `replace` (a whole build): every file is written afresh and one no article fills
    is removed; otherwise (`--ids`, `--limit`) each file touched is read and only the built
    articles' entries change. `sub`: a folder under `out/audio/` instead (`ORDERED`, the names in
    order, `write_ordered`), whose files are named by their content (`<k>.<hash>.json`; a block's
    other files, and one named `<k>.json` by an earlier build, are removed). -> {"files", "bytes",
    "gzip", "articles", "names"}."""
    folder = os.path.join(out, FOLDER, *([sub] if sub else []))
    hashed = sub == ORDERED
    groups = {}
    for aid, e in entries.items():
        groups.setdefault(file_of(aid), {})[str(aid)] = e
    os.makedirs(folder, exist_ok=True)
    pattern = _ANY_NAME if hashed else re.compile(r"(\d+)\.json")
    present = {}                                   # k -> the block's file names in the folder
    for n in os.listdir(folder):
        m = pattern.fullmatch(n)
        if m:
            present.setdefault(int(m.group(1)), []).append(n)
    if replace:
        for k, names in present.items():
            if k not in groups:
                for n in names:
                    os.remove(os.path.join(folder, n))
    for k, got in groups.items():
        olds = sorted(present.get(k, []))
        have = {}
        if not replace and olds:
            # a partial build: the block's newest file as it stands (a hashed name before a bare one)
            src = sorted(olds, key=lambda n: (n.count(".") < 2, n))[0]
            try:
                with open(os.path.join(folder, src), encoding="utf-8") as f:
                    have = json.load(f)
            except ValueError:
                have = {}
        have.update(got)
        have = {i: e for i, e in have.items() if e}
        name = None
        if have:
            blob = _dump(have).encode("utf-8")
            name = ordered_name(k, blob) if hashed else "%d.json" % k
            with open(os.path.join(folder, name), "wb") as f:
                f.write(blob)
        for n in olds:
            if n != name:
                os.remove(os.path.join(folder, n))
    return measure_files(out, sub)


def _names_in(e):
    """How many names an entry holds: a text-keyed one's keys; an ordered one's values and its
    tables' keys."""
    if isinstance(e, list):
        return sum(len(x) if isinstance(x, dict) else 1 for x in e)
    return len(e)


def measure_files(out, sub=None):
    """The names files' count and size as they stand in `out/audio/` (or `out/audio/<sub>/`)."""
    folder = os.path.join(out, FOLDER, *([sub] if sub else []))
    files = raw = gz = arts = n = 0
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if not (_ORDERED_NAME if sub == ORDERED else re.compile(r"\d+\.json")).fullmatch(name):
                continue
            with open(os.path.join(folder, name), "rb") as f:
                blob = f.read()
            files += 1
            raw += len(blob)
            gz += len(gzip.compress(blob, 9, mtime=0))
            d = json.loads(blob.decode("utf-8"))
            arts += len(d)
            n += sum(_names_in(e) for e in d.values())
    return {"files": files, "bytes": raw, "gzip": gz, "articles": arts, "names": n}
