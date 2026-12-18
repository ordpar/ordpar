# -*- coding: utf-8 -*-
"""The shared check on the tests' untranslated examples (`ordpar/tests/examplepins.py`).

Over pages written into a scratch folder, always run: a Norwegian-only page passes; a translated
page fails at once with `ExampleOvertaken`, its message naming the test file, the word, the id,
what the page now says and that the example must be re-picked; a page the build lacks fails too;
the mark is read quoted or bare (the builds write pages packed); nothing is checked without a
build or with `ORDPAR_TEST_BASE` set. Over the build in `ordpar/out/` (or `ORDPAR_TEST_OUT`'s),
skipped without one: *hus* (24627), translated, fails with the message.
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examplepins  # noqa: E402

HEAD = '<!doctype html>\n<html lang=en data-article-id=%d data-lemma=%s data-translated=%s data-snip="%s">\n<head>'


class OverWrittenPages(unittest.TestCase):

    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.page(1, "ord", "0", "et ord", bare=True)
        self.page(2, "hus", "1", "house", bare=False)

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def page(self, aid, lemma, tr, snip, bare=True):
        d = os.path.join(self.out, "bm-en", str(aid))
        os.makedirs(d)
        head = HEAD % (aid, lemma, tr, snip)
        if not bare:
            head = head.replace("data-translated=%s" % tr, 'data-translated="%s"' % tr)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(head + "<body></body>")

    def test_an_untranslated_example_passes(self):
        with mock.patch.dict(os.environ, {"ORDPAR_TEST_BASE": ""}):
            examplepins.untranslated("test_x.py", (1, "ord"), out=self.out)
        self.assertEqual(examplepins.page_state(1, self.out)["translated"], "0")
        self.assertEqual(examplepins.page_state(2, self.out)["translated"], "1")   # quoted

    def test_a_translated_example_fails_with_the_message(self):
        with mock.patch.dict(os.environ, {"ORDPAR_TEST_BASE": ""}):
            with self.assertRaises(examplepins.ExampleOvertaken) as cm:
                examplepins.untranslated("/x/test_x.py", (1, "ord"), (2, "hus"), out=self.out)
        msg = str(cm.exception)
        for part in ("test_x.py", "hus (2)", "no longer untranslated", 'data-translated=1, "house"',
                     "re-pick the example"):
            self.assertIn(part, msg)
        self.assertIsInstance(cm.exception, AssertionError)

    def test_a_missing_page_fails(self):
        with mock.patch.dict(os.environ, {"ORDPAR_TEST_BASE": ""}):
            with self.assertRaises(examplepins.ExampleOvertaken) as cm:
                examplepins.untranslated("test_x.py", (3, "borte"), out=self.out)
        self.assertIn("borte (3) has no page", str(cm.exception))

    def test_nothing_checked_without_a_build_or_against_another_copy(self):
        with mock.patch.dict(os.environ, {"ORDPAR_TEST_BASE": ""}):
            examplepins.untranslated("test_x.py", (2, "hus"), out=os.path.join(self.out, "none"))
        with mock.patch.dict(os.environ, {"ORDPAR_TEST_BASE": "https://ordpar.no"}):
            examplepins.untranslated("test_x.py", (2, "hus"), out=self.out)


@unittest.skipUnless(examplepins.active() and examplepins.page_state(24627),
                     "no build with hus (24627), or ORDPAR_TEST_BASE set")
class OverTheBuild(unittest.TestCase):

    def test_a_translated_article_of_the_build_fails(self):
        with self.assertRaises(examplepins.ExampleOvertaken) as cm:
            examplepins.untranslated(__file__, (24627, "hus"))
        self.assertIn("test_ordpar_examplepins.py: its example hus (24627) is no longer untranslated",
                      str(cm.exception))


if __name__ == "__main__":
    unittest.main()
