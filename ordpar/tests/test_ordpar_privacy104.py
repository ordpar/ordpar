# -*- coding: utf-8 -*-
"""Site decisions 104's box, item 5 (2026-10-23): the privacy page, `/privacy/`, its own page linked
from every footer and from About — built from `ordpar/privacy.md` (`sitegen/about.py`
`privacy_page`, the About page's Markdown subset) behind one switch, `sitegen/chrome.py` `PRIVACY`,
off until Robin has approved the words. Brief:
`docs/sessions/2026-09-19-ordpar-site-review/evidence/brief-receiver-26-62-104-2026-10-23.md` § 3.
Stdlib unittest, pure Python.

What it pins:

* **The draft renders** (title, the brief's sections) and is **refused while a `[[…]]`
  placeholder is left** — the build cannot publish an unfilled legal sentence; filled, it renders.
  Since site decisions 166 (2026-11-05) the page's text follows the switches (`[if counting]`,
  `[if reports]`, `about.privacy_text`): the classes here read it with BOTH ON (`ALL_ON`), the page
  the decisions-104 review saw; the other cases are `test_ordpar_privacy166.py`'s. No placeholder is
  left since the receiver's address was filled (2026-11-05), so the refusal is shown on a copy
  with one put back.
* **Its numbers are the code's**: two seconds (`VISIBLE_MS`), five minutes after the day
  (`GRACE`), 15 minutes between the offline copy's update checks (`offline.js` `EVERY`); and the
  Settings buttons it names are the strings the settings page shows. The numbers of the earlier
  design (40 characters, 30 days, three times, 100 pages within 10 minutes) are gone from the page
  and from the code (site decisions 104, 2026-11-30).
* **The redraft of 2026-10-23** (the independent review, decisions 104): no placeholder is left
  (Robin's name and contact filled 2026-10-23, the receiver's address 2026-11-05), no `[[CHECK` or
  `[[LEGAL`; the
  sentences that rest on a code change stand on it — the search in the fragment (`lookup.js`
  `searchUrl`), a visit that carries nothing but its kind (`events.js` `message`), nothing kept
  under Global Privacy Control (`worker.js` `optedOut`); the page claims no exemption from consent;
  and the Settings and personal pages' lines say the stored items are not sent, not "nothing sent".
* **Daily readers only** (site decisions 104, 2026-11-30, before the counting goes live): the page
  names two messages, a visit and an install, and no search, suggestion, language or page address;
  one line per code per day, deleted when the day is counted, as the receiver's
  `0004_readers_only.sql` and `sql.js` make it; no 100-in-10-minutes rule; the legal basis without
  "what they look for"; "Reset settings" and "Delete stored data" both turning the sending back on;
  and the dated line: with the counting on, the day it began (`chrome.COUNTING_SINCE`) in words,
  without the searches, the page refused while it is empty.
* **The switch** (off as shipped): off — no footer link, no About section, no README line; on — the
  link after About in every footer, the About section and the README line (absolute link); the
  build writes `/privacy/` only while it is on, and the offline copy takes it only where it was
  written; the relabel tables carry the link's key.
* **The index of sections** (decisions 104, Robin 2026-10-23, built 2026-10-24): every `## `
  heading has an id from its words, stable; an index under the page's lead lists each once, in
  order, every link resolving; its label the interface's `privacy.contents`; the About page (also
  the README) has none.
* **The opt-out it names** (built 2026-10-24): the right to object names "Send usage statistics",
  the setting's label in `en.json` — the test fails if either changes alone; the built settings
  page carries `window.ORDPAR_COUNTING` (and so draws the setting) only while the COUNTING is live
  (`chrome.counting()`, `events.js` `RECEIVER`) — no longer the privacy page's switch (site
  decisions 166, 2026-11-05; that split's own tests: `test_ordpar_privacy166.py`).
* **The Settings names it uses** (site decisions 170, 2026-11-06): "Loading, offline and your data"
  (the section holding the offline copy), "When a linked article or page is loaded" and "When its
  link is clicked" are the settings page's strings.
"""
import json
import os
import re
import sys
import tempfile
import shutil
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
ORDPAR = os.path.join(ROOT, "ordpar")

from ordpar.sitegen import about, chrome, page  # noqa: E402
from ordpar import build_offline as BO  # noqa: E402


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def _js_const(path, name):
    m = re.search(r"(?:export const|var) %s = (\d+);" % name, _read(path))
    if not m:
        raise AssertionError("%s not found in %s" % (name, path))
    return int(m.group(1))


RULES = os.path.join(ORDPAR, "receiver", "src", "rules.js")
SECRET = os.path.join(ORDPAR, "receiver", "src", "secret.js")
EVENTS = os.path.join(ORDPAR, "site", "events.js")
WORDS = {1: "one", 2: "two", 3: "three", 5: "five", 10: "10"}
#: The page as the decisions-104 review saw it: the counting and reports both on (site decisions 166)
ALL_ON = dict(counting=True, reports=True)
#: A day the counting began, for the renders with the counting on (`chrome.COUNTING_SINCE` is empty
#: while the counting is off, and the build refuses the counting-on page without one)
SINCE = "2026-12-01"


class Draft(unittest.TestCase):

    def setUp(self):
        self.raw = _read(ORDPAR, "privacy.md")
        self.text = about.privacy_text(**ALL_ON)
        self.title, self.body = about.privacy_page(draft=True, **ALL_ON)

    def test_renders_with_the_briefs_sections(self):
        self.assertEqual(self.title, "Privacy")
        for h in ("What stays on your device", "What your browser sends us", "How we count readers",
                  "Where it is kept, and for how long", "What GitHub sees",
                  "Who is responsible, and the legal basis", "Your right to object",
                  "Your other rights", "Questions"):
            self.assertIn('<h2 id="%s">%s</h2>' % (about.slug(h), h), self.body)
        # site decisions 203 (2026-12-02): two sections removed
        for h in ("Counting people, not robots", "Offline and the installed app"):
            self.assertNotIn(h, self.body)
        self.assertIn("<ul>", self.body)
        self.assertNotIn("<!--", self.body)

    def test_refused_while_a_placeholder_is_left(self):
        # site decisions 166 (2026-11-05): the receiver's address filled, so the page renders; a
        # placeholder put back is refused, by the page builder too
        address = "https://ordpar-receiver.ordpar.workers.dev"
        self.assertIn("at %s." % address, self.text)
        title, body = about.privacy_page(since=SINCE, **ALL_ON)
        self.assertEqual(title, "Privacy")
        self.assertNotIn("[[", body)
        unfilled = self.raw.replace(address, "[[ADDRESS: the receiver's address]]")
        with self.assertRaises(ValueError):
            about.privacy_page(source=unfilled, **ALL_ON)
        with mock.patch.object(about, "read_source", lambda path=None: unfilled):
            with self.assertRaises(ValueError):
                page.privacy_page("ordpar build: t", page.EN, **ALL_ON)

    def test_its_numbers_are_the_codes(self):
        t = " ".join(self.text.split())
        self.assertIn("on screen for %s seconds" % WORDS[_js_const(EVENTS, "VISIBLE_MS") // 1000], t)
        m = re.search(r"var EVERY = (\d+) \* 60 \* 1000;", _read(ORDPAR, "site", "offline.js"))
        # site decisions 203 (2026-12-02): the offline copy's check for a newer version is no longer
        # described (GitHub sees the IP address whenever the site is used); the number stays in the code
        self.assertTrue(m)
        self.assertNotIn("at most once every", t)
        self.assertIn("deleted %s minutes after its day ends" % WORDS[_js_const(SECRET, "GRACE") // 60], t)
        # site decisions 104 (2026-11-30): the earlier design's numbers, gone from the page and the code
        for gone in ("40 characters", "30 days after", "three times", "100 pages", "10 minutes"):
            self.assertNotIn(gone, t)
        rules = _read(RULES)
        for gone in ("MAX_QUERY", "RETAIN_DAYS", "VIEW_DAYS", "KEEP_MIN", "PACE_MAX", "PACE_MINUTES"):
            self.assertNotIn(gone, rules)
            self.assertNotIn(gone, _read(EVENTS))

    def test_only_robins_placeholders_left(self):
        # the controller's name and contact filled in (2026-10-23: his name, post@ordpar.no); the
        # receiver's address comes with its deploy
        body = re.sub(r"<!--.*?-->", "", self.raw, count=1, flags=re.S)
        names = re.findall(r"\[\[([A-Z]+):", body)
        self.assertEqual(sorted(names), [])                     # ADDRESS filled 2026-11-05 (166)
        self.assertNotIn("[[", body)
        self.assertIn("Robin Fauskanger is responsible for this data", body)
        self.assertIn("write to post@ordpar.no", body)

    def test_the_claims_that_rest_on_the_code(self):
        t = " ".join(self.text.split())
        lookup = _read(ORDPAR, "site", "lookup.js")
        worker = _read(ORDPAR, "receiver", "src", "worker.js")
        # the search in the fragment: the page no longer says it "never" reaches a server, since the
        # word's own page and the shown articles do (site decisions 170)
        self.assertIn("GitHub can tell which words and articles you look up", t)
        self.assertIn("function searchUrl(q) { return config.base + 'bm-en/#q=' + encodeURIComponent(q); }", lookup)
        # a visit carries nothing but its kind (site decisions 104, 2026-11-30), and the receiver
        # drops anything else sent with it
        self.assertIn("**A visit:** that a page of the site was opened, and nothing more: not which page, "
                      "and not what you searched for.", t)
        self.assertIn("return type === 'view' || type === 'install' ? { type: type } : null;", _read(EVENTS))
        self.assertIn("return { status: 'ok', event: { type: o.type } };", _read(RULES))
        # Global Privacy Control refused on the receiver too
        self.assertIn("the receiver keeps nothing from a browser that sends Global Privacy Control", t)
        self.assertIn("&& !optedOut(request)", worker)
        self.assertIn("request.headers.get('Sec-GPC') === '1'", worker)

    def test_daily_readers_only(self):
        # site decisions 104 (2026-11-30): two messages, a visit and an install; one line per code
        # per day, the day and the code, deleted when the day is counted — as the page says and the
        # receiver's newest migration and statements make it
        t = " ".join(self.text.split())
        sends = t.split("## What your browser sends us")[1].split("## ")[0]
        self.assertEqual(re.findall(r"^- \*\*([^*]+)\*\*", sends.replace(" - **", "\n- **"), re.M),
                         ["A visit:", "An install:"])
        for gone in ("**A search:**", "**A suggestion chosen:**", "**A page view:**", "/other",
                     "made in English or in Norwegian", "Searches and suggestions chosen", "in a random order",
                     "learning what they look for", "and to receive what they search for",
                     "Each page view is stored in two parts"):
            self.assertNotIn(gone, t)
        self.assertIn("The receiver keeps one line per code per day: the day and the code, with no time and "
                      "no page. A second visit on the same day adds nothing.", t)
        self.assertIn("**The lines with the day's code** (the day and the code) are kept until their day is "
                      "counted, shortly after midnight (UTC) at the end of the day, and are then deleted.", t)
        self.assertIn("**The number of readers** for each day is kept with no end date.", t)
        self.assertIn("**Installs** are kept as a count per day, with no end date.", t)
        # page views per UTC hour (site decisions 104, 2026-11-30): a number with nothing about who or
        # which page, kept with no end date, not corrected for robots
        self.assertIn("The receiver also counts how many pages were opened in each hour (UTC): every visit adds "
                      "one to that hour's number. The number holds nothing about who opened the pages or which "
                      "pages they were.", t)
        self.assertIn("**The number of page views** in each hour (the hour and the number) is kept with no end "
                      "date.", t)
        # site decisions 203 (2026-12-02): the robots' section and the counts' accuracy are not about
        # anyone's data and left the page; the purpose ("to recognise robots") stays
        self.assertNotIn("Counting people, not robots", t)
        self.assertNotIn("A robot that presents itself as an ordinary browser", t)
        self.assertNotIn("It is not exact", t)
        self.assertIn("The receiver uses these only to make the daily code described below and to recognise "
                      "robots, and does not store them.", t)
        self.assertIn("which would show the minute a line was stored or a number went up. Set beside each other, "
                      "the two could tie a day's code to an IP address for those 7 days.", t)
        sql = _read(ORDPAR, "receiver", "migrations", "0004_readers_only.sql")
        self.assertFalse(os.path.exists(os.path.join(ORDPAR, "receiver", "migrations", "0004_views_apart.sql")))
        for table in ("views", "view_codes", "daily_views", "daily_paths", "searches", "search_kept"):
            self.assertIn("DROP TABLE IF EXISTS %s;" % table, sql)
        tables = dict(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+) \((.*?)\n\)", sql, re.S))
        self.assertEqual(sorted(tables), ["daily_readers", "hourly_views", "reader_codes"])
        self.assertEqual(re.findall(r"^  (\w+) ", tables["hourly_views"], re.M), ["hour", "views"])
        self.assertIn(") WITHOUT ROWID;", sql.split("CREATE TABLE IF NOT EXISTS hourly_views")[1])
        self.assertEqual(re.findall(r"^  (\w+) TEXT", tables["reader_codes"], re.M), ["day", "code"])
        self.assertIn("PRIMARY KEY (day, code)", tables["reader_codes"])
        sqljs = _read(ORDPAR, "receiver", "src", "sql.js")
        self.assertIn("'INSERT INTO reader_codes (day, code) VALUES (?1, ?2) ON CONFLICT (day, code) DO NOTHING'", sqljs)
        self.assertIn("export const DELETE_COUNTED = 'DELETE FROM reader_codes WHERE day < ?1';", sqljs)
        self.assertIn("'INSERT INTO hourly_views (hour, views) VALUES (?1, 1) ON CONFLICT (hour) DO UPDATE SET "
                      "views = views + 1'", sqljs)
        self.assertNotIn("hourly_views", sqljs.split("export const COUNT_READERS")[1].split("export const ")[0])   # the daily run leaves them
        for gone in ("INSERT INTO views", "view_codes", "daily_paths", "INSERT INTO searches", "search_kept", "minuteOf"):
            self.assertNotIn(gone, sqljs)

    def test_the_dated_line(self):
        # site decisions 104 (2026-11-29): the page promises the date of a change, so with the
        # counting on it carries the day it began (`chrome.COUNTING_SINCE`), and is refused without it
        self.assertEqual(about.since_words("2026-12-05"), "5 December 2026")
        for bad in ("2026-13-01", "5 December 2026", "2026-12-5", None):
            with self.assertRaises(ValueError):
                about.since_words(bad)
        line = "**Changed on 1 December 2026:** Ordpar began to count its readers, as this page describes."
        self.assertIn(line, about.privacy_text(since=SINCE, **ALL_ON))
        self.assertIn(about.SINCE_MISSING, about.privacy_text(since="", **ALL_ON))
        with self.assertRaises(ValueError) as e:
            about.privacy_page(since="", **ALL_ON)
        self.assertIn("COUNTING_SINCE", str(e.exception))
        with mock.patch.object(chrome, "COUNTING_SINCE", ""):
            with self.assertRaises(ValueError):
                about.privacy_page(**ALL_ON)
            with self.assertRaises(ValueError):
                page.privacy_page("ordpar build: t", page.EN, **ALL_ON)
            # the counting off: no dated line, nothing to refuse
            self.assertNotIn("Changed on", about.privacy_text(counting=False, reports=True))
            about.privacy_page(counting=False, reports=True)
        with mock.patch.object(chrome, "COUNTING_SINCE", SINCE):
            html = page.privacy_page("ordpar build: t", page.EN, **ALL_ON)
            self.assertIn("<strong>Changed on 1 December 2026:</strong> Ordpar began to count its readers", html)
        # as committed since 2026-12-02: the counting on, and the day it began
        self.assertIs(chrome.counting(), True)
        self.assertEqual(chrome.COUNTING_SINCE, "2026-12-02")

    def test_it_claims_no_exemption(self):
        t = " ".join(self.body.split()).lower()                 # the page as rendered: no comment
        # site decisions 166's follow-up (2026-11-05): the name to credit's legal basis is consent,
        # GDPR 6(1)(a) (the brief: "consent, GDPR 6(1)(a)") — the one use of the word, in
        # "Reporting a mistake", about the name and nothing else; it says nothing about the counting
        name = "for a name to credit, your consent, which you give by writing it in the field"
        self.assertEqual(t.count("consent"), 1)
        self.assertIn(name, t)
        t = t.replace(name, "")
        for word in ("consent", "exempt", "strictly necessary", "3-15", "not needed", "not required"):
            self.assertFalse(word in t, word)

    def test_the_sites_own_lines_about_sending(self):
        strings = json.loads(_read(ORDPAR, "site", "strings", "en.json"))
        # true once the receiver is live — the stored items are never sent; visits and installs
        # are, so "nothing sent anywhere" would not be
        for key, says in (("settings.stored", "none of it is sent anywhere"),
                          ("personal.device", "the lists themselves are never sent anywhere")):
            self.assertNotIn("nothing sent", strings[key].lower(), key)
            self.assertNotIn("nothing is sent", strings[key].lower(), key)
            self.assertIn(says, strings[key], key)

    def test_the_settings_buttons_it_names(self):
        strings = json.loads(_read(ORDPAR, "site", "strings", "en.json"))
        for key in ("settings.delete", "offline.remove"):
            self.assertIn('"%s"' % strings[key], self.text, key)
        # site decisions 170: the section, the setting and its choice the page names are the
        # settings page's own words (the section's heading holds the offline copy: settings.js);
        # the top paragraph that names the section is one text with the counting on or off since
        # site decisions 104 (2026-11-30: no word is sent either way), so it is read in both
        t = " ".join(self.text.split())
        off = " ".join(about.privacy_text(counting=False, reports=True).split())
        for key in ("settings.minifetch", "settings.minifetch.click"):
            self.assertIn('"%s"' % strings[key], t, key)
        self.assertIn('in Settings under "%s"' % strings["settings.section.data"], off)
        self.assertIn('in Settings under "%s"' % strings["settings.section.data"], t)
        self.assertIn('"%s" set to "%s"' % (strings["settings.minifetch"], strings["settings.minifetch.click"]), t)
        self.assertIn('Setting "%s" to "%s"' % (strings["settings.minifetch"], strings["settings.minifetch.click"]), off)
        self.assertIn("var SECTIONS = ['style', 'article', 'search', 'data'];", _read(ORDPAR, "site", "settings.js"))
        self.assertIn("// decisions 61: the offline copy (offline.js draws and redraws its own section)",
                      _read(ORDPAR, "site", "settings.js"))

    def test_the_opt_outs_label_as_ruled(self):
        # Robin's words (decisions 104): "Send usage statistics", On (the default, first) / Off
        strings = json.loads(_read(ORDPAR, "site", "strings", "en.json"))
        self.assertEqual((strings["settings.stats"], strings["settings.stats.on"], strings["settings.stats.off"]),
                         ("Send usage statistics", "On", "Off"))

    def test_the_opt_out_it_names_is_the_settings_label(self):
        # decisions 104 (built 2026-10-24): the right to object names the setting by its label, so
        # the page and the setting change together or this fails
        strings = json.loads(_read(ORDPAR, "site", "strings", "en.json"))
        label = strings["settings.stats"]
        t = " ".join(self.text.split())
        self.assertIn('turn off "%s" in Settings' % label, t)
        # both buttons reset the setting (shell.js `resetSettings`, `deleteStoredData`), and the
        # Settings hint says the same
        both = '"%s" and "%s" turn it back on' % (strings["settings.reset"], strings["settings.delete"])
        self.assertIn(both, t)
        self.assertIn(both, strings["settings.stats.hint"])
        # the hint names the messages that exist (site decisions 104, 2026-11-30: a visit, an install)
        self.assertIn("(visits and installs)", strings["settings.stats.hint"])
        for gone in ("page views", "searches", "suggestions"):
            self.assertNotIn(gone, strings["settings.stats.hint"])
        # the setting the label names: on | off, On first, the events' key
        js = _read(ORDPAR, "site", "shell.js")
        self.assertIn("{ key: 'stats', values: ['on', 'off'], def: 'on', section: 'data', gate: 'counting' }", js)
        self.assertIn("var STATS_KEY = 'stats';", _read(EVENTS))
        self.assertIn("return global.localStorage.getItem(STATS_KEY) === 'off';", _read(EVENTS))

    def test_the_page_in_the_sites_frame(self):
        html = page.privacy_page("ordpar build: t", page.EN, draft=True, **ALL_ON)
        self.assertIn('<link rel="canonical" href="https://ordpar.no/privacy/">', html)
        self.assertIn("<h1>Privacy</h1>", html)
        self.assertEqual(html.count('<footer class="ordpar-footer">'), 1)


class Index(unittest.TestCase):
    """The page's index of its sections (decisions 104: an index at the top, each heading a link
    to its section)."""

    def setUp(self):
        self.text = about.privacy_text(**ALL_ON)                 # the [if]s resolved (166)
        self.title, self.body = about.privacy_page(draft=True, **ALL_ON)

    def test_every_heading_has_an_id_and_the_index_lists_each_once_in_order(self):
        heads = re.findall(r"(?m)^## (.+)$", self.text)
        self.assertGreater(len(heads), 5)
        ids = re.findall(r'<h2 id="([^"]+)">', self.body)
        self.assertEqual(len(ids), len(heads))
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(len(re.findall(r"<h2[ >]", self.body)), len(ids), "a heading without an id")
        nav = re.search(r'<nav class="ordpar-toc" aria-labelledby="ordpar-toc-title">(.*?)</nav>', self.body, re.S)
        self.assertTrue(nav, self.body[:400])
        links = re.findall(r'<li><a href="#([^"]+)">([^<]+)</a></li>', nav.group(1))
        self.assertEqual([h for h, _w in links], ids)                    # each once, in order
        self.assertEqual([w for _h, w in links], [h.strip() for h in heads])
        for hid in ids:                                                  # every link resolves
            self.assertEqual(self.body.count('id="%s"' % hid), 1, hid)
        self.assertIn('<p class="ordpar-toc-title" id="ordpar-toc-title">On this page</p>', nav.group(0))
        self.assertEqual(json.loads(_read(ORDPAR, "site", "strings", "en.json"))["privacy.contents"], "On this page")

    def test_under_the_lead_before_the_first_section(self):
        nav = self.body.index('<nav class="ordpar-toc"')
        self.assertLess(nav, self.body.index("<h2 "))
        self.assertTrue(self.body.startswith("<p>"), "the page's lead first")
        self.assertNotIn("<h2", self.body[:nav])

    def test_stable_ids(self):
        self.assertEqual(about.slug("Your right to object"), "your-right-to-object")
        self.assertEqual(about.slug("Who is responsible, and the legal basis"),
                         "who-is-responsible-and-the-legal-basis")
        self.assertEqual(about.slug("Hva så?"), "hva-sa")
        self.assertEqual(about.slug("Questions", ["questions"]), "questions-2")

    def test_the_about_page_has_none(self):
        art = page.about_page("ordpar build: t", page.EN, about.SAMPLE)
        self.assertNotIn("ordpar-toc", art)
        # no index; its headings have their ids since site decisions 131 (2026-10-26: `#contact`,
        # which the deck's AnkiWeb page links), as the Help page's
        self.assertIn('<h2 id="contact">Contact</h2>', art)
        self.assertNotIn("ordpar-toc", about.readme(about.SAMPLE))

    def test_in_the_built_page(self):
        html = page.privacy_page("ordpar build: t", page.EN, draft=True, **ALL_ON)
        self.assertIn('<nav class="ordpar-toc"', html)
        self.assertIn('<a href="#your-right-to-object">Your right to object</a>', html)
        self.assertIn('<h2 id="your-right-to-object">Your right to object</h2>', html)
        self.assertIn(".ordpar-toc{", page.PAGE_CSS)


class Switch(unittest.TestCase):

    def test_off(self):
        s = chrome.strings()
        with mock.patch.object(chrome, "PRIVACY", False):
            self.assertNotIn("/privacy/", chrome.footer(s))
            self.assertNotIn("privacy", page.about_page("ordpar build: t", page.EN, about.SAMPLE).lower()
                             .split("<article")[1].split("</article>")[0])
            self.assertNotIn("privacy", about.readme(about.SAMPLE).lower())

    def test_on(self):
        s = chrome.strings()
        self.assertIn('<a href="/about/">About</a>\n<a href="/privacy/">Privacy</a></nav>',   # "About": 176
                      chrome.footer(s, privacy=True))   # a newline between the links (154)
        with mock.patch.object(chrome, "PRIVACY", True):
            self.assertIn('<a href="/privacy/">Privacy</a></nav>', chrome.footer(s))
            art = page.about_page("ordpar build: t", page.EN, about.SAMPLE)
            self.assertIn('<h2 id="privacy">Privacy</h2>', art)     # its id since decisions 131
            self.assertIn('<a href="https://ordpar.no/privacy/">Privacy</a>', art)
            self.assertIn("(https://ordpar.no/privacy/)", about.readme(about.SAMPLE))

    def test_the_build_writes_it_only_while_on(self):
        src = _read(ORDPAR, "build_site.py")
        # site decisions 166: `privacy_build` is the switch, or a look build with reports on
        # (`build_site.privacy_for_build`, pinned in test_ordpar_privacy166.py)
        self.assertIn("if privacy_build:\n        write_page(privacy_out, page_mod.privacy_page(stamp, EN))", src)
        self.assertIn("elif os.path.exists(privacy_out):\n        os.remove(privacy_out)", src)

    def test_the_offline_copy_takes_it_only_where_written(self):
        tmp = tempfile.mkdtemp()
        try:
            for rel in BO.SHELL_PAGES.values():
                p = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(p) or tmp, exist_ok=True)
                open(p, "w").close()
            self.assertNotIn("/privacy/", BO.other_files(tmp))
            os.makedirs(os.path.join(tmp, "privacy"))
            open(os.path.join(tmp, "privacy", "index.html"), "w").close()
            self.assertIn("/privacy/", BO.other_files(tmp))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_the_settings_page_draws_the_opt_out_only_while_on(self):
        # decisions 104 (Robin, 2026-10-24: not deployed before the receiver): the built settings
        # page tells settings.js the counting's state (`window.ORDPAR_COUNTING`), and carries no
        # trace of it while it is off; settings.js draws the setting only with it. Since site
        # decisions 166 (2026-11-05) the COUNTING decides (`chrome.counting()`), not `PRIVACY`
        from ordpar import build_index as B
        for on in (False, True):
            tmp = tempfile.mkdtemp()
            try:
                with mock.patch.object(chrome, "counting", lambda path=None, on=on: on):
                    B.copy_shell(tmp)
                built = _read(tmp, "settings", "index.html")
                self.assertNotIn("<!--ORDPAR_COUNTING-->", built)
                self.assertEqual("window.ORDPAR_COUNTING=true" in built, on)
                self.assertEqual("ORDPAR_COUNTING" in built, on)
                self.assertNotIn("ORDPAR_PRIVACY", built)
                for other in ("bm-en/index.html", "404.html", "favourites/index.html"):
                    self.assertNotIn("ORDPAR_COUNTING", _read(tmp, other), other)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        js = _read(ORDPAR, "site", "settings.js")
        self.assertIn("if (sp.gate === 'counting') { return global.ORDPAR_COUNTING === true; }", js)
        self.assertIn("if (sp.section !== id || !drawn(sp)) { return; }", js)

    def test_the_relabel_tables(self):
        self.assertIn(('.ordpar-footer-nav a[href="/privacy/"]', "footer.privacy"), chrome.RELABEL)
        self.assertIn("['.ordpar-footer-nav a[href=\"/privacy/\"]', 'footer.privacy']",
                      _read(ORDPAR, "site", "shell.js"))
        self.assertEqual(json.loads(_read(ORDPAR, "site", "strings", "en.json"))["footer.privacy"], "Privacy")
        self.assertIn('html.ordpar-js:not(.ordpar-chrome) .ordpar-footer-nav a[href="/privacy/"] { order: 2; }',
                      _read(ORDPAR, "site", "shell.css"))


if __name__ == "__main__":
    unittest.main()
