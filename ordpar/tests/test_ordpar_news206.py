# -*- coding: utf-8 -*-
"""Site decisions 194, 206: the front page's announcement box, the source and the build side.

* **The file** (`ordpar/news.md`, `sitegen/news.py` `parse`): its key `2026-11`, its heading and
  its two paragraphs, word for word; the box's markup (`box`): the `aside` with `data-news`, the
  heading, one `<p class="ordpar-news-text">` a paragraph, the three links and the two italics, the
  close button, and the script straight after the box. A malformed file stops the build.
* **An empty file** (only its comment) draws nothing: `front_page` returns the page unchanged, and
  the front page `build_index.copy_shell` writes is byte for byte the one it writes from a
  `search.html` without the marker (both into a scratch folder, over a copy of the built `site/`).
* **Over the built site** (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names): the box on `/`,
  once, with the file's words, in the main before the results; on no other page (the search page
  `/bm-en/`, 404, the prose pages, the personal pages, an article page, a word page); the box's
  rules in the shell pages' sheet; the Privacy page's line on the stored announcements, in the list
  of what stays on the device, after the install offer's note.

Fails on the build before 206 (`ORDPAR_TEST_OUT` the deploy clone): no box, no line on the
Privacy page. The browser side: `test_ordpar_browser_news206.py`. Stdlib unittest.
"""
import html
import html.parser
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORDPAR = os.path.join(ROOT, "ordpar")
sys.path.insert(0, ROOT)
sys.path.insert(0, ORDPAR)
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")

from ordpar.sitegen import news, slim, about  # noqa: E402

KEY = "2026-11"
HEADING = "November 2026"
PARAS_MD = [
    "We translated 5,828 more articles into English in November. By the end of November, 27,701 of "
    "Bokmålsordboka's 94,203 articles were translated. [Read more](/dictionary-changes/)",
    "Every article now also has a suggested [CEFR level](/help/#cefr-levels), from A1 for a beginner "
    "to C for an advanced learner. To show it after the headword, turn on *CEFR level after the "
    "headword* in [Settings](/settings/#article), or choose the preset *For learners*.",
]
PARAS_TEXT = [
    "We translated 5,828 more articles into English in November. By the end of November, 27,701 of "
    "Bokmålsordboka's 94,203 articles were translated. Read more",
    "Every article now also has a suggested CEFR level, from A1 for a beginner to C for an advanced "
    "learner. To show it after the headword, turn on CEFR level after the headword in Settings, or "
    "choose the preset For learners.",
]
LINKS = ["/dictionary-changes/", "/help/#cefr-levels", "/settings/#article"]
ITALICS = ["CEFR level after the headword", "For learners"]
PRIVACY_LINE = "which announcements on the front page you have closed, so that they stay closed;"
INSTALL_ITEM_END = "that it was shown in this visit);"
#: built pages that must not carry the box (relative to the build's root)
OTHER_PAGES = ["bm-en/index.html", "404.html", "about/index.html", "help/index.html",
               "more/index.html", "privacy/index.html", "settings/index.html",
               "favourites/index.html", "history/index.html", "bm-en/8608/index.html",
               "bm-en/båt/index.html", "dictionary-changes/index.html"]


class _Box(html.parser.HTMLParser):
    """The announcement box's parts in a page: the aside's attributes, the heading's and each
    paragraph's text, the links, the italics, and what follows the aside's end."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.boxes, self.depth, self.cur = [], 0, None
        self.after = []          # the first start tag after each box's end
        self._want_after = False
        self.where = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self._want_after:
            self.after.append((tag, a))
            self._want_after = False
        if tag == "aside" and "ordpar-news" in (a.get("class") or "").split():
            self.cur = {"attrs": a, "heading": "", "paras": [], "links": [], "em": [], "close": None}
            self.depth = 1
            return
        if self.cur is None:
            return
        if tag == "aside":
            self.depth += 1
        cls = (a.get("class") or "").split()
        if tag == "h2":
            self.where = "heading"
        elif tag == "p" and "ordpar-news-text" in cls:
            self.cur["paras"].append("")
            self.where = "p"
        elif tag == "a":
            self.cur["links"].append(a.get("href"))
        elif tag == "em":
            self.cur["em"].append("")
            self.where_em = True
        elif tag == "button":
            self.cur["close"] = a.get("aria-label")

    def handle_endtag(self, tag):
        if self.cur is None:
            return
        if tag == "aside":
            self.depth -= 1
            if not self.depth:
                self.boxes.append(self.cur)
                self.cur = None
                self._want_after = True
        elif tag in ("h2", "p"):
            self.where = None
        elif tag == "em":
            self.where_em = False

    def handle_data(self, data):
        if self.cur is None:
            return
        if self.where == "heading":
            self.cur["heading"] += data
        elif self.where == "p":
            self.cur["paras"][-1] += data
        if getattr(self, "where_em", False):
            self.cur["em"][-1] += data


def boxes_in(text):
    p = _Box()
    p.feed(text)
    p.close()
    return p


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def built(rel):
    path = os.path.join(OUT, *rel.split("/"))
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return builtpage.text(path, f.read())


class TheFile(unittest.TestCase):
    def test_news_md_read(self):
        n = news.parse(news.read_source())
        self.assertEqual(n, {"key": KEY, "heading": HEADING, "paragraphs": PARAS_MD})

    def test_the_box_drawn(self):
        markup = news.box(news.parse(news.read_source()))
        b = boxes_in(markup)
        self.assertEqual(len(b.boxes), 1)
        box = b.boxes[0]
        self.assertEqual(box["attrs"].get("data-news"), KEY)
        self.assertEqual(box["attrs"].get("aria-labelledby"), "ordpar-news-title")
        self.assertEqual(box["heading"], HEADING)
        self.assertEqual(box["paras"], PARAS_TEXT)
        self.assertEqual(box["links"], LINKS)
        self.assertEqual(box["em"], ITALICS)
        self.assertEqual(box["close"], "Close this announcement")
        self.assertIn('id="ordpar-news-title"', markup)
        self.assertEqual(b.after[0][0], "script")       # the script straight after the box
        self.assertIn("'ordpar-news-'", markup)

    def test_a_malformed_file_stops(self):
        for bad in ("heading: X\n\nText.\n", "key: 2026-11\n\nText.\n", "key: 2026-11\nheading: X\n",
                    "key: 2026 11\nheading: X\n\nText.\n", "Text first.\n\nkey: a\nheading: b\n"):
            with self.assertRaises(ValueError, msg=bad):
                news.parse("<!-- c -->\n" + bad)

    def test_an_empty_file_draws_nothing(self):
        for empty in ("", "<!-- only the comment -->\n", "<!-- a\ncomment -->\n\n\n"):
            self.assertIsNone(news.parse(empty))
            self.assertEqual(news.box(news.parse(empty)), "")
        src = open(os.path.join(ORDPAR, "site", "search.html"), encoding="utf-8").read()
        self.assertIn(news.MARKER, src)
        self.assertEqual(news.front_page(src, source="<!-- nothing -->\n"), src)
        # through the build's comment stripping: the marker leaves no trace
        without = re.sub(r"[ \t]*" + re.escape(news.MARKER) + r"[ \t]*\n", "", src)
        self.assertEqual(slim.strip_html(news.front_page(src, source="")), slim.strip_html(without))


class TheFrontPageUnchangedWithoutNews(unittest.TestCase):
    """`copy_shell` into a scratch folder: an empty `news.md` gives the front page a `search.html`
    without the marker gives, byte for byte."""

    def test_byte_identical(self):
        site_out = os.path.join(OUT, "site")
        if not os.path.isdir(site_out):
            self.skipTest("no built site/ under %s" % OUT)
        import build_index
        tmp = tempfile.mkdtemp(prefix="news206-")
        saved = (news.SOURCE, build_index.SITE)
        try:
            pages = {}
            for run, (source, site) in {"empty": ("empty", None), "today": (None, "plain")}.items():
                out = os.path.join(tmp, run)
                shutil.copytree(site_out, os.path.join(out, "site"))
                if source == "empty":
                    empty = os.path.join(tmp, "news-empty.md")
                    with open(empty, "w", encoding="utf-8") as f:
                        f.write("<!-- nothing to announce -->\n")
                    news.SOURCE = empty
                else:
                    news.SOURCE = saved[0]
                if site == "plain":
                    plain = os.path.join(tmp, "site-plain")
                    shutil.copytree(saved[1], plain)
                    p = os.path.join(plain, "search.html")
                    with open(p, encoding="utf-8") as f:
                        s = f.read()
                    s = re.sub(r"[ \t]*<!--[^\n]*-->[ \t]*\n(?=[ \t]*" + re.escape(news.MARKER) + ")", "", s)
                    s = re.sub(r"[ \t]*" + re.escape(news.MARKER) + r"[ \t]*\n", "", s)
                    self.assertNotIn(news.MARKER, s)
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(s)
                    build_index.SITE = plain
                else:
                    build_index.SITE = saved[1]
                build_index.copy_shell(out, about.SAMPLE)
                with open(os.path.join(out, "index.html"), "rb") as f:
                    pages[run] = f.read()
            self.assertNotIn(b"ordpar-news", pages["empty"])
            self.assertEqual(pages["empty"], pages["today"])
        finally:
            news.SOURCE, build_index.SITE = saved
            shutil.rmtree(tmp, ignore_errors=True)


class TheBuiltSite(unittest.TestCase):
    def page(self, rel):
        text = built(rel)
        if text is None:
            self.skipTest("no built %s under %s" % (rel, OUT))
        return text

    def test_the_words_on_the_front_page(self):
        text = self.page("index.html")
        b = boxes_in(text)
        self.assertEqual(len(b.boxes), 1, "the front page carries %d announcement boxes" % len(b.boxes))
        box = b.boxes[0]
        self.assertEqual(box["attrs"].get("data-news"), KEY)
        self.assertEqual(box["heading"], HEADING)
        self.assertEqual(box["paras"], PARAS_TEXT)
        self.assertEqual(box["links"], LINKS)
        self.assertEqual(box["em"], ITALICS)
        self.assertEqual(box["close"], "Close this announcement")
        self.assertEqual(b.after[0][0], "script")
        # in the main, before the results
        main = text[text.index('id="ordpar-main"'):]
        self.assertLess(main.index('class="ordpar-news"'), main.index("data-ordpar-results"))
        self.assertNotIn(news.MARKER, text)

    def test_only_on_the_front_page(self):
        seen = 0
        for rel in OTHER_PAGES:
            text = built(rel)
            if text is None:
                continue
            seen += 1
            self.assertNotIn('class="ordpar-news"', text, rel)
            self.assertNotIn(news.MARKER, text, rel)
        if not seen:
            self.skipTest("no built pages under %s" % OUT)
        self.assertGreaterEqual(seen, 8)

    def test_the_sheet(self):
        css = self.page("site/shell-pages.css")
        for rule in (".ordpar-news", ".ordpar-news-close", ".ordpar-news-sign",
                     "body:has([data-ordpar-results]:not(:empty)) .ordpar-news",
                     "html.ordpar-compact .ordpar-news"):
            self.assertIn(rule, css)
        # site decisions 206: a small gap between two paragraphs of one announcement
        self.assertRegex(css, r"\.ordpar-news-text\s*\+\s*\.ordpar-news-text\s*\{[^}]*margin-top:\s*0?\.4rem")

    def test_the_privacy_line(self):
        with open(os.path.join(ORDPAR, "privacy.md"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn(INSTALL_ITEM_END + " " + PRIVACY_LINE, src)
        text = self.page("privacy/index.html")
        plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text)))
        self.assertIn(INSTALL_ITEM_END + " " + PRIVACY_LINE, plain)
        # in the list of what stays on the device, before "Delete stored data"'s paragraph
        self.assertLess(plain.index(PRIVACY_LINE), plain.index("To delete what is stored"))


if __name__ == "__main__":
    unittest.main()
