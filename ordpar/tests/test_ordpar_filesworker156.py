# -*- coding: utf-8 -*-
"""Site decisions 156 (2026-12-07): the files Worker, `ordpar/files-worker/` — a Cloudflare Worker with
no script that serves the offline copy's packs and the audio names files as static assets, on
`https://ordpar-files.ordpar.workers.dev`. Its README has the commands and the deploy steps.

What this pins:

* **the headers** (`_headers`, which `deploy.py prepare` copies into the assets folder): under
  `/offline/*` and `/audio/*` exactly `Access-Control-Allow-Origin: https://ordpar.no` (never `*`),
  `Cache-Control: public, max-age=31536000, immutable` and `X-Content-Type-Options: nosniff`;
  `/files.json` (the list the deploy reads back) `Cache-Control: no-store`; nothing else, and far
  under Cloudflare's 100 rules;
* **the configuration** (`wrangler.jsonc`): the name `ordpar-files`, no `main` (no script runs, so
  no request counts against the account's 100,000 Worker requests a day), no binding, no assets
  folder of its own (`--assets` names it at the deploy), `workers_dev` on, preview addresses off,
  Workers Logs, traces and Logpush off; Wrangler pinned;
* **one address everywhere**: the Worker's name and the `ordpar` subdomain make the address that
  `ordpar/site/offline.js`, `ordpar/site/audio.js`, `ordpar/root/sw.js` (`FILES`; the service
  worker's route for the copies from before the move, 2026-12-07) and `ordpar/deploy.py`
  (`FILES_SITE`) name, and the site those scripts compare the page's origin with is `deploy.py`'s
  `SITE` and the headers' origin;
* **served as written** (only where Node and `ordpar/files-worker/node_modules` are there, else
  skipped with the reason): under `wrangler dev --local` on a free port, a pack answers 200 with
  the three headers and `application/octet-stream`, a names file `application/json`, a missing
  file 404, `files.json` `no-store`, and `_headers` itself is not served.

Fails before the move (no `ordpar/files-worker/`).
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
WORKER = os.path.join(ROOT, "ordpar", "files-worker")
SITE_JS = os.path.join(ROOT, "ordpar", "site")
ROOT_JS = os.path.join(ROOT, "ordpar", "root")

from ordpar import deploy  # noqa: E402

IMMUTABLE = {"Access-Control-Allow-Origin": "https://ordpar.no",
             "Cache-Control": "public, max-age=31536000, immutable",
             "X-Content-Type-Options": "nosniff"}


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def headers_rules(text):
    """`_headers` as Cloudflare reads it: a line at the margin is a path pattern, an indented
    `Name: value` line a header of the pattern above; `#` lines and blank lines are nothing."""
    rules, cur = {}, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            cur = rules.setdefault(line.strip(), {})
        else:
            name, _, value = line.strip().partition(":")
            if cur is None or not name or not value:
                raise ValueError("a header line outside a rule, or without a value: %r" % line)
            cur[name.strip()] = value.strip()
    return rules


def config():
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", read(WORKER, "wrangler.jsonc")))


class TheHeaders(unittest.TestCase):
    def test_rules(self):
        rules = headers_rules(read(WORKER, "_headers"))
        self.assertEqual(rules, {"/offline/*": IMMUTABLE, "/audio/*": IMMUTABLE,
                                 "/files.json": dict(IMMUTABLE, **{"Cache-Control": "no-store"})})
        self.assertLessEqual(len(rules), 100)
        self.assertNotIn("Access-Control-Allow-Origin: *", read(WORKER, "_headers"))


class TheConfiguration(unittest.TestCase):
    def test_wrangler_jsonc(self):
        cfg = config()
        self.assertEqual(cfg["name"], "ordpar-files")
        self.assertNotIn("main", cfg)
        self.assertNotIn("assets", cfg)
        for binding in ("r2_buckets", "kv_namespaces", "d1_databases", "durable_objects", "services", "vars"):
            self.assertNotIn(binding, cfg)
        self.assertIs(cfg["workers_dev"], True)
        self.assertIs(cfg["preview_urls"], False)
        obs = cfg["observability"]
        self.assertIs(obs["enabled"], False)
        self.assertIs(obs["logs"]["enabled"], False)
        self.assertIs(obs["logs"]["invocation_logs"], False)
        self.assertIs(obs["traces"]["enabled"], False)
        self.assertIs(cfg["logpush"], False)

    def test_wrangler_pinned(self):
        pkg = json.loads(read(WORKER, "package.json"))
        self.assertRegex(pkg["devDependencies"]["wrangler"], r"^\d+\.\d+\.\d+$")
        self.assertIn("node_modules/", read(WORKER, ".gitignore"))
        self.assertIn(".wrangler/", read(WORKER, ".gitignore"))

    def test_one_address(self):
        files = "https://%s.ordpar.workers.dev" % config()["name"]
        self.assertEqual(deploy.FILES_SITE, files)
        # the service worker's route for the copies from before the move (156, 2026-12-07) too
        for folder, name in ((SITE_JS, "offline.js"), (SITE_JS, "audio.js"), (ROOT_JS, "sw.js")):
            with self.subTest(name):
                js = read(folder, name)
                self.assertEqual(js.count("var FILES = '%s';" % files), 1)
                self.assertEqual(js.count("var SITE = '%s';" % deploy.SITE), 1)
        self.assertEqual(IMMUTABLE["Access-Control-Allow-Origin"], deploy.SITE)


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _skip_live():
    if not shutil.which("node"):
        return "no node on PATH (Wrangler runs under Node)"
    if not os.path.exists(os.path.join(WORKER, "node_modules", "wrangler", "bin", "wrangler.js")):
        return "no ordpar/files-worker/node_modules (bun install there)"
    return None


@unittest.skipIf(_skip_live(), _skip_live())
class ServedAsWritten(unittest.TestCase):
    """The headers as the Workers runtime applies them, under `wrangler dev --local`."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ordpar-filesworker156-")
        assets = os.path.join(cls.tmp, "assets")
        os.makedirs(os.path.join(assets, "offline"))
        os.makedirs(os.path.join(assets, "audio", "o"))
        with open(os.path.join(assets, "offline", "bm-en-1.0123456789abcdef.bin"), "wb") as f:
            f.write(b"\x1f\x8b" + b"pack" * 100)
        with open(os.path.join(assets, "audio", "o", "49.0123456789.json"), "w", encoding="utf-8") as f:
            f.write('{"24627":["1111111111111111"]}')
        with open(os.path.join(assets, "files.json"), "w", encoding="utf-8") as f:
            f.write('{"files":{}}')
        shutil.copy2(os.path.join(WORKER, "_headers"), os.path.join(assets, "_headers"))
        cls.port = _free_port()
        env = dict(os.environ)
        for k in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"):
            env.pop(k, None)
        cls.log = open(os.path.join(cls.tmp, "wrangler.log"), "w")
        cls.proc = subprocess.Popen(
            [shutil.which("node"), os.path.join(WORKER, "node_modules", "wrangler", "bin", "wrangler.js"),
             "dev", "--local", "--port", str(cls.port), "--ip", "127.0.0.1", "--assets", assets,
             "--persist-to", os.path.join(cls.tmp, "state")],
            cwd=WORKER, env=env, stdout=cls.log, stderr=subprocess.STDOUT)
        cls.base = "http://127.0.0.1:%d" % cls.port
        for _ in range(240):
            try:
                urllib.request.urlopen(cls.base + "/files.json", timeout=1).read()
                return
            except Exception:
                if cls.proc.poll() is not None:
                    break
                time.sleep(0.25)
        cls.tearDownClass()
        raise AssertionError("wrangler dev did not answer on %s" % cls.base)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "proc", None) is not None:
            if cls.proc.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(cls.proc.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    cls.proc.terminate()
                try:
                    cls.proc.wait(10)
                except subprocess.TimeoutExpired:
                    cls.proc.kill()
            cls.proc = None
            cls.log.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, path, method="GET"):
        req = urllib.request.Request(self.base + path, method=method, headers={"User-Agent": deploy.USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, {k.lower(): v for k, v in r.headers.items()}
        except urllib.error.HTTPError as e:
            return e.code, {k.lower(): v for k, v in e.headers.items()}

    def test_a_pack(self):
        for method in ("GET", "HEAD"):
            status, h = self.get("/offline/bm-en-1.0123456789abcdef.bin", method)
            self.assertEqual(status, 200, method)
            for k, v in IMMUTABLE.items():
                self.assertEqual(h.get(k.lower()), v, (method, k))
            self.assertEqual(h.get("content-type"), "application/octet-stream")
            self.assertNotIn("content-encoding", h)

    def test_a_names_file(self):
        status, h = self.get("/audio/o/49.0123456789.json")
        self.assertEqual(status, 200)
        self.assertEqual(h.get("content-type"), "application/json")
        for k, v in IMMUTABLE.items():
            self.assertEqual(h.get(k.lower()), v, k)

    def test_the_list_and_the_rest(self):
        status, h = self.get("/files.json")
        self.assertEqual((status, h.get("cache-control")), (200, "no-store"))
        self.assertEqual(self.get("/offline/bm-en-2.0123456789abcdef.bin")[0], 404)
        self.assertEqual(self.get("/_headers")[0], 404)
        self.assertEqual(self.get("/")[0], 404)


if __name__ == "__main__":
    unittest.main()
