#!/usr/bin/env python3
"""Site decisions 212: the date of Bokmålsordboka's data the site says it shows is the mirror's
latest update, not its first download.

The build stamps its report and the About page ("as of its data of …") with
`sitegen.mirror.snapshot_stamp`. The mirror folder's `manifest.json` is written once, by the full
download; the nightly updates commit to the folder's own git repository and leave the manifest
alone, so a date taken from the manifest alone stays at the first download for ever.

Pins:

* a mirror folder with its own git repository whose last commit is newer than the manifest: the
  stamp is the commit's date, and the About page's date reads "5 December 2026";
* a commit older than the manifest: the manifest's date;
* no git repository of its own (even inside another repository, which must not be read): the
  manifest's date; no manifest either: None;
* the real mirror, where one is on this machine (`ORDPAR_MIRROR`, else the default path):
  the stamp's day is the day of its last commit.

Stdlib unittest; needs `git` on PATH (skipped without it).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from ordpar.sitegen import mirror as mirror_mod  # noqa: E402
from ordpar.sitegen import about  # noqa: E402

GIT = shutil.which("git")
REAL = os.environ.get("ORDPAR_MIRROR",
                      os.path.join(os.path.dirname(ROOT), "ordbok-anki", ".mirror", "bm-articles.jsonl"))


def _git(folder, *args, date=None):
    env = dict(os.environ)
    if date:
        env["GIT_COMMITTER_DATE"] = date
        env["GIT_AUTHOR_DATE"] = date
    subprocess.run(["git", "-C", folder] + list(args), check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _mirror(folder, created_at="2026-10-26T01:15:52.824874243+00:00", commit_date=None, own_git=True):
    os.makedirs(folder, exist_ok=True)
    if created_at:
        with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({"manifest_version": 1, "created_at": created_at}, f)
    path = os.path.join(folder, "bm-articles.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{}\n")
    if own_git:
        _git(folder, "init", "-q")
        _git(folder, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
        _git(folder, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "mirror",
             date=commit_date)
    return path


@unittest.skipUnless(GIT, "no git on PATH")
class SnapshotStamp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_newer_update_wins(self):
        path = _mirror(os.path.join(self.tmp, "m"), commit_date="2026-12-05T04:36:11+01:00")
        stamp = mirror_mod.snapshot_stamp(path)
        self.assertTrue(stamp.startswith("2026-12-05"), stamp)
        self.assertEqual(about.snapshot_date(stamp), "5 December 2026")

    def test_an_older_commit_keeps_the_manifest(self):
        path = _mirror(os.path.join(self.tmp, "m"), commit_date="2026-10-01T04:00:00+02:00")
        self.assertTrue(mirror_mod.snapshot_stamp(path).startswith("2026-10-26"))

    def test_no_repository_of_its_own(self):
        outer = os.path.join(self.tmp, "outer")
        os.makedirs(outer)
        _git(outer, "init", "-q")
        with open(os.path.join(outer, "x"), "w") as f:
            f.write("x")
        _git(outer, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
        _git(outer, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x",
             date="2026-12-09T10:00:00+01:00")
        path = _mirror(os.path.join(outer, "m"), own_git=False)
        self.assertTrue(mirror_mod.snapshot_stamp(path).startswith("2026-10-26"))
        bare = _mirror(os.path.join(self.tmp, "bare"), created_at=None, own_git=False)
        self.assertIsNone(mirror_mod.snapshot_stamp(bare))

    @unittest.skipUnless(os.path.isdir(os.path.join(os.path.dirname(REAL), ".git")), "no mirror here")
    def test_the_real_mirror(self):
        day = subprocess.run(["git", "-C", os.path.dirname(REAL), "log", "-1", "--format=%cI"],
                             capture_output=True, text=True).stdout.strip()[:10]
        self.assertTrue(mirror_mod.snapshot_stamp(REAL).startswith(day))


if __name__ == "__main__":
    unittest.main()
