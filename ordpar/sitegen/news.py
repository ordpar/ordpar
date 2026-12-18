# -*- coding: utf-8 -*-
"""The front page's announcement box (site decisions 194, 206).

One hand-written file, `ordpar/news.md`, holds the announcement; `build_index.copy_shell` draws it
into the front page (`/`, and so the offline copy's front page) in place of the marker
`<!--ORDPAR_NEWS-->` in `site/search.html`, and into no other page. The file's form (after its
leading comment, which is dropped):

    key: 2026-11
    heading: November 2026

    A paragraph in the site's Markdown: *italics*, **bold**, [words](/address/).

    Another paragraph.

`key` names the announcement: the box carries it as `data-news`, and its close × remembers
`ordpar-news-<key>` = `closed` in `localStorage`, so a new announcement (a new key) shows again on a
device that closed the last one. Letters, digits and hyphens only. A file holding nothing after its
comment draws no box, and the front page is then byte for byte what it is without this feature (the
marker's line goes with the other comments, `slim.strip_html`).

The box is in the markup, so a reader without scripts and a search engine see it. The script after
it (`SCRIPT`) removes a closed box before it is painted, and wires the ×: a press removes the box and
stores the key; from the keyboard, focus goes on to the search box (`#ordpar-q`). The look is
`shell.css` `.ordpar-news`, which also hides the box while a search is drawn on the page and in the
compact layout for a pop-up.
"""
import html
import io
import os
import re

from ordpar.sitegen import about as about_mod

SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "news.md")
#: the marker in `site/search.html` the box replaces, on the front page only
MARKER = "<!--ORDPAR_NEWS-->"
#: the `localStorage` key's prefix; the key is this + the announcement's key
STORAGE_PREFIX = "ordpar-news-"
CLOSE_LABEL = "Close this announcement"

_KEY = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9-]*\Z")
_FIELD = re.compile(r"\A(key|heading):[ \t]*(.*?)\s*\Z")

SIGN = ('<svg class="ordpar-news-sign" viewBox="0 0 20 20" aria-hidden="true" focusable="false">'
        '<circle cx="10" cy="10" r="8.6" fill="none" stroke="currentColor" stroke-width="1.6"/>'
        '<circle cx="10" cy="5.9" r="1.2" fill="currentColor"/>'
        '<path d="M10 9v6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>')
CROSS = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">'
         '<path d="M3.5 3.5l9 9M12.5 3.5l-9 9" stroke="currentColor" stroke-width="1.8" '
         'stroke-linecap="round"/></svg>')

#: The box's script, inline straight after the box so that it runs before the box is painted (the
#: site sends no Content Security Policy; the shell pages carry inline scripts already). Its
#: comments are dropped from the published page (`slim.strip_js`).
SCRIPT = """(function () {
  'use strict';
  // the close x: a press removes the box and remembers its key, so a closed announcement stays
  // closed and a new one (another data-news) shows; a closed box is removed before it is painted
  var box = document.querySelector('.ordpar-news[data-news]');
  if (!box) { return; }
  var key = '%s' + box.getAttribute('data-news');
  try { if (localStorage.getItem(key) === 'closed') { box.parentNode.removeChild(box); return; } } catch (e) {}
  var x = box.querySelector('.ordpar-news-close');
  if (!x) { return; }
  x.addEventListener('click', function () {
    var keys = false;
    try { keys = x.matches(':focus-visible'); } catch (e) {}
    box.parentNode.removeChild(box);
    try { localStorage.setItem(key, 'closed'); } catch (e) {}
    // from the keyboard: on to the search box
    var q = keys && document.getElementById('ordpar-q');
    if (q) { q.focus(); }
  });
}());""" % STORAGE_PREFIX


def read_source(path=None):
    path = path or SOURCE
    if not os.path.isfile(path):
        return ""
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def parse(text):
    """`news.md`'s text -> None (nothing after the comment) or {key, heading, paragraphs}, the
    paragraphs as their Markdown. A malformed file stops the build with what is wrong."""
    body = about_mod._COMMENT.sub("", text, count=1).replace("\r\n", "\n").strip("\n")
    if not body.strip():
        return None
    blocks = [b.strip("\n") for b in re.split(r"\n[ \t]*\n", body) if b.strip()]
    fields = {}
    for line in blocks[0].split("\n"):
        m = _FIELD.match(line.strip())
        if not m:
            raise ValueError("news.md: the first block must be the lines 'key: …' and "
                             "'heading: …', not %r" % line)
        if m.group(1) in fields:
            raise ValueError("news.md: %r given twice" % m.group(1))
        fields[m.group(1)] = m.group(2)
    for name in ("key", "heading"):
        if not fields.get(name):
            raise ValueError("news.md: no %r" % name)
    if not _KEY.match(fields["key"]):
        raise ValueError("news.md: the key %r has more than letters, digits and hyphens"
                         % fields["key"])
    paras = [" ".join(l.strip() for l in b.split("\n")) for b in blocks[1:]]
    if not paras:
        raise ValueError("news.md: a heading with no paragraph")
    return {"key": fields["key"], "heading": fields["heading"], "paragraphs": paras}


def box(news):
    """The box's markup, the box and its script, for `news` (`parse`'s), indented as the front
    page's main; "" for None."""
    if not news:
        return ""
    lines = ['<aside class="ordpar-news" data-news="%s" aria-labelledby="ordpar-news-title">'
             % html.escape(news["key"], quote=True),
             "    " + SIGN,
             '    <div class="ordpar-news-body">',
             '      <h2 class="ordpar-news-title" id="ordpar-news-title">%s</h2>'
             % about_mod._inline(news["heading"])]
    for p in news["paragraphs"]:
        lines.append('      <p class="ordpar-news-text">%s</p>' % about_mod._inline(p))
    lines += ["    </div>",
              '    <button class="ordpar-news-close" type="button" aria-label="%s">%s</button>'
              % (html.escape(CLOSE_LABEL, quote=True), CROSS),
              "  </aside>",
              "  <script>\n" + SCRIPT + "\n  </script>"]
    return "\n".join(lines)


def front_page(page_html, source=None):
    """The front page's HTML with the announcement in place of `MARKER` (left for `slim` to drop
    when there is none). `source`: `news.md`'s text (default: the file)."""
    news = parse(read_source() if source is None else source)
    return page_html.replace(MARKER, box(news), 1) if news else page_html
