# -*- coding: utf-8 -*-
"""The shared check on a test's untranslated examples: is the article still untranslated?

Many of the site's tests need an example of a Norwegian-only page: an untranslated article, a link
to one, a word whose entries are not yet in English. The library grows batch by batch, and a batch
that reaches such an example translates it; the test then fails much later, on a string that no
longer matches, and says nothing about why. A test calls this check first, in its set-up, for each
example it relies on being untranslated:

    import examplepins
    examplepins.untranslated(__file__, (49352, "røkkel"), (56107, "spinneside"))

It reads the build the tests test (`ordpar/out/`, or the folder `ORDPAR_TEST_OUT` names): the
`data-translated` mark at the top of each example's article page, `0` on a Norwegian-only page.
When a page says otherwise, it fails at once, naming the test file, the article, its id and what
its page now says, and saying that the example must be re-picked. It reads only the first
kilobyte of each page, so it is cheap enough for every file's set-up.

It checks nothing, and returns, where the test does not read that build: when no build is there
(the tests skip themselves then) or when `ORDPAR_TEST_BASE` points the test at another copy (the
live site before a deploy, which is not the build this check reads). A page missing from a build
that is there is reported as a failure too: the test would not find its example.

Picking a new example: an article is translated when it is admitted (in order of CEFR level, then
of frequency), when an admitted article cites it, or when it is a fixed expression of either. So
prefer the candidate that the order reaches latest, through itself, its homographs, the articles
that cite it and, for a fixed expression, its parent and the parent's citers.
"""
import os
import re

ORDPAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_HTML = re.compile(r"<html\b([^>]*)>")


class ExampleOvertaken(AssertionError):
    """An example a test relies on being untranslated has been translated since it was picked."""


def _out():
    return os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")


def _attr(attrs, name):
    m = re.search(r'\s%s=(?:"([^"]*)"|([^\s>]*))' % re.escape(name), attrs)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else m.group(2)


def page_state(aid, out=None):
    """What the build's page of article `aid` says at its top: `{"translated": "0" | "1" | None,
    "lemma": ..., "snip": ...}`, or None when the build has no page for it."""
    path = os.path.join(out or _out(), "bm-en", str(int(aid)), "index.html")
    try:
        with open(path, "rb") as fh:
            head = fh.read(1024).decode("utf-8", "replace")
    except OSError:
        return None
    m = _HTML.search(head)
    attrs = m.group(1) if m else ""
    return {"translated": _attr(attrs, "data-translated"), "lemma": _attr(attrs, "data-lemma"),
            "snip": _attr(attrs, "data-snip")}


def active(out=None):
    """Whether the check applies: a build is there to read, and the test reads that build."""
    if os.environ.get("ORDPAR_TEST_BASE"):
        return False
    return os.path.isdir(os.path.join(out or _out(), "bm-en"))


def untranslated(owner, *examples, out=None):
    """Fail at once, with a plain message, unless every example's page in the build is Norwegian
    only. `owner` names the test (its `__file__` will do); each example is `(article id, word)`."""
    if not active(out):
        return
    name = os.path.basename(str(owner))
    for aid, word in examples:
        state = page_state(aid, out)
        if state is None:
            raise ExampleOvertaken(
                "%s: its example %s (%d) has no page in the build %s; re-pick the example."
                % (name, word, aid, out or _out()))
        if state["translated"] != "0":
            what = "data-translated=%s" % state["translated"]
            if state["snip"]:
                what += ', "%s"' % state["snip"]
            raise ExampleOvertaken(
                "%s: its example %s (%d) is no longer untranslated: the build's page now says %s. "
                "A batch has reached it since it was picked; re-pick the example (the file's own "
                "comments say what it must show) and update this call."
                % (name, word, aid, what))
