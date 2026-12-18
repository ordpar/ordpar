# -*- coding: utf-8 -*-
"""The site's class names, short (site decisions 156, the savings package's part B, P1).

Every page, script and stylesheet the site publishes names its classes by the one map in
`classmap.json` beside this file: `ordpar-l-en` is written `a`, `ordbok-def` `d`, … — one or two
letters, the most frequent names the shortest. The map is applied at WRITE time only, as
`slim.pack` is: the renderer, `page.shipped` and everything the Anki deck reads (`deck/assets.py`
takes the sources) keep the long names, so a test of a render in memory, and the deck, see the
names as written in the code.

**The map is stable.** A name keeps its short form for good; a class new to the site gets the next
free short name (`python ordpar/sitegen/classes.py add NAME …`), so a build never renames what an
earlier one shipped. A short name is never reused, and never equals a long one.

**Kept long** (`keep`, `keep_prefixes` in the map file): names the scripts also use as something
other than a class — `ordpar` and `mini` (a setting's value), `nightMode` (the deck's), the ids
that are also classes on one page, the storage keys, the lock name and the export format that are
also classes — and the families of class names a script builds from a value (`theme.js`'s
`'ordpar-defs-' + v`, `inflection.js`'s `'ordpar-infl--' + table`), which no map could follow.
`ordbok` and `sr-only` are mapped: every script's use of each is a class (2026-12-06, the cut's
regular expressions and two class tests). `ordpar-main`, the class and the id of every page's
`<main>`, is mapped as a class only (`ids_too`).

**What is renamed, and where** (`page`, `js`, `css`):

* a page: each token of every `class` attribute (outside `<script>` and `<style>` bodies), the
  inline scripts and styles, and every link to a script or sheet under `/site/` —
  `/site/ordpar.js?v=<hash>` becomes `/site/c/ordpar.js?v=<hash of that file>`;
* a script: every whole token inside its string, template and regular-expression literals (never
  an identifier, never a token after `#`, never a part of a longer token such as
  `data-ordpar-eyecue` or `ordpar-option-`), and its own links to other scripts;
* a sheet: every `.name` in a selector (never in a declaration, a string or a `url(…)`).

**The short files live apart.** The scripts and sheets in short names are written to
`out/site/c/` (`build_site.write_assets`); `out/site/` keeps them in long names, for a page an
earlier build wrote (a browser's cached copy, a tab left open) that links `/site/<file>`: GitHub
Pages serves the newest file at a path whatever its `?v=`, so a page in long names must never
meet a sheet in short ones (the changeover, `ordpar/docs/build-site.md`). The scripts read a
fetched page in either set of names (`lookup.js` `ownClasses`, from `/site/classmap.json`).

**The build fails** (`ClassMapError`) on a class token that is neither in the map nor kept, on a
page id or a script's id lookup that names a mapped class (the id would be left long and the
script's string renamed), and on a script that assembles a mapped name from a literal prefix
(`'ordpar-x-' + v`).

Pure string work, no I/O but `load` and the command line.
"""
import hashlib
import json
import os
import re
import sys

if __package__ in (None, ""):          # run as a script: `python ordpar/sitegen/classes.py …`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from ordpar.sitegen import slim     # noqa: E402
else:
    from . import slim

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_PATH = os.path.join(HERE, "classmap.json")
#: The folder under `out/site/` the short scripts and sheets are written to, and its URL
SHORT_DIR = "c"
SHORT_URL = "/site/%s/" % SHORT_DIR
#: Where the build publishes the map for the scripts (`lookup.js` reads it when a fetched page is
#: in the other set of names)
PUBLISHED_URL = "/site/classmap.json"

_LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_ALNUM = _LETTERS + "0123456789"
_SHORT_RE = re.compile(r"[A-Za-z][A-Za-z0-9]?\Z")


class ClassMapError(ValueError):
    pass


def short_name(i):
    """The `i`-th short name: `a` … `Z` (52), then `aa`, `ab`, … `a9`, `ba`, …"""
    if i < len(_LETTERS):
        return _LETTERS[i]
    i -= len(_LETTERS)
    if i >= len(_LETTERS) * len(_ALNUM):
        raise ClassMapError("no short name left")
    return _LETTERS[i // len(_ALNUM)] + _ALNUM[i % len(_ALNUM)]


class ClassMap:
    """The map file read: `map` long -> short (in the order the names were given), `keep` the names
    kept long, `keep_prefixes` the families kept long, `not_classes` the literal prefixes (exactly as
    written) a script assembles something other than a class from (an id, a file name), reviewed;
    `ids_too` the mapped classes that are also an element's id (`<main id="ordpar-main"
    class="ordpar-main …">`), reviewed: the id stays long on the page, and a script's literal that
    names it as an id (`getElementById('ordpar-main')`) is left long."""

    def __init__(self, data):
        self.data = data
        self.map = dict(data["map"])
        self.keep = frozenset(data.get("keep", ()))
        self.keep_prefixes = tuple(data.get("keep_prefixes", ()))
        self.not_classes = tuple(data.get("not_classes", ()))
        self.ids_too = frozenset(data.get("ids_too", ()))
        self.long = {s: l for l, s in self.map.items()}
        self._validate()

    def _validate(self):
        if len(self.long) != len(self.map):
            raise ClassMapError("classmap.json: two names share a short form")
        for l, s in self.map.items():
            if not _SHORT_RE.match(s):
                raise ClassMapError("classmap.json: %r is not a short name (for %r)" % (s, l))
            if len(l) <= 2:
                raise ClassMapError("classmap.json: %r is too short to be a long name" % l)
            if self.kept(l):
                raise ClassMapError("classmap.json: %r is both mapped and kept long" % l)
        for k in self.ids_too:
            if k not in self.map:
                raise ClassMapError("classmap.json: %r in ids_too is not mapped" % k)
        for k in self.keep:
            if k in self.long:
                raise ClassMapError("classmap.json: kept name %r is also a short name" % k)

    def kept(self, tok):
        return tok in self.keep or tok.startswith(self.keep_prefixes)

    def known(self, tok):
        return tok in self.map or tok in self.long or self.kept(tok)

    def next_free(self, n=1):
        used = set(self.long)
        out, i = [], 0
        while len(out) < n:
            s = short_name(i)
            if s not in used:
                out.append(s)
                used.add(s)
            i += 1
        return out


def load(path=MAP_PATH):
    with open(path, encoding="utf-8") as f:
        return ClassMap(json.load(f))


_CURRENT = None


def current():
    """The committed map, read once."""
    global _CURRENT
    if _CURRENT is None:
        _CURRENT = load()
    return _CURRENT


def name(long_name):
    """`long_name` as the published pages write it (itself when kept long or unknown)."""
    return current().map.get(long_name, long_name)


def names(long_name):
    """Both forms of a class, for a reader of a built page: (long, short) or (long,)."""
    s = name(long_name)
    return (long_name, s) if s != long_name else (long_name,)


def published_json(cmap=None):
    """`/site/classmap.json`: the map, long -> short, as the scripts read it, and the mapped classes
    that are also ids (`ids_too`, which a test's script names as ids too)."""
    cmap = cmap or current()
    return json.dumps({"map": cmap.map, "ids_too": sorted(cmap.ids_too)}, ensure_ascii=False,
                      separators=(",", ":"), sort_keys=True)


# --------------------------------------------------------------------------- tokens in text

#: A run of name characters inside a literal or a value; a token is renamed only as a whole run
_RUN = re.compile(r"\\.|#[\w-]*|[A-Za-z_][\w-]*|[\w-]+", re.S)


#: In a regular expression: a pattern over the site's class names, `ordpar-(a|b)` (`js`)
_NAME_PATTERN = re.compile(r"(ordpar|ordbok|mini)-\(([^()]*)\)")

#: Inside a literal: the code before a quoted id (a template literal holding code, as a test's
#: script sends to the page: `` `document.getElementById('ordpar-main')` ``)
_ID_INSIDE = re.compile(r"""(?:getElementById\(|\.id\s*=\s*)\\?['"]\Z""")


def _rename_runs(text, mapping, ids=()):
    """`text` with every whole run that is a key of `mapping` replaced (an escape `\\x` and a run
    after `#` are skipped; so is a run in `ids` quoted after `getElementById(` or `.id =`)."""
    def one(m):
        t = m.group(0)
        if t in ids and _ID_INSIDE.search(text, 0, m.start()):
            return t
        return mapping.get(t, t)
    return _RUN.sub(one, text)


def _runs(text):
    for m in _RUN.finditer(text):
        t = m.group(0)
        if t[0] not in "\\#" and (t[0].isalpha() or t[0] == "_"):
            yield m.start(), t


# --------------------------------------------------------------------------- scripts

def literal_spans(src):
    """The literals of a script: [(start, end, kind)] with kind 'str' (quotes included), 'tpl' (a
    template literal's text between its backtick or `}` and its `${` or backtick) or 're' (a
    regular expression, slashes and flags included). Comments are skipped. The same reading of a
    script as `slim.strip_js`."""
    spans, i, n = [], 0, len(src)
    prev = None
    braces = []
    while i < n:
        c = src[i]
        if c in " \t\r\n":
            i += 1
            continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0:
                raise slim.StripError("unterminated comment")
            i = j + 2
            continue
        if c in "'\"":
            j = slim._skip_string(src, i)
            spans.append((i, j, "str"))
            i, prev = j, ("v",)
            continue
        if c == "`" or (c == "}" and braces and braces[-1] == "`"):
            if c == "}":
                braces.pop()
            j, opened = slim._template_part(src, i + 1)
            spans.append((i, j, "tpl"))
            i = j
            if opened:
                braces.append("`")
                prev = ("p", "{")
            else:
                prev = ("v",)
            continue
        if c == "/":
            regex = (prev is None or (prev[0] == "p" and prev[1] not in ")]}")
                     or (prev[0] == "w" and prev[1] in slim._REGEX_AFTER_WORD))
            if regex:
                j = slim._skip_regex(src, i)
                spans.append((i, j, "re"))
                i, prev = j, ("v",)
                continue
        m = slim._WORD.match(src, i)
        if m:
            i, prev = m.end(), ("w", m.group(0))
            continue
        if c in "+-" and src.startswith(c + c, i):
            i, prev = i + 2, ("v",)
            continue
        if c == "{":
            braces.append("{")
        elif c == "}" and braces:
            braces.pop()
        i, prev = i + 1, ("p", c)
    return spans


#: Code just before a string literal that makes it an id, a `for`, an ARIA reference or a storage
#: key — never a class
_ID_BEFORE = re.compile(r"""(?:getElementById\(|\.id\s*=|\.htmlFor\s*=|\.name\s*=|"""
                        r"""setAttribute\(\s*['"](?:id|for|name|aria-[a-z]+)['"]\s*,|"""
                        r"""(?:get|set|remove)Item\()\s*\Z""")
#: Asset links inside a script or a page value: `/site/<file>.js|css`, with its `?v=` if any
_ASSET = re.compile(r"/site/(?!%s/)([\w./-]+\.(?:js|css))(?![\w-])(\?v=[0-9a-f]{10})?" % SHORT_DIR)


def js(text, assets=None, cmap=None, where="script", strict=True):
    """A script in short names: every whole mapped token inside its literals renamed, and its links
    to other scripts and sheets under `/site/` pointed at their short copies (`assets(url)` -> the
    short file's `?v=` hash). Raises ClassMapError on a literal that names a mapped class as an id
    (`getElementById('x')`, `.id = 'x'`) and on a literal prefix of a mapped name that the code
    completes (`'ordpar-x-' + v`) — unless the prefix is kept long or reviewed (`not_classes`) —
    on a regular expression that matches mapped names by a pattern (`/^ordpar-(exeye|nbo)/`), and on
    a name the script uses as a class (`script_classes`) that is neither mapped nor kept.
    `strict` False: no check, only the renaming (a test's own script, `tests/browser/harness.py`)."""
    cmap = cmap or current()
    spans = literal_spans(text)
    out, last, problems = [], 0, []
    for k, (a, b, kind) in enumerate(spans):
        lit = text[a:b]
        if kind == "str":
            body = lit[1:-1]
            before = text[max(0, a - 80):a]
            after = text[b:b + 3]
            as_id = body in cmap.map and _ID_BEFORE.search(before)
            if as_id and body in cmap.ids_too:
                continue                                # the id, left long (`ids_too`)
            if as_id:
                problems.append("%s: %r used as an id or a key (…%s)" % (where, body, before[-40:].strip()))
            joined_after = after.lstrip().startswith("+")
            if joined_after and body and not body[-1].isspace():
                piece = body.split()[-1] if body.split() else ""
                if piece.endswith("-") and not _ID_BEFORE.search(before) and _completes(piece, cmap):
                    problems.append("%s: %r + … builds a mapped class name (…%s)"
                                    % (where, piece, (before[-30:] + lit).strip()))
        elif kind == "re":
            # a pattern over class names (`/^ordpar-(exeye|nbo)/`): each family it names must stay long
            for m in _NAME_PATTERN.finditer(lit):
                for alt in m.group(2).split("|"):
                    prefix = m.group(1) + "-" + alt.replace("?:", "")
                    if any(l.startswith(prefix) for l in cmap.map):
                        problems.append("%s: the pattern %s matches mapped class names (%s…): keep the "
                                        "family long (keep_prefixes)" % (where, lit[:60], prefix))
        new = _rename_runs(lit, cmap.map, cmap.ids_too)
        if assets is not None:
            new = _assets_in(new, assets, where)
        if new != lit:
            out.append(text[last:a])
            out.append(new)
            last = b
    unknown = sorted(t for t in script_classes(text) if not cmap.known(t)) if strict else ()
    if not strict:
        problems = []
    if unknown:
        problems.append("%s: class names in no map: %s (add them: python ordpar/sitegen/classes.py "
                        "add NAME …)" % (where, ", ".join(unknown)))
    if problems:
        raise ClassMapError("; ".join(problems))
    if not out:
        return text
    out.append(text[last:])
    return "".join(out)


def _completes(piece, cmap):
    """Whether the literal prefix `piece` (`'ordpar-x-'`) starts a mapped long name and is not a
    reviewed or kept family."""
    if piece.startswith(cmap.keep_prefixes) or piece in cmap.not_classes:
        return False
    return any(l.startswith(piece) for l in cmap.map)


def _assets_in(text, assets, where):
    def one(m):
        url = "/site/" + m.group(1)
        if m.group(2):
            h = assets(url)
            if not h:
                raise ClassMapError("%s: no short copy of %s to link" % (where, url))
            return SHORT_URL + m.group(1) + "?v=" + h
        return SHORT_URL + m.group(1)
    return _ASSET.sub(one, text)


def script_classes(text):
    """The class names a script names AS classes, by what it does with them: every token in a
    `class="…"` (or `class='…'`, `class=\\"…\\"`) inside a literal, every `.name` inside a literal
    that reads as a selector, and every token of a string literal handed to `classList.add`,
    `remove`, `toggle`, `contains`, `replace` or assigned to `className`; and a token in the
    site's own forms (`ordpar-…`, `ordbok-…`, `mini-…`, `is-…`) handed to an `add`, `remove`,
    `toggle` or `contains` of any name (`cl.toggle('ordpar-emph-no', …)` on the `<html>` element's
    list). -> set of names."""
    found = set()
    spans = literal_spans(text)
    for a, b, kind in spans:
        lit = text[a:b]
        for m in re.finditer(r"""class=\\?["']([^"'\\]*)""", lit):
            for t in m.group(1).split():
                n = re.match(r"\??(-?[A-Za-z_][\w-]*)", t)    # `class="?x"?` in a regex
                if n:
                    found.add(n.group(1))
        for m in re.finditer(r"(?<![\w$])\.([A-Za-z_][\w-]*-[\w-]*)", lit):
            found.add(m.group(1))
        if kind == "str":
            before = text[max(0, a - 40):a]
            if re.search(r"(?:classList\.(?:add|remove|toggle|contains|replace)\(\s*|className\s*[+]?=\s*)\Z",
                         before) or re.search(r"classList\.(?:add|remove|replace)\([^()]*,\s*\Z", before):
                found.update(lit[1:-1].split())
            elif re.search(r"\.(?:add|remove|toggle|contains)\(\s*\Z", before):
                found.update(t for t in lit[1:-1].split() if _OWN_FORM.match(t))
    return found


#: A name in the site's own forms of class name (`script_classes`)
_OWN_FORM = re.compile(r"(?:ordpar|ordbok|mini|is|has)-[\w-]*[\w]\Z")


# --------------------------------------------------------------------------- sheets

def selector_spans(css):
    """The selector preludes of a stylesheet: [(start, end)] — the text before each `{` that opens
    a rule (not an at-rule's, nor a keyframe's), comments, strings and `url(…)` excluded from the
    scan but not from the span."""
    spans = []
    i, n = 0, len(css)
    start = 0
    stack = []                      # 'rules' | 'decl' | 'frames'
    while i < n:
        c = css[i]
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "'\"":
            i = slim._skip_string(css, i)
            continue
        if css.startswith("url(", i):
            j = css.find(")", i)
            i = n if j < 0 else j + 1
            continue
        if c == "{":
            prelude = css[start:i].strip()
            inside = stack[-1] if stack else "rules"
            if prelude.startswith("@"):
                word = re.match(r"@([\w-]+)", prelude)
                word = word.group(1).lower() if word else ""
                if word.endswith("keyframes"):
                    stack.append("frames")
                elif word in ("media", "supports", "layer", "container", "document", "scope",
                              "starting-style"):
                    stack.append("rules")
                else:
                    stack.append("decl")
            elif inside == "frames":
                stack.append("decl")
            else:
                spans.append((start, i))
                stack.append("decl")
            start = i + 1
        elif c == "}":
            if stack:
                stack.pop()
            start = i + 1
        elif c == ";":
            start = i + 1
        i += 1
    return spans


#: A class in a selector (`.x`, `a.x`, `html.x .y`) — every `.` before a name, since a selector
#: holds no other (a number never starts with a letter); a string is matched whole so that an
#: attribute selector's value is left alone
_SEL_CLASS = re.compile(r"""\.(-?[_a-zA-Z][\w-]*)|"[^"]*"|'[^']*'""")


def css_classes(css):
    found = set()
    for a, b in selector_spans(css):
        for m in _SEL_CLASS.finditer(css, a, b):
            if m.group(1):
                found.add(m.group(1))
    return found


def css(text, cmap=None, where="sheet"):
    """A stylesheet in short names: every `.name` of a selector renamed; a selector's class that is
    neither mapped nor kept raises ClassMapError, and so does `[class…]` naming a mapped name."""
    cmap = cmap or current()
    out, last, unknown = [], 0, set()
    for a, b in selector_spans(text):
        pre = text[a:b]
        if "[class" in pre:
            for m in re.finditer(r"\[class[~|^$*]?=\s*[\"']?([^\"'\]]*)", pre):
                v = m.group(1)
                if not cmap.kept(v) and any(l.startswith(v) or l == v for l in cmap.map):
                    unknown.add("[class…=%s]" % v)

        def one(m):
            if not m.group(1):
                return m.group(0)
            t = m.group(1)
            if t in cmap.map:
                return "." + cmap.map[t]
            if not cmap.known(t):
                unknown.add(t)
            return m.group(0)
        new = _SEL_CLASS.sub(one, pre)
        if new != pre:
            out.append(text[last:a])
            out.append(new)
            last = b
    if unknown:
        raise ClassMapError("%s: class names in no map: %s (add them: python ordpar/sitegen/classes.py "
                            "add NAME …)" % (where, ", ".join(sorted(unknown))))
    if not out:
        return text
    out.append(text[last:])
    return "".join(out)


# --------------------------------------------------------------------------- pages

_CLASS_ATTR = re.compile(r"""(\sclass=)(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")
_ID_ATTR = re.compile(r"""\sid=(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")
_URL_ATTR = re.compile(r"""(\s(?:src|href)=)(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")
_TYPE_ATTR = re.compile(r"""\stype=(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")


def _value(m, first):
    for g in (first, first + 1, first + 2):
        if m.group(g) is not None:
            return m.group(g), g
    return None, None


def _requote(prefix, value, g, first):
    if g == first:
        return '%s"%s"' % (prefix, value)
    if g == first + 1:
        return "%s'%s'" % (prefix, value)
    return prefix + value


def page(html, assets=None, cmap=None, where="page"):
    """A page in short names (`page` of the module doc): every `class` token renamed, the inline
    scripts (`js`) and styles (`css`) too, and every link to a script or sheet under `/site/` made
    a link to its short copy (`assets(url)` -> its `?v=` hash; a link without `?v=` keeps none).
    Idempotent: a page already in short names comes back as it is. Raises ClassMapError on a class
    token in no map and on an id that is a mapped class's long name."""
    cmap = cmap or current()
    out, last = [], 0
    unknown, ids = set(), set()
    raw_open = None
    for start, end, tag_name, a0, a1, close in slim._tags(html):
        if close:
            if raw_open and tag_name == raw_open[0]:
                body_start, kind = raw_open[1], raw_open[2]
                body = html[body_start:start]
                if kind and body.strip():
                    new = (js(body, assets, cmap, where + " <script>") if kind == "js"
                           else css(body, cmap, where + " <style>"))
                    if new != body:
                        out.append(html[last:body_start])
                        out.append(new)
                        last = start
                raw_open = None
            continue
        attrs = html[a0:a1]
        new_attrs = attrs
        m = _CLASS_ATTR.search(attrs)
        if m:
            v, g = _value(m, 2)
            toks = v.split()
            for t in toks:
                if t not in cmap.map and not cmap.known(t):
                    unknown.add(t)
            nv = " ".join(cmap.map.get(t, t) for t in toks) if toks else v
            if nv != v:
                new_attrs = new_attrs[:m.start()] + _requote(m.group(1), nv, g, 2) + new_attrs[m.end():]
        mi = _ID_ATTR.search(new_attrs)
        if mi:
            iv, _g = _value(mi, 1)
            if iv in cmap.map and iv not in cmap.ids_too:
                ids.add(iv)
        if "/site/" in new_attrs:
            def url_one(mu):
                uv, ug = _value(mu, 2)
                if not uv or not uv.startswith("/site/"):
                    return mu.group(0)
                nu = _assets_in(uv, assets, where) if _ASSET.match(uv) and _ASSET.match(uv).end() == len(uv) \
                    else uv
                return mu.group(0) if nu == uv else _requote(mu.group(1), nu, ug, 2)
            new_attrs = _URL_ATTR.sub(url_one, new_attrs)
        if new_attrs != attrs:
            out.append(html[last:a0])
            out.append(new_attrs)
            last = a1
        if tag_name in ("script", "style"):
            kind = None
            if tag_name == "style":
                kind = "css"
            elif " src=" not in attrs:
                mt = _TYPE_ATTR.search(attrs)
                tv = _value(mt, 1)[0] if mt else None
                if not tv or tv.lower() in ("text/javascript", "module", "application/javascript"):
                    kind = "js"
            raw_open = (tag_name, end, kind)
    if unknown:
        raise ClassMapError("%s: class names in no map: %s (add them: python ordpar/sitegen/classes.py "
                            "add NAME …)" % (where, ", ".join(sorted(unknown))))
    if ids:
        raise ClassMapError("%s: ids that are mapped class names: %s (keep them long in classmap.json)"
                            % (where, ", ".join(sorted(ids))))
    if not out:
        return html
    out.append(html[last:])
    return "".join(out)


def long_page(html, cmap=None):
    """A built page with its class tokens in their long names again — for a test or a reader that
    names classes as the code does. Scripts and links are left as they are."""
    cmap = cmap or current()

    def fn(_name, tag):
        m = _CLASS_ATTR.search(tag)
        if not m:
            return tag
        v, g = _value(m, 2)
        nv = " ".join(cmap.long.get(t, t) for t in v.split())
        return tag if nv == v else tag[:m.start()] + _requote(m.group(1), nv, g, 2) + tag[m.end():]
    return slim._edit_tags(html, fn)


def class_tokens(html):
    """Every token of every `class` attribute of a page, in order (outside raw text)."""
    out = []
    for _s, _e, _n, a0, a1, close in slim._tags(html):
        if close:
            continue
        m = _CLASS_ATTR.search(html[a0:a1])
        if m:
            out.extend(_value(m, 2)[0].split())
    return out


# --------------------------------------------------------------------------- the site's files

class ShortAssets:
    """The short copies of the site's scripts and sheets, made from their long text: `text(url)` the
    copy's text (its own links to other files pointed at their short copies, recursively), `hash(url)`
    its `?v=` (the first ten hex digits of its SHA-1, as `page.asset`). `long_text(url)` gives a
    file's text as `out/site/` has it (`page.shipped` in the build); `from_dir(out)` reads both from
    a built `out/site/c/` instead (the index build, which runs after the article build)."""

    def __init__(self, long_text=None, short_dir=None, cmap=None):
        self.long_text = long_text
        self.short_dir = short_dir
        self.cmap = cmap or current()
        self._text, self._hash = {}, {}

    @classmethod
    def from_dir(cls, out):
        return cls(short_dir=os.path.join(out, "site", SHORT_DIR))

    def text(self, url):
        if self.short_dir:
            if url not in self._text:
                with open(os.path.join(self.short_dir, url[len("/site/"):]), encoding="utf-8") as f:
                    self._text[url] = f.read()
            return self._text[url]
        src = self.long_text(url)
        key = (url, src)                    # the long text decides: a switch (`page.set_survey`)
        if key not in self._text:           # that changes it makes a new short copy
            if url.endswith(".css"):
                self._text[key] = css(src, self.cmap, url)
            else:
                self._text[key] = js(src, self.hash, self.cmap, url)
        return self._text[key]

    def hash(self, url):
        if self.short_dir:
            if url not in self._hash:
                p = os.path.join(self.short_dir, url[len("/site/"):])
                if not os.path.exists(p):
                    return None
                with open(p, "rb") as f:
                    self._hash[url] = hashlib.sha1(f.read()).hexdigest()[:10]
            return self._hash[url]
        key = (url, self.long_text(url))
        if key not in self._hash:
            self._hash[key] = hashlib.sha1(self.text(url).encode("utf-8")).hexdigest()[:10]
        return self._hash[key]

    __call__ = hash


# --------------------------------------------------------------------------- the command line

def _add(names, path=MAP_PATH):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    cmap = ClassMap(data)
    new = [n for n in names if n not in cmap.map and not cmap.kept(n)]
    for n, s in zip(new, cmap.next_free(len(new))):
        data["map"].append([n, s])
        print("%s -> %s" % (n, s))
    ClassMap(data)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(data))
    return new


def dumps(data):
    """The map file's text: one entry to a line, so a change shows as lines added."""
    lines = ["{"]
    for key in ("about", "keep", "keep_prefixes", "not_classes", "ids_too"):
        if key in data:
            lines.append("%s: %s," % (json.dumps(key), json.dumps(data[key], ensure_ascii=False)))
    lines.append('"map": [')
    lines.append(",\n".join(json.dumps(e, ensure_ascii=False) for e in data["map"]))
    lines.append("]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        print("usage: classes.py add NAME …     give each new class the next free short name\n"
              "       classes.py show NAME …    a name's short form")
        return 0
    if argv[0] == "add":
        _add(argv[1:])
        return 0
    if argv[0] == "show":
        for n in argv[1:]:
            print("%s -> %s" % (n, name(n)))
        return 0
    print("unknown command %r" % argv[0])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
