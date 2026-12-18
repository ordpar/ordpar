# -*- coding: utf-8 -*-
"""Pins the offline copy's update check as ruled in site-review decisions 94 (Robin, 2026-10-22;
brief `docs/sessions/2026-09-19-ordpar-site-review/evidence/brief-offline-update-94-2026-10-22.md`;
spec `ordpar/docs/offline-app.md` § 6):

* **The 15 minutes** (`offline.js` `due`): a check is due unless the last check that REACHED the
  site (`offline-update`'s `checked`, localStorage) is under 15 minutes old; a check that did not
  reach it writes `tried`, not `checked`; a `checked` in the future counts as due; no
  `sessionStorage` flag blocks a check any more.
* **The triggers**: the page's load, `visibilitychange` to visible and `pageshow` from the
  back-forward cache, each after the delay, one pending at a time, none while hidden; offline or
  without a copy, nothing is fetched.
* **An update's switch** and, since site decisions 194 (2026-11-21), no note after it: the bar
  "Ordpar has been updated" (94, with its "What's new" of 175) is gone — after a switch no
  `.ordpar-update-note` and no status bar on the page, no `note` mark in the record, no
  `showNote`, its four strings gone from `strings/en.json` and the shipped string table, its styles
  gone from `shell.css`; a record an older build wrote with `note` does no harm. The install
  offer's bands (`install.js` `room`) are its own two only, its bar given its own room alone; they
  still give way to the suggestions (`shell.css`).
* **The article pages** (`page.PAGE_JS`): `offline.js` loaded only where the manifest in use is in
  Cache Storage (`caches.has` first), its `?v=` the shipped file's; nothing where offline.js is
  already loaded, nothing without a copy.
* **Where the packs come from** (site decisions 156, the files Worker; `TheFilesWorker156`): a
  download on `https://ordpar.no` fetches every pack from
  `https://ordpar-files.ordpar.workers.dev/offline/<name>` and stores it under `/offline/<name>`,
  the key the service worker reads; anywhere else (`127.0.0.1`, `www.`) from `/offline/<name>`; the
  manifest and `version.json` always from the page's own host; `packsFrom` by origin. Fails before
  the move (every pack from `/offline/`).
* **The copies from before the move** (site decisions 156, 2026-12-07;
  `TheRouteForCopiesFromBefore156`): `sw.js` loaded as the browser runs it, its fetch handler given
  requests: on `https://ordpar.no` a GET of `/offline/<name>.bin` is answered by one fetch of the
  same path from the files Worker (CORS, no credentials, `no-store`), which an `offline.js` from
  before the move needs to update; `version.json`, `manifest.json`, any other path under
  `/offline/`, `/sw.js`, a HEAD, the Worker's own address and every other origin are left to the
  network, untouched; `packFrom` by origin and path. Fails on d1c014a49 (no route).

The JavaScript runs under `bun` (or node) with stand-ins for the storage, the DOM, Cache Storage
and fetch; skipped when neither is on PATH. No built site is read.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo (ordpar/tests/ since decisions 101)
sys.path.insert(0, ROOT)
ORDPAR = os.path.join(ROOT, "ordpar")
SITE = os.path.join(ORDPAR, "site")
OUT = os.environ.get("ORDPAR_TEST_OUT") or os.path.join(ORDPAR, "out")

from ordpar.sitegen import page  # noqa: E402


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def _runner():
    return shutil.which("bun") or shutil.which("node")


def _run(js):
    runner = _runner()
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "t.js")
        with open(script, "w", encoding="utf-8") as f:
            f.write(js)
        res = subprocess.run([runner, script], capture_output=True, timeout=60)
    out = res.stdout.decode("utf-8", "replace")
    if res.returncode != 0:
        raise AssertionError("JS failed: %s\n%s" % (res.stderr.decode("utf-8", "replace"), out))
    return json.loads(out.strip().splitlines()[-1])


#: Stand-ins enough for offline.js to load, check and update. `world` steers them:
#: `copy` (the manifest in use, or null), `version` (what version.json says, or 'fail'),
#: `manifest` (what manifest.json says), `online`.
HARNESS = r"""
const OFFLINE_SRC = %(src)s;
function storage() {
  const s = {};
  return { getItem: k => (k in s ? s[k] : null), setItem: (k, v) => { s[k] = String(v); },
           removeItem: k => { delete s[k]; }, clear: () => { for (const k in s) delete s[k]; },
           _s: s };
}
const world = { copy: { build: 'A', bundles: [], packs: [], total: 10 }, version: 'A',
                manifest: null, online: true, fetched: [], timers: [], opened: 0 };
function reset() {
  globalThis.localStorage = storage();
  globalThis.sessionStorage = storage();
  world.fetched = []; world.timers = []; world.opened = 0;
}
reset();
const winH = {}, docH = {};
globalThis.addEventListener = (t, f) => { (winH[t] = winH[t] || []).push(f); };
globalThis.setTimeout = (f, ms) => { world.timers.push(f); return world.timers.length; };
globalThis.clearTimeout = () => {};
function runTimers() { const ts = world.timers; world.timers = []; ts.forEach(f => f()); }
function fire(h, t, e) { (h[t] || []).forEach(f => f(e || {})); }
function node(tag) {
  return { tag, className: '', textContent: '', children: [], attrs: {}, style: {}, parentNode: null,
    offsetHeight: 40, isConnected: true,
    appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
    removeChild(c) { this.children = this.children.filter(x => x !== c); c.parentNode = null; },
    setAttribute(k, v) { this.attrs[k] = v; }, addEventListener(t, f) { (this.h = this.h || {})[t] = f; } };
}
const body = node('body');
globalThis.document = { readyState: 'loading', visibilityState: 'visible', body,
  documentElement: node('html'), createElement: node,
  addEventListener: (t, f) => { (docH[t] = docH[t] || []).push(f); },
  querySelector: sel => { const cls = sel.replace(/^\./, ''); return find(body, cls); } };
function find(n, cls) {
  for (const c of n.children) { if ((' ' + c.className + ' ').includes(' ' + cls + ' ')) return c;
    const f = find(c, cls); if (f) return f; }
  return null;
}
Object.defineProperty(globalThis, 'navigator', { configurable: true, value: {
  get onLine() { return world.online; },
  serviceWorker: { register: () => Promise.resolve(), ready: Promise.resolve({ active: null }) } } });
const store = new Map();
function key(u) { return typeof u === 'string' ? u : u.url; }
const cache = {
  match: async u => { const p = new URL(key(u), 'https://x').pathname;
    if (p === '/offline/__current.json') return world.copy ? new Response(JSON.stringify(world.copy)) : undefined;
    return store.get(p); },
  put: async (u, r) => { const p = new URL(key(u), 'https://x').pathname;
    if (p === '/offline/__current.json') { world.copy = JSON.parse(await r.text()); } else store.set(p, r); },
  keys: async () => [...store.keys()].map(p => ({ url: 'https://x' + p })),
  delete: async k => store.delete(new URL(k.url).pathname),
};
globalThis.caches = { has: async () => !!world.copy, open: async () => { world.opened++; return cache; },
                      delete: async () => true };
globalThis.fetch = async (u) => {
  world.fetched.push(u);
  if (u.endsWith('version.json')) {
    if (world.version === 'fail') throw new TypeError('Failed to fetch');
    return new Response(JSON.stringify({ build: world.version, total: 10 }));
  }
  if (u.endsWith('manifest.json')) return new Response(JSON.stringify(world.manifest));
  return new Response('', { status: 404 });
};
globalThis.ordparShell = { t: k => STRINGS[k] || k };
const STRINGS = %(strings)s;
(0, eval)(OFFLINE_SRC);
const O = globalThis.ordparOffline;
const settle = () => new Promise(r => setTimeout === globalThis.setTimeout ? queueMicrotask(r) : r());
async function flush() { for (let i = 0; i < 30; i++) await Promise.resolve(); await new Promise(r => setImmediate ? setImmediate(r) : r()); for (let i = 0; i < 30; i++) await Promise.resolve(); }
const rec = () => JSON.parse(localStorage.getItem('offline-update') || 'null');
const versionFetches = () => world.fetched.filter(u => u.endsWith('version.json')).length;
const res = {};
"""


class TheRule(unittest.TestCase):
    """`due` and the record, under bun."""

    @classmethod
    def setUpClass(cls):
        if not _runner():
            raise unittest.SkipTest("neither bun nor node on PATH")
        strings = json.loads(_read(SITE, "strings", "en.json"))
        cls.head = HARNESS % {"src": json.dumps(_read(SITE, "offline.js")),
                              "strings": json.dumps(strings, ensure_ascii=False)}

    def run_js(self, body):
        return _run(self.head + "(async () => {\n" + body
                    + "\nconsole.log(JSON.stringify(res));})().catch(e => { console.error(e); process.exit(1); });")

    def test_due_counts_15_minutes_from_the_last_check_that_reached_the_site(self):
        r = self.run_js(r"""
const now = Date.parse('2026-10-22T12:00:00Z'), iso = m => new Date(now - m * 60000).toISOString();
res.none = O.due(null, now);
res.noChecked = O.due({ tried: iso(1) }, now);
res.m1 = O.due({ checked: iso(1) }, now);
res.m14 = O.due({ checked: iso(14.9) }, now);
res.m15 = O.due({ checked: iso(15) }, now);
res.m16 = O.due({ checked: iso(16) }, now);
res.future = O.due({ checked: iso(-60) }, now);
res.junk = O.due({ checked: 'x' }, now);
res.every = O.EVERY;
""")
        self.assertEqual(r, {"none": True, "noChecked": True, "m1": False, "m14": False,
                             "m15": True, "m16": True, "future": True, "junk": True,
                             "every": 900000})

    def test_triggers_and_the_15_minutes(self):
        r = self.run_js(r"""
// an old once-per-opening flag, as Android Chrome kept it: blocks nothing any more
sessionStorage.setItem('ordpar-offline-checked', '1');
fire(winH, 'load');
res.beforeTimer = versionFetches();
runTimers(); await flush();
res.afterLoad = versionFetches();
res.checked = !!(rec() && rec().checked);
// back to the screen within 15 minutes: no check
fire(docH, 'visibilitychange'); runTimers(); await flush();
res.within = versionFetches();
// a bfcache return within 15 minutes: none either
fire(winH, 'pageshow', { persisted: true }); runTimers(); await flush();
res.withinPageshow = versionFetches();
// the clock moved on 16 minutes (the record's checked put back): the return checks
const r0 = rec(); r0.checked = new Date(Date.now() - 16 * 60000).toISOString();
localStorage.setItem('offline-update', JSON.stringify(r0));
fire(docH, 'visibilitychange'); runTimers(); await flush();
res.after16 = versionFetches();
// pageshow from the bfcache after 16 minutes checks; a plain pageshow does not
r0.checked = new Date(Date.now() - 16 * 60000).toISOString();
localStorage.setItem('offline-update', JSON.stringify(r0));
fire(winH, 'pageshow', { persisted: false }); res.plainPageshowTimers = world.timers.length;
fire(winH, 'pageshow', { persisted: true }); runTimers(); await flush();
res.afterPageshow = versionFetches();
// several triggers at once: one pending, one check
r0.checked = new Date(Date.now() - 16 * 60000).toISOString();
localStorage.setItem('offline-update', JSON.stringify(r0));
fire(docH, 'visibilitychange'); fire(docH, 'visibilitychange'); fire(winH, 'pageshow', { persisted: true });
res.pendingTimers = world.timers.length;
runTimers(); await flush();
res.afterBurst = versionFetches();
// hidden when the delay ends: no check
r0.checked = new Date(Date.now() - 16 * 60000).toISOString();
localStorage.setItem('offline-update', JSON.stringify(r0));
fire(docH, 'visibilitychange'); document.visibilityState = 'hidden'; runTimers(); await flush();
res.hidden = versionFetches();
document.visibilityState = 'visible';
""")
        self.assertEqual(r["beforeTimer"], 0)
        self.assertEqual(r["afterLoad"], 1)
        self.assertTrue(r["checked"])
        self.assertEqual(r["within"], 1)
        self.assertEqual(r["withinPageshow"], 1)
        self.assertEqual(r["after16"], 2)
        self.assertEqual(r["plainPageshowTimers"], 0)
        self.assertEqual(r["afterPageshow"], 3)
        self.assertEqual(r["pendingTimers"], 1)
        self.assertEqual(r["afterBurst"], 4)
        self.assertEqual(r["hidden"], 4)

    def test_a_check_that_did_not_reach_the_site_does_not_start_the_15_minutes(self):
        r = self.run_js(r"""
world.version = 'fail';
res.first = await O.checkUpdate(false);
res.rec = rec();
world.version = 'A';
res.second = await O.checkUpdate(false);
res.reached = !!rec().checked;
res.third = await O.checkUpdate(false);
res.fetches = versionFetches();
""")
        self.assertEqual(r["first"], "unreachable")
        self.assertNotIn("checked", r["rec"])
        self.assertIn("tried", r["rec"])
        self.assertIn("checkError", r["rec"])
        self.assertEqual(r["second"], "current")
        self.assertTrue(r["reached"])
        self.assertIsNone(r["third"])         # within the 15 minutes
        self.assertEqual(r["fetches"], 2)

    def test_offline_or_without_a_copy_nothing_is_fetched(self):
        r = self.run_js(r"""
world.online = false;
res.offline = await O.checkUpdate(false);
world.online = true;
world.copy = null;
res.noCopy = await O.checkUpdate(false);
res.fetched = world.fetched.length;
res.rec = rec();
""")
        self.assertIsNone(r["offline"])
        self.assertIsNone(r["noCopy"])
        self.assertEqual(r["fetched"], 0)
        self.assertIsNone(r["rec"])

    def test_an_update_switches_and_no_note_shows(self):
        # site decisions 194 turned this round: until then the switch showed the note
        r = self.run_js(r"""
world.version = 'B';
world.manifest = { build: 'B', bundles: [], packs: [], total: 20 };
res.result = await O.checkUpdate(true);
res.copy = world.copy.build;
res.rec = rec();
runTimers(); await flush();
res.note = !!find(body, 'ordpar-update-note');
const roles = [], walk = n => { if (n.attrs && n.attrs.role) roles.push(n.attrs.role); n.children.forEach(walk); };
walk(body);
res.roles = roles;
res.bodyChildren = body.children.length;
res.padding = document.documentElement.style.paddingBottom || '';
res.showNote = typeof O.showNote;
""")
        self.assertEqual(r["result"], "updated")
        self.assertEqual(r["copy"], "B")
        self.assertEqual(r["rec"]["result"], "updated")
        self.assertIn("checked", r["rec"])
        self.assertNotIn("note", r["rec"])      # no mark for a note
        self.assertFalse(r["note"])
        self.assertEqual(r["roles"], [])        # no status bar of any kind
        self.assertEqual(r["bodyChildren"], 0)
        self.assertEqual(r["padding"], "")
        self.assertEqual(r["showNote"], "undefined")

    def test_an_older_records_note_does_no_harm(self):
        # site decisions 194: a record an older build wrote may still carry `note`
        r = self.run_js(r"""
localStorage.setItem('offline-update', JSON.stringify({ at: 'x', result: 'updated', bytes: 5,
                                                         packs: 2, note: 'A' }));
fire(winH, 'load');
runTimers(); await flush();
res.note = !!find(body, 'ordpar-update-note');
res.bodyChildren = body.children.length;
res.rec = rec();
""")
        self.assertFalse(r["note"])
        self.assertEqual(r["bodyChildren"], 0)
        self.assertEqual(r["rec"]["result"], "updated")   # the Offline section's line still reads it
        self.assertEqual(r["rec"]["packs"], 2)
        self.assertIn("checked", r["rec"])               # the check ran as before

    def test_a_check_already_current_keeps_the_record(self):
        r = self.run_js(r"""
localStorage.setItem('offline-update', JSON.stringify({ at: 'x', result: 'updated', bytes: 5, packs: 2 }));
res.result = await O.checkUpdate(false);
res.rec = rec();
""")
        self.assertEqual(r["result"], "current")
        self.assertEqual(r["rec"]["packs"], 2)          # kept (was dropped before decisions 94)
        self.assertEqual(r["rec"]["result"], "updated")
        self.assertIn("checked", r["rec"])


class TheFilesWorker156(unittest.TestCase):
    """Site decisions 156: the packs from the files Worker on the site itself, stored under their
    own path; the manifest from the site."""

    @classmethod
    def setUpClass(cls):
        if not _runner():
            raise unittest.SkipTest("neither bun nor node on PATH")
        strings = json.loads(_read(SITE, "strings", "en.json"))
        cls.head = HARNESS % {"src": json.dumps(_read(SITE, "offline.js")),
                              "strings": json.dumps(strings, ensure_ascii=False)}

    def download(self, origin):
        # a page at `origin`, no copy yet; the manifest names one bundle and one pack, whose bytes
        # the stand-in fetch serves at any address ending in their names
        body = r"""
world.copy = null;
const bytes = { 'bm-en-1.aaaa.bin': 'one', 'shell.bbbb.bin': 'two' };
const sha = async t => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))]
  .map(b => b.toString(16).padStart(2, '0')).join('');
world.manifest = { build: 'B', total: 6, bundles: [{ name: 'bm-en-1.aaaa.bin', size: 3, sha256: await sha('one') }],
                   packs: [{ name: 'shell.bbbb.bin', size: 3, sha256: await sha('two') }] };
const plain = globalThis.fetch;
globalThis.fetch = async (u, o) => {
  const n = Object.keys(bytes).find(k => u.endsWith('/' + k));
  if (n) { world.fetched.push(u); return new Response(bytes[n]); }
  return plain(u, o);
};
await O.download();
res.error = O.lastError();
res.fetched = world.fetched;
res.stored = [...store.keys()].sort();
res.current = world.copy && world.copy.build;
res.from = ['https://ordpar.no', 'http://127.0.0.1:8098', 'https://www.ordpar.no', undefined].map(o => O.packsFrom(o));
res.FILES = O.FILES;
"""
        head = "globalThis.location = { origin: %s };\n" % json.dumps(origin) + self.head
        return _run(head + "(async () => {\n" + body
                    + "\nconsole.log(JSON.stringify(res));})().catch(e => { console.error(e); process.exit(1); });")

    def test_on_the_site_the_packs_come_from_the_files_worker(self):
        r = self.download("https://ordpar.no")
        files = "https://ordpar-files.ordpar.workers.dev"
        self.assertIsNone(r["error"])
        self.assertEqual(r["FILES"], files)
        self.assertEqual(r["fetched"], ["/offline/manifest.json", files + "/offline/bm-en-1.aaaa.bin",
                                        files + "/offline/shell.bbbb.bin"])
        # stored under the site's own paths: what sw.js reads, as for a copy kept before the move
        self.assertEqual(r["stored"], ["/offline/bm-en-1.aaaa.bin", "/offline/shell.bbbb.bin"])
        self.assertEqual(r["current"], "B")
        self.assertEqual(r["from"], [files + "/offline/", "/offline/", "/offline/", "/offline/"])

    def test_anywhere_else_from_its_own_host(self):
        for origin in ("http://127.0.0.1:8098", "https://www.ordpar.no"):
            with self.subTest(origin):
                r = self.download(origin)
                self.assertIsNone(r["error"])
                self.assertEqual(r["fetched"], ["/offline/manifest.json", "/offline/bm-en-1.aaaa.bin",
                                                "/offline/shell.bbbb.bin"])
                self.assertEqual(r["stored"], ["/offline/bm-en-1.aaaa.bin", "/offline/shell.bbbb.bin"])

    def test_the_service_worker_reads_the_packs_by_their_own_path(self):
        # it reads a pack where offline.js stores it, `/offline/<name>`, wherever it was fetched from
        sw = _read(ORDPAR, "root", "sw.js")
        for line in ("if (url.origin !== self.location.origin) { return; }",
                     "var PACKS = '/offline/';", "c.match(PACKS + name)"):
            self.assertTrue(line in sw, line)


#: sw.js loaded as the browser runs it (`self` a ServiceWorkerGlobalScope), its fetch handler
#: given requests; `fetch` a stand-in that records each call. Prints, per case, whether the worker
#: answered (`respondWith`), every fetch it made and what it answered with.
SW_HARNESS = r"""
const SRC = %(src)s;
const ORIGIN = %(origin)s;
const CASES = %(cases)s;
const handlers = {};
globalThis.ServiceWorkerGlobalScope = function () {};
const me = Object.create(ServiceWorkerGlobalScope.prototype);
me.location = { origin: ORIGIN };
me.addEventListener = (t, f) => { handlers[t] = f; };
me.skipWaiting = () => {};
me.clients = { claim: () => Promise.resolve() };
globalThis.self = me;
const calls = [];
globalThis.fetch = (u, o) => {
  calls.push([typeof u === 'string' ? u : u.url, o || null]);
  return Promise.resolve({ ok: true, tag: 'fetched ' + (typeof u === 'string' ? u : u.url) });
};
globalThis.caches = { has: () => Promise.resolve(false) };
(0, eval)(SRC);
(async () => {
  const res = [];
  for (const [url, method, mode] of CASES) {
    calls.length = 0;
    let responded = null;
    handlers.fetch({ request: { method, url, mode }, respondWith: p => { responded = p; } });
    const got = responded ? await responded : null;
    await new Promise(r => setTimeout(r, 0));
    res.push({ url, responded: !!responded, calls: calls.slice(), got: got && got.tag });
  }
  console.log(JSON.stringify(res));
})().catch(e => { console.error(e); process.exit(1); });
"""


class TheRouteForCopiesFromBefore156(unittest.TestCase):
    """Site decisions 156, the installed copies across the move: on `https://ordpar.no` the service
    worker answers a GET of `/offline/<name>.bin` (what an `offline.js` from before the move asks
    the site for) by fetching the same path from the files Worker; every other path, and every
    other origin, as before. Fails on d1c014a49 (no route: the copy's update 404s on every pack)."""

    FILES = "https://ordpar-files.ordpar.workers.dev"

    @classmethod
    def setUpClass(cls):
        if not _runner():
            raise unittest.SkipTest("neither bun nor node on PATH")
        cls.src = _read(ORDPAR, "root", "sw.js")

    def run_cases(self, origin, cases):
        return _run(SW_HARNESS % {"src": json.dumps(self.src), "origin": json.dumps(origin),
                                  "cases": json.dumps(cases)})

    def test_a_pack_on_the_site_comes_from_the_files_worker(self):
        cases = [["https://ordpar.no/offline/bm-en-1.4adb498aa266ab90.bin", "GET", "cors"],
                 ["https://ordpar.no/offline/shell.9e84b48c586d5f33.bin?t=1", "GET", "cors"]]
        res = self.run_cases("https://ordpar.no", cases)
        for r, path in zip(res, ("/offline/bm-en-1.4adb498aa266ab90.bin", "/offline/shell.9e84b48c586d5f33.bin")):
            self.assertTrue(r["responded"], r)
            # one fetch, as offline.js fetches a pack: CORS, no credentials, not into the HTTP cache
            self.assertEqual(r["calls"], [[self.FILES + path,
                                           {"mode": "cors", "credentials": "omit", "cache": "no-store"}]], r)
            self.assertEqual(r["got"], "fetched " + self.FILES + path)

    def test_the_rest_of_offline_and_the_worker_itself_go_to_the_network(self):
        cases = [["https://ordpar.no/offline/version.json", "GET", "cors"],
                 ["https://ordpar.no/offline/manifest.json", "GET", "cors"],
                 ["https://ordpar.no/offline/__current.json", "GET", "cors"],
                 ["https://ordpar.no/offline/a/b.bin", "GET", "cors"],
                 ["https://ordpar.no/offline/x.bin.json", "GET", "cors"],
                 ["https://ordpar.no/sw.js", "GET", "same-origin"],
                 ["https://ordpar.no/offline/bm-en-1.aaaa.bin", "HEAD", "cors"],
                 # the new offline.js fetches the Worker itself: another origin, left alone
                 [self.FILES + "/offline/bm-en-1.aaaa.bin", "GET", "cors"]]
        for r in self.run_cases("https://ordpar.no", cases):
            self.assertFalse(r["responded"], r)
            self.assertEqual(r["calls"], [], r)

    def test_anywhere_else_nothing_changes(self):
        for origin in ("http://127.0.0.1:8098", "https://www.ordpar.no", "https://ordpar.github.io"):
            with self.subTest(origin):
                for r in self.run_cases(origin, [[origin + "/offline/bm-en-1.aaaa.bin", "GET", "cors"],
                                                 [origin + "/offline/version.json", "GET", "cors"]]):
                    self.assertFalse(r["responded"], r)
                    self.assertEqual(r["calls"], [], r)

    def test_pack_from_pure(self):
        js = (r"""const S = require(%s);
const u = s => new URL(s);
console.log(JSON.stringify([
  S.packFrom('https://ordpar.no', u('https://ordpar.no/offline/bm-en-1.4adb498aa266ab90.bin')),
  S.packFrom('https://ordpar.no', u('https://ordpar.no/offline/manifest.json')),
  S.packFrom('https://ordpar.no', u('https://ordpar.no/offline/a/b.bin')),
  S.packFrom('https://ordpar.no', u('https://ordpar.no/bm-en/1/')),
  S.packFrom('http://127.0.0.1:8098', u('http://127.0.0.1:8098/offline/x.bin')),
  S.packFrom('https://ordpar.no', u('https://ordpar-files.ordpar.workers.dev/offline/x.bin')),
  S.SITE, S.FILES]));""" % json.dumps(os.path.join(ORDPAR, "root", "sw.js")))
        got = _run(js)
        self.assertEqual(got, [self.FILES + "/offline/bm-en-1.4adb498aa266ab90.bin", None, None, None,
                               None, None, "https://ordpar.no", self.FILES])


class TheArticlePage(unittest.TestCase):
    """`page.PAGE_JS`'s loader."""

    def loader(self):
        js = page.shipped(page.JS_HREF)
        a = js.index("var K='ordpar-offline-1'")
        return js[a:js.rindex("})();")]

    def test_the_loader_names_the_shipped_offline_js(self):
        js = page.shipped(page.JS_HREF)
        self.assertIn('o.src="%s"' % page.asset(page.OFFLINE_JS_HREF), js)
        self.assertEqual(page._offline_href(), page.asset(page.OFFLINE_JS_HREF))
        # inside the one combined script of the article and About pages
        self.assertIn(page.asset(page.OFFLINE_JS_HREF), page.shipped(page.JS_ALL_HREF))
        # no page grows: offline.js is not a part of ordpar.js
        self.assertNotIn(page.OFFLINE_JS_HREF, page.ARTICLE_JS_PARTS)

    def test_the_loader_asks_cache_storage_first(self):
        src = self.loader()
        self.assertLess(src.index("caches.has(K)"), src.index("caches.open(K)"))
        self.assertIn("'/offline/__current.json'", src)
        self.assertIn("!window.ordparOffline", src)

    def run_loader(self, copy, already=False):
        if not _runner():
            self.skipTest("neither bun nor node on PATH")
        js = r"""
const out = { opened: 0, added: [], fetched: 0 };
globalThis.fetch = () => { out.fetched++; return Promise.reject(new Error('no')); };
globalThis.caches = { has: async () => %(has)s, open: async () => { out.opened++; return {
  match: async u => (%(cur)s && u === '/offline/__current.json') ? { ok: true } : undefined }; } };
globalThis.window = globalThis;
%(already)s
const d = { createElement: t => ({ tag: t }), head: { appendChild: n => out.added.push(n.src) } };
%(src)s
setTimeout(() => console.log(JSON.stringify(out)), 50);
""" % {"has": "true" if copy in ("cache", "full") else "false",
       "cur": "true" if copy == "full" else "false",
       "already": "globalThis.ordparOffline = {};" if already else "",
       "src": self.loader()}
        return _run(js)

    def test_with_a_copy_offline_js_is_added(self):
        r = self.run_loader("full")
        self.assertEqual(r["added"], [page.asset(page.OFFLINE_JS_HREF)])
        self.assertEqual(r["fetched"], 0)

    def test_without_a_copy_nothing(self):
        r = self.run_loader(None)
        self.assertEqual(r, {"opened": 0, "added": [], "fetched": 0})

    def test_a_cache_without_the_manifest_in_use_nothing(self):
        r = self.run_loader("cache")      # a download stopped half-way
        self.assertEqual(r["added"], [])

    def test_where_offline_js_is_loaded_already_nothing(self):
        r = self.run_loader("full", already=True)
        self.assertEqual(r, {"opened": 0, "added": [], "fetched": 0})


class TheWiring(unittest.TestCase):

    def test_no_session_flag_left(self):
        src = _read(SITE, "offline.js")
        self.assertNotIn("sessionStorage", src)
        self.assertNotIn("ordpar-offline-checked", src)

    def test_the_triggers_are_wired(self):
        src = _read(SITE, "offline.js")
        self.assertIn("addEventListener('visibilitychange'", src)
        self.assertRegex(src, r"addEventListener\('pageshow', function \(e\) \{ if \(e\.persisted\)")
        self.assertIn("var EVERY = 15 * 60 * 1000;", src)

    def test_the_note_is_gone_from_the_code(self):
        # site decisions 194 turned this round: until then it pinned the note's code
        src = _read(SITE, "offline.js")
        for gone in ("showNote", "hideNote", "noteBox", "ordpar-update", "note: man.build",
                     "offline.note"):
            self.assertFalse(gone in src, gone)

    def test_the_words_are_gone(self):
        # site decisions 194 turned this round: until then it pinned the note's four strings
        s = json.loads(_read(SITE, "strings", "en.json"))
        shipped = page.shipped(page.JS_ALL_HREF)
        for key in ("offline.noteUpdated", "offline.noteWhatsNew", "offline.noteReload",
                    "offline.noteClose"):
            self.assertNotIn(key, s)
            self.assertFalse('"%s"' % key in shipped, key)
        self.assertFalse("Ordpar has been updated" in shipped)

    def test_the_styles_are_gone_and_the_offer_still_gives_way(self):
        # site decisions 194 turned this round: until then the note was one of three bands
        inst = _read(SITE, "install.js")
        self.assertIn("var BANDS = ['.ordpar-install-bar', '.ordpar-install-note'];", inst)
        self.assertFalse("ordpar-update" in inst)
        self.assertIn("    room: room,\n", inst)
        css = _read(SITE, "shell.css")
        self.assertFalse("ordpar-update" in css)
        self.assertIn(".ordpar-install-bar, .ordpar-install-note {\n  position: fixed;", css)
        # decisions 92 (G): the install offer's bar and note hidden while the suggestions are open
        self.assertIn("html:has(.ordpar-popup:not([hidden])) .ordpar-install-bar,\n"
                      "html:has(.ordpar-popup:not([hidden])) .ordpar-install-note { visibility: hidden; }", css)
        self.assertFalse("ordpar-update" in page.shipped(page.SHELL_CSS_HREF))

    def test_room_gives_the_offer_its_own_room_under_bun(self):
        # site decisions 194 turned this round: until then an update note stacked above the bar
        if not _runner():
            self.skipTest("neither bun nor node on PATH")
        js = r"""
const els = {};
function n(h) { return { offsetHeight: h, style: {} }; }
globalThis.document = { documentElement: { style: {} }, body: {},
  querySelector: s => els[s] || null, addEventListener() {} };
globalThis.addEventListener = () => {};
globalThis.localStorage = { getItem: () => null, setItem() {} };
globalThis.sessionStorage = globalThis.localStorage;
globalThis.navigator = {};
%s
const I = globalThis.ordparInstall, out = {};
els['.ordpar-install-bar'] = n(70);
els['.ordpar-update-note'] = n(50);          // a stray element of the old class: not a band
I.room();
out.bar = els['.ordpar-install-bar'].style.bottom; out.pad = document.documentElement.style.paddingBottom;
out.stray = els['.ordpar-update-note'].style.bottom || '';
delete els['.ordpar-install-bar']; els['.ordpar-install-note'] = n(30); I.room();
out.note = els['.ordpar-install-note'].style.bottom; out.pad2 = document.documentElement.style.paddingBottom;
delete els['.ordpar-install-note']; I.room();
out.pad3 = document.documentElement.style.paddingBottom;
console.log(JSON.stringify(out));
""" % _read(SITE, "install.js")
        r = _run(js)
        self.assertEqual(r, {"bar": "", "pad": "70px", "stray": "", "note": "", "pad2": "30px",
                             "pad3": ""})


@unittest.skipUnless(os.path.exists(os.path.join(OUT, "build.json")), "no built site in %s" % OUT)
class TheBuiltSite(unittest.TestCase):
    """Site decisions 194: the note's code, words and styles in no built file (`ordpar/out/`, or
    `ORDPAR_TEST_OUT`)."""

    def test_nothing_of_the_note_is_built(self):
        files = [os.path.join("site", f) for f in sorted(os.listdir(os.path.join(OUT, "site")))
                 if f.endswith((".js", ".css", ".html", ".json"))]
        files += [os.path.join("site", "strings", "en.json"), "index.html", "404.html", "sw.js",
                  os.path.join("about", "index.html")]
        self.assertIn(os.path.join("site", "offline.js"), files)
        for rel in files:
            path = os.path.join(OUT, rel)
            if not os.path.exists(path):
                continue
            t = _read(path)
            for gone in ("ordpar-update-note", "ordpar-update-close", "offline.noteUpdated",
                         "offline.noteWhatsNew", "offline.noteReload", "offline.noteClose",
                         "Ordpar has been updated", "showNote"):
                self.assertFalse(gone in t, "%s: %s" % (rel, gone))

if __name__ == "__main__":
    unittest.main()
