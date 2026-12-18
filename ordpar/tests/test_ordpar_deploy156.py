"""Pins the deploy to two hosts (site decisions 156, 2026-12-07): the offline copy's packs and the
audio names files served by the files Worker (Cloudflare static assets), the rest by GitHub Pages,
`ordpar/deploy.py`, on a scratch clone, a local bare repository standing in for GitHub and a local
HTTP server standing in for the files Worker — never the real clone, never the network:

* **the filter** (`moved`): `offline/*.bin` and every `audio/…json` move, `offline/version.json` and
  `offline/manifest.json` and everything else stay; `prepare` leaves the moved files out of the
  Pages snapshot for a build whose scripts fetch from the Worker, and publishes a build from before
  the move whole, touching no assets folder;
* **what a build names** (`named_files`): every bundle and pack of its manifest and every names
  file of the map in its `site/audio.js`, only when its `audio.js` and `offline.js` name the Worker;
* **the assets folder** (`fill_assets`): after six builds pushed one by one, it holds the files of
  the build being prepared and of the snapshots kept (the last three pushed, the live one and the
  one a rollback would restore), and none of the first two builds'; it carries `_headers` (the
  Worker's) and `files.json` (each file's size and SHA-256); `prepare` prints the `wrangler deploy`
  command and records it for `push`;
* **the presence check** (`files_check`): `push` refuses, before anything is pushed, while the
  Worker does not list a file the snapshot names, or lists a pack with another SHA-256, or answers a
  HEAD with anything but 200, and says to upload first; it pushes once every file is served;
  `rollback` refuses to restore a snapshot whose files the Worker no longer serves, before the clone
  is touched; `files` makes the check alone; a snapshot from before the move needs nothing to be
  published;
* **a snapshot from before the move, kept or restored** (`TestBeforeTheMove`; the installed copies
  across the move, 2026-12-07): `prepare` writes the packs of a kept snapshot from before the move
  into the folder from the snapshot itself (checked against its manifest's SHA-256, refused when
  they differ), since a copy already on a later build fetches a restored snapshot's packs from the
  Worker; once a build after the move has been published, `rollback` to such a snapshot refuses
  while the Worker lacks one of its packs; between two snapshots from before the move it asks the
  Worker nothing (`worker_files`, `worker_used`). These fail on d1c014a49 (no pack of a snapshot
  from before the move in the folder; the rollback checks nothing).

Each fails before the move (no `moved`, `named_files`, `fill_assets`, `files_check`, `--assets`,
`--files-site`). Stdlib unittest; needs git.
"""
import functools
import hashlib
import http.server
import io
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_ordpar_deploy103 as t103  # noqa: E402

from ordpar import deploy  # noqa: E402

write = t103.write


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def text(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def make_moved_out(path, build, page="good", names=("aaaaaaaaaa",), packs=("bm-en-1.aaaa.bin",)):
    """A tiny built site whose scripts fetch from the files Worker: t103's, its packs in the
    manifest with their SHA-256, a names file per map entry, and the two scripts naming the Worker."""
    t103.make_out(path, build, page)
    os.remove(os.path.join(path, "offline", "bm-en-1.aaaa.bin"))
    man = load(os.path.join(path, "offline", "manifest.json"))
    man["packs"] = []
    for name in packs:
        body = "pack %s\n" % name                    # a name is its content's hash: one body a name
        write(os.path.join(path, "offline", name), body)
        man["packs"].append({"name": name, "size": len(body),
                             "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest()})
    write(os.path.join(path, "offline", "manifest.json"), json.dumps(man, separators=(",", ":")))
    for k, h in enumerate(names):
        if h:
            write(os.path.join(path, "audio", "o", "%d.%s.json" % (k, h)), '{"%d":["x"]}' % (k * 500 + 1))
    write(os.path.join(path, "site", "audio.js"),
          "var FILES = '%s';\nvar NAMES_HASH = %s;\n" % (deploy.FILES_SITE, json.dumps(list(names))))
    write(os.path.join(path, "site", "offline.js"), "var FILES = '%s';\n" % deploy.FILES_SITE)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


class Unit(unittest.TestCase):
    def test_moved(self):
        for rel in ("offline/bm-en-1.4adb498aa266ab90.bin", "offline/shell.0123456789abcdef.bin",
                    "audio/o/49.0123456789.json", "audio/o/49.json", "audio/12.json"):
            self.assertTrue(deploy.moved(rel), rel)
        for rel in ("offline/version.json", "offline/manifest.json", "offline/x/y.bin", "index.html",
                    "site/audio.js", "bm-en/24627/index.html", "index/h.json", "audio.json"):
            self.assertFalse(deploy.moved(rel), rel)

    def test_named_files(self):
        tmp = os.path.join(os.environ.get("TEMP", "/tmp"), "ordpar-deploy156-unit-%d" % os.getpid())
        try:
            make_moved_out(tmp, "1" * 16, names=("aaaaaaaaaa", "", "bbbbbbbbbb"),
                           packs=("bm-en-1.aaaa.bin", "shell.bbbb.bin"))
            files, fetches = deploy.named_files(deploy.out_reader(tmp))
            self.assertTrue(fetches)
            self.assertEqual(files, {"offline/bm-en-1.aaaa.bin", "offline/shell.bbbb.bin",
                                     "audio/o/0.aaaaaaaaaa.json", "audio/o/2.bbbbbbbbbb.json"})
            os.remove(os.path.join(tmp, "site", "offline.js"))        # half a move is no move
            self.assertEqual(deploy.named_files(deploy.out_reader(tmp)), (set(), False))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Base(t103.Scratch):
    def setUp(self):
        super().setUp()
        self.assets = os.path.join(self.tmp, "assets")
        self.server = None
        t103._rm(self.out)
        make_moved_out(self.out, "1111111111111111")

    def tearDown(self):
        self.stop()
        super().tearDown()

    def serve(self, folder):
        """The files Worker's stand-in: `folder` served on a free local port."""
        self.stop()
        os.makedirs(folder, exist_ok=True)
        self.server = _Server(("127.0.0.1", 0), functools.partial(_Quiet, directory=folder))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.files_site = "http://127.0.0.1:%d" % self.server.server_address[1]

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def run_deploy(self, *args):
        extra = []
        if args[0] in ("prepare", "rollback", "status"):
            extra += ["--assets", self.assets]
        if args[0] in ("push", "rollback", "files"):
            extra += ["--files-site", getattr(self, "files_site", "http://127.0.0.1:9")]
        return super().run_deploy(*(list(args) + extra))

    def tree(self, rev="HEAD"):
        return set(self.git("ls-tree", "-r", "--name-only", rev).splitlines())

    def assets_files(self):
        out = set()
        for dp, _dn, fn in os.walk(self.assets):
            for f in fn:
                out.add(os.path.relpath(os.path.join(dp, f), self.assets).replace(os.sep, "/"))
        return out

    def bare_main(self):
        return subprocess.run(["git", "-C", self.bare, "rev-parse", "--verify", "-q", "main"],
                              capture_output=True, text=True).stdout.strip()


class TestPrepare(Base):
    def test_the_moved_files_leave_the_snapshot_and_fill_the_folder(self):
        r = self.run_deploy("prepare")
        self.assertEqual(r.returncode, 0, r.stderr)
        tree = self.tree()
        self.assertIn("offline/version.json", tree)
        self.assertIn("offline/manifest.json", tree)
        self.assertIn("site/audio.js", tree)
        self.assertFalse([p for p in tree if p.endswith(".bin") or p.startswith("audio/")], tree)
        self.assertEqual(self.assets_files(), {"offline/bm-en-1.aaaa.bin", "audio/o/0.aaaaaaaaaa.json",
                                               "_headers", "files.json"})
        listing = load(os.path.join(self.assets, "files.json"))["files"]
        body = text(os.path.join(self.out, "offline", "bm-en-1.aaaa.bin"), "rb")
        self.assertEqual(listing["offline/bm-en-1.aaaa.bin"],
                         {"size": len(body), "sha256": hashlib.sha256(body).hexdigest()})
        with open(os.path.join(deploy.FILES_WORKER, "_headers"), encoding="utf-8") as f:
            self.assertEqual(text(os.path.join(self.assets, "_headers")), f.read())
        self.assertIn("npx wrangler deploy --assets", r.stdout)
        self.assertIn("NEXT, before push", r.stdout)
        pend = load(os.path.join(self.clone, ".git", deploy.PENDING))
        self.assertIn("wrangler deploy", pend["files_command"])
        # out/ keeps them: the next build_offline.py reads the manifest, the gate serves them
        self.assertTrue(os.path.exists(os.path.join(self.out, "offline", "bm-en-1.aaaa.bin")))

    def test_a_build_from_before_the_move_is_published_whole(self):
        t103._rm(self.out)
        t103.make_out(self.out, "1111111111111111")
        r = self.run_deploy("prepare")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("offline/bm-en-1.aaaa.bin", self.tree())
        self.assertIn("published whole", r.stdout)
        self.assertFalse(os.path.exists(self.assets))

    def test_a_build_naming_a_file_it_lacks_is_refused(self):
        os.remove(os.path.join(self.out, "audio", "o", "0.aaaaaaaaaa.json"))
        r = self.run_deploy("prepare")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("audio/o/0.aaaaaaaaaa.json", r.stderr)
        self.assertEqual(self.git("rev-parse", "--verify", "-q", "HEAD"), "")   # no snapshot


class TestPresence(Base):
    def test_push_refused_until_served(self):
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.serve(os.path.join(self.tmp, "nothing-yet"))            # the Worker not deployed
        r = self.run_deploy("push", "--no-verify")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refused: the files Worker does not serve", r.stderr)
        self.assertIn("wrangler deploy", r.stderr)
        self.assertEqual(self.bare_main(), "")                         # nothing pushed
        # an older version: the list lacks the names file
        served = os.path.join(self.tmp, "older")
        shutil.copytree(self.assets, served)
        listing = load(os.path.join(served, "files.json"))
        del listing["files"]["audio/o/0.aaaaaaaaaa.json"]
        write(os.path.join(served, "files.json"), json.dumps(listing))
        self.serve(served)
        r = self.run_deploy("push", "--no-verify")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("audio/o/0.aaaaaaaaaa.json", r.stderr)
        self.assertEqual(self.bare_main(), "")
        # listed but not served: the HEAD answers 404
        os.remove(os.path.join(self.assets, "audio", "o", "0.aaaaaaaaaa.json"))
        self.serve(self.assets)
        r = self.run_deploy("push", "--no-verify")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("answered 404", r.stderr)
        self.assertEqual(self.bare_main(), "")
        self.assertEqual(self.run_deploy("files").returncode, 1)
        # uploaded: it pushes
        shutil.copy2(os.path.join(self.out, "audio", "o", "0.aaaaaaaaaa.json"),
                     os.path.join(self.assets, "audio", "o", "0.aaaaaaaaaa.json"))
        r = self.run_deploy("files")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("serves all 2 files", r.stdout)
        r = self.run_deploy("push", "--no-verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.bare_main(), self.git("rev-parse", "HEAD"))

    def test_a_pack_served_with_another_hash_is_refused(self):
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        p = os.path.join(self.assets, "files.json")
        listing = load(p)
        listing["files"]["offline/bm-en-1.aaaa.bin"]["sha256"] = "0" * 64
        write(p, json.dumps(listing))
        self.serve(self.assets)
        r = self.run_deploy("push", "--no-verify")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("another SHA-256", r.stderr)

    def test_rollback_refused_when_its_files_are_gone(self):
        self.serve(self.assets)
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.assertEqual(self.run_deploy("push", "--no-verify").returncode, 0)
        good = self.git("rev-parse", "HEAD")
        t103._rm(self.out)
        make_moved_out(self.out, "2222222222222222", page="bad build", names=("cccccccccc",),
                       packs=("bm-en-1.cccc.bin",))
        self.entry()
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.assertEqual(self.run_deploy("push", "--no-verify").returncode, 0)
        bad = self.git("rev-parse", "HEAD")
        # the Worker now serves only the bad build's files (as if the folder had been emptied)
        served = os.path.join(self.tmp, "bad-only")
        os.makedirs(os.path.join(served, "offline"))
        os.makedirs(os.path.join(served, "audio", "o"))
        for rel in ("offline/bm-en-1.cccc.bin", "audio/o/0.cccccccccc.json"):
            shutil.copy2(os.path.join(self.out, rel), os.path.join(served, rel))
        listing = load(os.path.join(self.assets, "files.json"))
        listing["files"] = {k: v for k, v in listing["files"].items() if "cccc" in k}
        write(os.path.join(served, "files.json"), json.dumps(listing))
        self.serve(served)
        r = self.run_deploy("rollback")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refused: the files Worker does not serve every file the snapshot %s" % good[:11], r.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), bad)              # the clone untouched
        # with the folder served (it kept the good build's files), the rollback goes through
        self.serve(self.assets)
        r = self.run_deploy("rollback")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("diff", "--name-only", good, "HEAD"), "")

    def test_a_snapshot_from_before_the_move_needs_nothing(self):
        t103._rm(self.out)
        t103.make_out(self.out, "1111111111111111")
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.serve(os.path.join(self.tmp, "nothing"))
        r = self.run_deploy("push", "--no-verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("fetches nothing from it", r.stdout)


class TestBeforeTheMove(Base):
    """A snapshot from before the move, kept by the folder and restored by a rollback."""

    def publish_pre_move(self):
        t103._rm(self.out)
        t103.make_out(self.out, "1111111111111111")             # offline/bm-en-1.aaaa.bin, "pack one"
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        r = self.run_deploy("push", "--no-verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.git("rev-parse", "HEAD")

    def moved_build(self):
        t103._rm(self.out)
        make_moved_out(self.out, "2222222222222222", page="after the move", names=("cccccccccc",),
                       packs=("bm-en-1.cccc.bin",))
        self.entry()

    def test_unit_worker_files(self):
        tmp = os.path.join(self.tmp, "pre")
        t103.make_out(tmp, "1111111111111111")
        read = deploy.out_reader(tmp)
        self.assertEqual(deploy.worker_files(read), (set(), False))
        self.assertEqual(deploy.worker_files(read, restore=True), ({"offline/bm-en-1.aaaa.bin"}, True))
        self.assertEqual(deploy.manifest_packs(read), {"offline/bm-en-1.aaaa.bin": None})

    def test_the_folder_keeps_its_packs_from_the_snapshot(self):
        self.publish_pre_move()
        self.moved_build()
        r = self.run_deploy("prepare")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1 from snapshots before the move", r.stdout)
        have = self.assets_files()
        self.assertIn("offline/bm-en-1.aaaa.bin", have)                 # the live snapshot's pack
        self.assertIn("offline/bm-en-1.cccc.bin", have)                 # the build's own
        self.assertEqual(text(os.path.join(self.assets, "offline", "bm-en-1.aaaa.bin"), "rb"), b"pack one\n")
        listing = load(os.path.join(self.assets, "files.json"))["files"]
        self.assertEqual(listing["offline/bm-en-1.aaaa.bin"],
                         {"size": 9, "sha256": hashlib.sha256(b"pack one\n").hexdigest()})
        # a second prepare finds it in the folder: nothing written from the snapshot again
        r = self.run_deploy("prepare")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("0 from snapshots before the move", r.stdout)
        self.assertIn("offline/bm-en-1.aaaa.bin", self.assets_files())

    def test_a_pack_unlike_its_manifest_is_refused(self):
        t103._rm(self.out)
        t103.make_out(self.out, "1111111111111111")
        p = os.path.join(self.out, "offline", "manifest.json")
        man = load(p)
        man["packs"][0]["sha256"] = "0" * 64
        write(p, json.dumps(man))
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.assertEqual(self.run_deploy("push", "--no-verify").returncode, 0)
        self.moved_build()
        r = self.run_deploy("prepare")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("offline/bm-en-1.aaaa.bin in the snapshot", r.stderr)

    def test_rollback_to_it_checks_its_packs(self):
        good = self.publish_pre_move()
        self.moved_build()
        self.serve(self.assets)
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        r = self.run_deploy("push", "--no-verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        moved = self.git("rev-parse", "HEAD")
        # the Worker serves the moved build's files only: the pre-move snapshot's pack is missing
        served = os.path.join(self.tmp, "without-it")
        shutil.copytree(self.assets, served)
        os.remove(os.path.join(served, "offline", "bm-en-1.aaaa.bin"))
        listing = load(os.path.join(served, "files.json"))
        del listing["files"]["offline/bm-en-1.aaaa.bin"]
        write(os.path.join(served, "files.json"), json.dumps(listing))
        self.serve(served)
        r = self.run_deploy("rollback")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refused: the files Worker does not serve every file the snapshot %s" % good[:11], r.stderr)
        self.assertIn("offline/bm-en-1.aaaa.bin", r.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), moved)            # the clone untouched
        # the folder as prepare filled it: the rollback goes through
        self.serve(self.assets)
        r = self.run_deploy("rollback")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("serves all 1 packs of the snapshot %s (a build from before the move)" % good[:11], r.stdout)
        self.assertEqual(self.git("diff", "--name-only", good, "HEAD"), "")

    def test_between_two_snapshots_from_before_it_asks_nothing(self):
        good = self.publish_pre_move()
        t103._rm(self.out)
        t103.make_out(self.out, "3333333333333333", page="bad build")
        self.entry()
        self.assertEqual(self.run_deploy("prepare").returncode, 0)
        self.assertEqual(self.run_deploy("push", "--no-verify").returncode, 0)
        self.files_site = "http://127.0.0.1:9"                           # nothing answers there
        r = self.run_deploy("rollback")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("fetches nothing from it", r.stdout)
        self.assertEqual(self.git("diff", "--name-only", good, "HEAD"), "")


class TestTheFolderKeeps(Base):
    def test_the_last_three_snapshots(self):
        self.serve(self.assets)
        builds = {}
        for i in range(1, 7):
            if i > 1:
                t103._rm(self.out)
                make_moved_out(self.out, ("%d" % i) * 16, page="build %d" % i, names=("%010d" % i,),
                               packs=("bm-en-1.%04d.bin" % i, "shell.0000.bin"))
                self.entry()
            else:
                t103._rm(self.out)
                make_moved_out(self.out, "1" * 16, page="build 1", names=("%010d" % 1,),
                               packs=("bm-en-1.0001.bin", "shell.0000.bin"))
            builds[i] = {"offline/bm-en-1.%04d.bin" % i, "audio/o/0.%010d.json" % i}
            r = self.run_deploy("prepare")
            self.assertEqual(r.returncode, 0, r.stderr)
            if i < 6:
                r = self.run_deploy("push", "--no-verify")
                self.assertEqual(r.returncode, 0, r.stderr)
        # pushed 1..5: refs to 3, 4, 5; 5 live; 4 what a rollback restores; 6 prepared
        have = self.assets_files()
        for i in (3, 4, 5, 6):
            self.assertLessEqual(builds[i], have, i)
        for i in (1, 2):
            self.assertFalse(builds[i] & have, i)
        self.assertIn("offline/shell.0000.bin", have)                    # shared by all, kept once
        self.assertEqual(have - set().union(*builds.values()),
                         {"offline/shell.0000.bin", "_headers", "files.json"})
        listing = load(os.path.join(self.assets, "files.json"))["files"]
        self.assertEqual(set(listing), have - {"_headers", "files.json"})
        # the snapshots themselves carry none of the moved files
        self.assertFalse([p for p in self.tree() if p.endswith(".bin") or p.startswith("audio/")])


if __name__ == "__main__":
    unittest.main()
