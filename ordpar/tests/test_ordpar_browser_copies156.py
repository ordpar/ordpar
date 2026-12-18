"""Site decisions 156, the installed copies across the move (2026-12-07), in the browser (headless
Edge, `browser/copies156.js`): an offline copy installed before the packs moved to the files Worker
still updates after the move.

The browser believes it is on `https://ordpar.no` (`browser/hosts.py`: a local HTTPS server that
Edge's host rules send `ordpar.no` and the files Worker's host name to, its throwaway certificate
accepted), because the service worker's route and the scripts' address are taken on that origin
only. Two small sites stand in for the builds, each one page and its script packed into one
shell pack as `build_offline.py` packs (`pack_raw`, gzip), with `version.json` and `manifest.json`:

* **before the move** (build A): the page's `offline.js` the site's own with its pack address put
  back to the page's host, `/offline/<name>` (`var FROM = BASE`), as every `offline.js` shipped
  before the move fetched a pack; the pack on the site; `sw.js` the built one with its route
  turned off (its `SITE` another origin), as before the move;
* **after the move** (build B): the pack only on the files Worker's host (with the Worker's
  headers), none under `/offline/*.bin` on the site; `/sw.js` the BUILT one (`ordpar/out/sw.js`,
  or `ORDPAR_TEST_OUT`'s), which the gate tests.

The check installs the copy of A, then (the server switched to B, the copy's last check an hour
old) opens the page: the copy serves its own old page and script, whose update check asks the site
for B's pack. Asserted: the copy ends on build B and serves B's page; the files Worker's host was
asked for B's pack, by the service worker on the page's behalf (the request's `Origin`
`https://ordpar.no`, CORS), and the site answered no `.bin` with 200 after the switch. What the
server saw is the record (`hosts.Hosts.log`): a CDP `Fetch` interception would not see the
worker's own fetches (the site review's `classes156-gate-failure` report). Whether the first check
already succeeded (the new worker in charge in time) or the next one did is recorded, not asserted.

Fails on d1c014a49 (no route in `sw.js`: every try of the pack 404s, the copy stays on A). Skipped
without Edge, bun, openssl or a build, and against a remote site (`ORDPAR_TEST_BASE`: the check
after a push), since it serves its own two sites.
"""
import gzip
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "browser"))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import harness  # noqa: E402
import hosts  # noqa: E402
from ordpar import build_offline, deploy  # noqa: E402

ORDPAR = os.path.dirname(HERE)
#: the address every `offline.js` from before the move fetched a pack at: the page's own host
OLD_FROM = "var FROM = BASE;"
NEW_FROM = "var FROM = packsFrom(global.location && global.location.origin);"
#: the route's switch in `sw.js`: another site, so the worker before the move has no route
SW_SITE = "var SITE = '%s';" % deploy.SITE


def _skip():
    if harness.base_override():
        return "a remote site (ORDPAR_TEST_BASE): this test serves its own two sites"
    r = harness.skip_reason() or hosts.skip_reason()
    if r:
        return r
    if not os.path.exists(os.path.join(harness.OUT, "sw.js")):
        return "no built sw.js in %s" % harness.OUT
    return None


SKIP = _skip()
R = {}


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _page(build):
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><title>Ordpar %s</title>"
            "</head><body><p id=\"build\">%s</p><script src=\"/site/offline.js\"></script></body></html>\n"
            % (build, build)).encode("utf-8")


def make_build(folder, build, offline_js, sw, pack_on_site):
    """One stand-in build in `folder`: `/`, `/site/offline.js`, `/sw.js`, the offline manifest and
    version, and its shell pack (on the site only if `pack_on_site`). -> the pack's name and bytes."""
    page = _page(build)
    raw = build_offline.pack_raw([("/", page), ("/site/offline.js", offline_js)])
    blob = build_offline.gz(raw)
    sha = hashlib.sha256(blob).hexdigest()
    name = "shell.%s.bin" % sha[:16]
    files = {"/": {"size": len(page), "hash": hashlib.sha1(page).hexdigest()[:16], "pack": "shell"},
             "/site/offline.js": {"size": len(offline_js), "hash": hashlib.sha1(offline_js).hexdigest()[:16],
                                  "pack": "shell"}}
    man = {"format": "ordpar-offline", "version": 1, "build": build, "built_at": "2026-12-07T00:00:00",
           "total": len(blob), "per": 500, "stamp": "ordpar build: test " + build,
           "tokens": {"asset": "?v=*", "stamp": "ordpar build: *"}, "pages": 0, "bundles": [],
           "packs": [{"name": name, "group": "shell", "count": 2, "size": len(blob), "sha256": sha}],
           "files": files}
    for rel, body in (("index.html", page), ("site/offline.js", offline_js), ("sw.js", sw),
                      ("offline/manifest.json", json.dumps(man).encode("utf-8")),
                      ("offline/version.json", json.dumps({"format": "ordpar-offline", "version": 1,
                                                           "build": build, "total": len(blob)}).encode("utf-8"))):
        os.makedirs(os.path.dirname(os.path.join(folder, rel)) or folder, exist_ok=True)
        with open(os.path.join(folder, rel), "wb") as f:
            f.write(body)
    if pack_on_site:
        with open(os.path.join(folder, "offline", name), "wb") as f:
            f.write(blob)
    return name, blob


def setUpModule():
    if SKIP:
        print("test_ordpar_browser_copies156: skipped —", SKIP)
        return
    tmp = tempfile.mkdtemp(prefix="ordpar-copies156-")
    srv = site = None
    try:
        src = _read(os.path.join(ORDPAR, "site", "offline.js")).decode("utf-8")
        if src.count(NEW_FROM) != 1:
            raise AssertionError("offline.js no longer reads %r: update the stand-in for the old script" % NEW_FROM)
        old_js = src.replace(NEW_FROM, OLD_FROM).encode("utf-8")
        new_js = src.encode("utf-8")
        built_sw = _read(os.path.join(harness.OUT, "sw.js")).decode("utf-8")
        old_sw = (built_sw.replace(SW_SITE, "var SITE = 'https://before-the-move.invalid';")
                  if SW_SITE in built_sw else built_sw + "\n/* before the move */\n").encode("utf-8")
        pre, post, files = (os.path.join(tmp, n) for n in ("pre", "post", "files"))
        R["pack_a"], _blob = make_build(pre, "aaaaaaaaaaaaaaaa", old_js, old_sw, pack_on_site=True)
        R["pack_b"], blob_b = make_build(post, "bbbbbbbbbbbbbbbb", new_js, built_sw.encode("utf-8"),
                                         pack_on_site=False)
        os.makedirs(os.path.join(files, "offline"))
        with open(os.path.join(files, "offline", R["pack_b"]), "wb") as f:
            f.write(blob_b)
        state = {"site": pre, "files": False, "switched": None}
        lock = threading.Lock()
        page = hosts.static(lambda: state["site"], headers=lambda rel: {"Cache-Control": "max-age=600"})

        def site_route(req):
            if req.path.startswith("/__switch"):          # the check asks for the move
                with lock:
                    state.update(site=post, files=True, switched=time.time())
                return 204, {"Cache-Control": "no-store"}, b""
            return page(req)

        worker = hosts.static(lambda: files, headers=lambda rel: {
            "Access-Control-Allow-Origin": deploy.SITE, "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff"})
        srv = hosts.Hosts(tmp)
        srv.route(hosts.SITE_HOST, site_route)
        srv.route(hosts.FILES_HOST, lambda req: worker(req) if state["files"] else (404, {}, b""))
        site = harness.Site(serve=False, edge_args=srv.edge_args())
        site.base = deploy.SITE
        # mapped=False: no class map to read, and never a request from Python to the real host name
        R["check"] = site.check("copies156.js", {"a": "aaaaaaaaaaaaaaaa", "b": "bbbbbbbbbbbbbbbb"},
                                timeout=300, mapped=False)
        R["switched"] = state["switched"]
        R["log"] = list(srv.log)
    finally:
        if site is not None:
            site.close()
        if srv is not None:
            srv.close()
        shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipIf(SKIP, SKIP)
class TheCopyFromBeforeTheMove(unittest.TestCase):
    def test_installed_before_the_move(self):
        a = R["check"]["a"]
        self.assertIsNone(a["error"])
        self.assertEqual(a["current"], "aaaaaaaaaaaaaaaa")
        self.assertTrue(a["controlled"])
        self.assertEqual(a["title"], "Ordpar aaaaaaaaaaaaaaaa")
        before = [e for e in R["log"] if e["t"] < R["switched"]]
        self.assertTrue([e for e in before if e["host"] == hosts.SITE_HOST
                         and e["path"] == "/offline/" + R["pack_a"] and e["status"] == 200], before)
        self.assertFalse([e for e in before if e["host"] == hosts.FILES_HOST], before)

    def test_it_updates_after_the_move(self):
        b = R["check"]["b"]
        # the page the copy served first is its own, from before the move: its old script ran
        self.assertEqual(b["first_title"], "Ordpar aaaaaaaaaaaaaaaa")
        self.assertEqual(b["current"], "bbbbbbbbbbbbbbbb", b)
        self.assertEqual(b["title"], "Ordpar bbbbbbbbbbbbbbbb")
        self.assertIn(b["result"], ("updated", "current"), b)
        print("\ncopies156: the first check after the move: %s after %s ms (the new worker in charge "
              "at %s ms); the next: %s" % (b["first"]["upd"].get("result"), b["first"]["ms"],
                                           b["controllerchange_ms"], b.get("second")))

    def test_the_pack_came_from_the_files_worker(self):
        after = [e for e in R["log"] if e["t"] >= R["switched"]]
        got = [e for e in after if e["host"] == hosts.FILES_HOST and e["path"] == "/offline/" + R["pack_b"]]
        self.assertTrue(got, after)
        for e in got:
            # asked by the service worker for the page: a CORS request from the site's origin
            self.assertEqual((e["method"], e["status"], e["mode"], e["origin"]), ("GET", 200, "cors", deploy.SITE), e)
        # the site itself holds no pack any more and served none
        self.assertFalse([e for e in after if e["host"] == hosts.SITE_HOST and e["path"].endswith(".bin")
                          and e["status"] == 200], after)


if __name__ == "__main__":
    unittest.main()
