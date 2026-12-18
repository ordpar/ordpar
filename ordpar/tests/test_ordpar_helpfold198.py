"""Site decisions 198: the Help page's sections, each folded under its heading and closed when the
page opens — the source side (`sitegen/about.py` `help_page`) and the built page.

Pins:

* **The folds** — every `## ` section of `ordpar/help.md` (read at test time) is in exactly one
  `<details class="ordpar-help-fold">`, none with `open`; the fold's `<summary>` holds the section's
  `<h2>` and nothing else, its id the one `about.slug` gives the heading (`reading-an-article`,
  `settings`, `pronunciation`, `cefr-levels`, unchanged); every block of the section's body is in
  its fold and nothing else is (the unfolded rendering, `about.render` without `fold`, split at its
  `<h2>`s, gives each fold's body exactly); the title stays outside every fold, and no fold sits in
  another (one level).
* **Only Help** — About, More, Coming, Thanks and the three change lists render without a fold,
  in `about` and on the built pages.
* **The style and the script** — the fold's rules in `page.PAGE_CSS`, as the lab gave them, with
  nothing that hides a closed fold's body (no `display:none`, `hidden` or `content-visibility` on a
  fold), so Find on the page opens it; `shell.js` `openHelpFold`/`wireHelpFolds`, wired from
  `start`, on load, on `hashchange` and on a click on a link to the address in the bar; both reach
  the built page through the sheet and the script it links (`/site/ordpar.css`, `/site/ordpar.js`).

The built half reads `ordpar/out/` (`ORDPAR_TEST_OUT` another, such as a copy of an older build) and
is skipped without a build. In a browser: `test_ordpar_browser_helpfold198.py`. Stdlib unittest.
"""
import html
import os
import re
import sys
import unittest
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo
sys.path.insert(0, ROOT)
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ROOT, "ordpar", "out")

from ordpar.sitegen import about, page  # noqa: E402


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builtpage  # noqa: E402  (a built page written out in full: site decisions 156)


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return builtpage.text(f.name, f.read())


def _built(*parts):
    path = os.path.join(OUT, *parts)
    return _read(path) if os.path.exists(path) else None


HELP_MD = _read(ROOT, "ordpar", "help.md")
SHELL_JS = _read(ROOT, "ordpar", "site", "shell.js")
#: the section headings, from help.md itself (its leading comment dropped)
HEADS = [b[3:].strip() for b in about._COMMENT.sub("", HELP_MD, count=1).split("\n\n")
         if b.strip("\n").startswith("## ")]
IDS = ["reading-an-article", "settings", "pronunciation", "cefr-levels"]
#: the lab's rules (helpfold.html, `?lay=fold&open=none&lev=1&mk=tri&toc=0`), compacted as the sheet
#: writes them
RULES = [
    ".ordpar-help-fold{border-bottom:1px solid var(--ordpar-border)}",
    ".ordpar-help-fold>summary{cursor:pointer;padding:.45em 0}",
    ".ordpar-help-fold>summary h2{margin:0}",
    ".ordpar-help-fold[open]{padding-bottom:.6em}",
    ".ordpar-help-fold>summary h2{display:inline}",
    ".ordpar-help-fold>summary::marker{color:var(--ordpar-accent)}",
]


def _norm(s):
    return " ".join(s.split())


class _Folds(HTMLParser):
    """The folds of a body: per `<details>`, its attributes, its `<summary>`'s inner markup, the
    markup after the summary, its depth among folds; and the text outside every fold."""

    def __init__(self, src):
        super().__init__(convert_charrefs=False)
        self.src, self.folds, self.stack, self.outside = src, [], [], []
        self.summary_at = None
        self._lines = [0]
        for line in src.split("\n"):
            self._lines.append(self._lines[-1] + len(line) + 1)
        self.feed(src)
        self.close()

    def _pos(self):
        line, col = self.getpos()
        return self._lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        at = self._pos()
        end = at + len(self.get_starttag_text())
        if tag == "details":
            fold = {"attrs": dict(attrs), "depth": len(self.stack), "start": end}
            self.folds.append(fold)
            self.stack.append(fold)
        elif tag == "summary" and self.stack:
            self.summary_at = end

    def handle_endtag(self, tag):
        at = self._pos()
        if tag == "summary" and self.stack and self.summary_at is not None:
            fold = self.stack[-1]
            fold["summary"] = self.src[self.summary_at:at]
            fold["body_start"] = at + len("</summary>")
            self.summary_at = None
        elif tag == "details" and self.stack:
            fold = self.stack.pop()
            fold["body"] = self.src[fold.get("body_start", fold["start"]):at]

    def handle_data(self, data):
        if not self.stack and data.strip():
            self.outside.append(data.strip())


def _article(page_html):
    """The built prose page's `<article class="ordpar-about">` inner markup, after its `<h1>`."""
    m = re.search(r'<article class="ordpar-about">\n<h1>.*?</h1>\n(.*?)\n</article>', page_html, re.S)
    return m.group(1) if m else None


class Source(unittest.TestCase):

    def setUp(self):
        self.title, self.body = about.help_page()

    def test_a_the_headings_are_the_four(self):
        self.assertEqual([about.slug(about._plain_words(h)) for h in HEADS], IDS)

    def test_b_each_section_in_one_closed_fold(self):
        check_folds(self, self.body)

    def test_c_the_body_is_the_unfolded_one_regrouped(self):
        text = about._COMMENT.sub("", HELP_MD, count=1)
        _t, flat = about.render(text.strip("\n") + "\n", what="help.md", ids=True)
        check_bodies(self, self.body, flat)

    def test_d_the_title_stays_outside(self):
        self.assertEqual(self.title, "Help")
        self.assertNotIn("<h1", self.body)

    def test_e_no_other_page_folds(self):
        # the About page itself (`about.page`) needs the build's numbers: its built page is checked
        # below (`Built.test_d`)
        pages = {name: getattr(about, name)() for name in (
            "more_page", "coming_page", "changes_page", "library_changes_page", "deck_changes_page")}
        pages["privacy_page"] = about.privacy_page(draft=True)
        for name, (_t, body) in pages.items():
            self.assertNotIn("ordpar-help-fold", body, name)
            self.assertNotIn("<details", body, name)

    def test_f_fold_needs_ids(self):
        with self.assertRaises(ValueError):
            about.render("# T\n\n## A\n\nx\n", fold=True)


class Style(unittest.TestCase):

    def test_a_the_lab_rules_in_the_sheet(self):
        css = page.PAGE_CSS
        for rule in RULES:
            self.assertIn(rule, css)

    def test_b_nothing_hides_a_fold(self):
        rules = re.findall(r"([^{}]*ordpar-help-fold[^{}]*)\{([^}]*)\}", page.PAGE_CSS)
        self.assertEqual(len(rules), len(RULES))
        for sel, decl in rules:
            for bad in ("display:none", "content-visibility", "visibility:hidden"):
                self.assertNotIn(bad, decl.replace(" ", ""), sel)

    def test_c_the_script(self):
        s = SHELL_JS
        self.assertIn("function openHelpFold(hash)", s)
        self.assertIn("function wireHelpFolds()", s)
        body = re.search(r"function wireHelpFolds\(\) \{(.*?)\n  \}", s, re.S).group(1)
        self.assertIn("if (!doc.querySelector('details.ordpar-help-fold')) { return; }", body)
        self.assertIn("addEventListener('hashchange'", body)
        self.assertIn("doc.addEventListener('click'", body)
        self.assertIn("openHelpFold(global.location.hash);", body)
        opener = re.search(r"function openHelpFold\(hash\) \{(.*?)\n  \}", s, re.S).group(1)
        self.assertIn("d.open = true;", opener)
        self.assertIn("el.scrollIntoView();", opener)
        start = re.search(r"function start\(\) \{(.*?)\n  \}", s, re.S).group(1)
        self.assertIn("wireHelpFolds();", start)


def check_folds(tc, body):
    p = _Folds(body)
    tc.assertEqual(len(p.folds), len(IDS))
    tc.assertEqual(p.outside, [])                   # Help has no lead before its first section
    for fold, hid, head in zip(p.folds, IDS, HEADS):
        tc.assertEqual(fold["attrs"].get("class"), "ordpar-help-fold")
        tc.assertNotIn("open", fold["attrs"], hid)
        tc.assertEqual(fold["depth"], 0, hid)
        tc.assertEqual(fold["summary"], '<h2 id="%s">%s</h2>' % (hid, about._inline(head)))
        tc.assertNotIn("<details", fold["body"], hid)
    for hid in IDS:
        tc.assertEqual(body.count('id="%s"' % hid), 1, hid)
    tc.assertEqual(body.count("<h2"), len(IDS))


def check_bodies(tc, body, flat):
    """Each fold's body is exactly the unfolded rendering's section body."""
    parts = re.split(r'<h2 id="[^"]+">.*?</h2>', flat)
    tc.assertEqual(_norm(parts[0]), "")
    p = _Folds(body)
    tc.assertEqual(len(parts) - 1, len(p.folds))
    for fold, want in zip(p.folds, parts[1:]):
        tc.assertEqual(_norm(fold["body"]), _norm(want))
        tc.assertTrue(_norm(want))


HELP = _built("help", "index.html")


@unittest.skipIf(HELP is None, "no build in %s" % OUT)
class Built(unittest.TestCase):

    def test_a_the_folds(self):
        art = _article(HELP)
        self.assertIsNotNone(art)
        check_folds(self, art)

    def test_b_the_body_is_help_page(self):
        art = _article(HELP)
        _t, body = about.help_page()
        self.assertEqual(_norm(art), _norm(body))
        text = about._COMMENT.sub("", HELP_MD, count=1)
        _t, flat = about.render(text.strip("\n") + "\n", what="help.md", ids=True)
        check_bodies(self, art, flat)

    def test_c_the_sheet_and_the_script_it_links(self):
        css = re.search(r'<link rel="stylesheet" href="/site/(ordpar\.css)\?v=[0-9a-f]+">', HELP)
        js = re.search(r'<script src="/site/(ordpar\.js)\?v=[0-9a-f]+" defer></script>', HELP)
        self.assertTrue(css and js)
        sheet = _built("site", css.group(1))
        script = _built("site", js.group(1))
        self.assertIsNotNone(sheet)
        self.assertIsNotNone(script)
        for rule in RULES:
            self.assertIn(rule, sheet)
        self.assertIn("function openHelpFold(hash)", script)
        self.assertIn("wireHelpFolds();", script)

    def test_d_no_other_prose_page_folds(self):
        seen = 0
        for name in ("about", "more", "coming", "changes", "dictionary-changes", "deck-changes",
                     "thanks", "privacy", "survey"):
            built = _built(name, "index.html")
            if built is None:
                continue
            seen += 1
            self.assertNotIn("ordpar-help-fold", built, name)
            self.assertNotIn("<details", _article(built) or "", name)
        self.assertGreaterEqual(seen, 4)


if __name__ == "__main__":
    unittest.main()
