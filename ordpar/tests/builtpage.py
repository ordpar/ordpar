# -*- coding: utf-8 -*-
"""A built page as the tests read it: written out in full again (site decisions 156, the savings
package's part A).

The builds write every page packed (`ordpar/sitegen/slim.py` `pack`): attribute values that need no
quotes without them, the head's elements on one line, no `</head>`, `</body>` or `</html>`. A test
that looks for markup in a built page reads it through `full` (or `read`), so it can name what it
means in the usual form — `class="ordbok-def"`, `<link rel="manifest" href="/manifest.webmanifest">`
— whichever way the build wrote it: every bare value double-quoted again, a line break between the
head's elements, and the three end tags back. What `pack` takes away for good (a nested
`data-nosnippet`, an input's `type="text"`, a form's `method="get"`) is not put back; a test of
those reads the page as written.

The builds also write every class in its short name (part B, `ordpar/sitegen/classes.py`): `full`
gives each its long name again — `class="ordbok-def"`, not `class=d` — and reads a link to a script
or sheet in short names, `/site/c/ordpar.js?v=…`, as `/site/ordpar.js?v=…` (its `?v=` the short
copy's), so a test names classes and files as the code does. A test of the short names themselves
reads the page as written. Pure string work, no I/O but `read`.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from ordpar.sitegen import slim  # noqa: E402
from ordpar.sitegen import classes  # noqa: E402

#: An attribute in a start tag: a quoted one (group 1, left as it is, so nothing inside a value is
#: read as an attribute) or a bare one (groups 2-4)
_ATTR = re.compile(r"""(\s[^\s"'>/=]+=(?:"[^"]*"|'[^']*'))|(\s)([^\s"'>/=]+)=([^\s"'=<>`]+)(?=[\s>]|/>|\Z)""")


def _quote(name, tag):
    return _ATTR.sub(lambda m: m.group(1) or '%s%s="%s"' % (m.group(2), m.group(3), m.group(4)), tag)


def full(page):
    """`page` with its quotes, its head's line breaks and its end tags as a page written in full
    has them, its classes in their long names and its links to the scripts and sheets at their long
    addresses (the module doc). A page written in full in long names comes back unchanged."""
    page = classes.long_page(page).replace(classes.SHORT_URL, "/site/")
    if "</head>" in page:
        return page
    page = slim._edit_tags(page, _quote)
    m = re.search(r"<head>(.*?)(?:</head>|(?=<body[\s>]))", page, re.S)
    if m:
        head = m.group(0)
        # a line break after each tag of the head itself (never inside a script's text) that a
        # tag follows directly
        ends = [e for _s, e, n, _a, _b, close in slim._tags(head)
                if close or n not in ("script", "style", "title")]
        out, last = [], 0
        for e in ends:
            if head.startswith("<", e):
                out.append(head[last:e] + "\n")
                last = e
        out.append(head[last:])
        new = "".join(out)
        if not head.endswith("</head>"):
            new = new.rstrip("\n") + "\n</head>\n"
        page = page[:m.start()] + new + page[m.end():]
    if "</body>" not in page and "<body" in page:
        page = page.rstrip("\n") + "\n</body>\n</html>\n"
    return page


def text(path, content):
    """`content`, read from `path`, through `full` where `path` is an HTML page."""
    return full(content) if str(path).endswith(".html") else content


def read(*parts):
    """The file at `os.path.join(*parts)`, read through `full`."""
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return full(f.read())
