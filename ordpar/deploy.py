"""Deploy the built site to GitHub Pages (decisions 61 step 2), guarded (decisions 103): `ordpar/out/`
as ONE snapshot commit in a clone kept outside the repo, force-pushed, so the published repository
never grows a history.

    python ordpar/deploy.py prepare     # check the change lists, run every test, then copy out/ into the clone and commit (no network)
    python ordpar/deploy.py push        # force-push the snapshot, then `verify` (asks for GitHub sign-in the first time)
    python ordpar/deploy.py verify      # wait until ordpar.no serves the pushed build; run the browser tests on it
    python ordpar/deploy.py rollback    # the previous good snapshot, as it was, in a new snapshot commit (no network); then `push`
    python ordpar/deploy.py status      # what the clone holds, what is live, what a rollback would restore
    python ordpar/deploy.py readme --out FILE   # write the README prepare would publish, nothing else
    python ordpar/deploy.py test        # the gate alone: every test file against out/, nothing copied (for builds)
    python ordpar/deploy.py files       # is every file the clone's snapshot names served by the files Worker?

**The change lists (decisions 95, 109).** `prepare` first checks, in seconds, that this deploy's
entries were written and committed (on the repository's current branch, HEAD) since the last
published snapshot (the newest push in the clone's deploy log, at its time `at`; for a clone from
before the log, the commit of `origin/main`, at its commit time):
  * `ordpar/changes.md`, every deploy: its last commit must be newer than that snapshot;
  * `ordpar/library-changes.md`: it must exist in HEAD, and when the library changed, its last
    commit must be newer than that snapshot. "Changed": a fingerprint of `out/build.json`'s
    `site_stats` and `change_notice` counts (`library_fingerprint`), recorded in the deploy log with
    every published snapshot, differs from the last snapshot's, or that snapshot has none (every
    push before decisions 109).
A failing check refuses, naming the step (write the entry, commit it, run prepare again), before
the gate. `--skip-changes "<reason>"` (a reason required) lets through a re-deploy with nothing
reader-visible to say: the checks still run, and when one fails the override is appended, with the
build and the checks it skipped, to OVERRIDE_LOG and printed. `rollback` does not run `prepare`, so
it never needs a list entry (the rollback is recorded afterwards as a deploy).

**The gate (decisions 103).** `prepare` then runs every test file, `tests/test_*.py` and
`ordpar/tests/test_*.py` (the browser tests against the build being deployed: `ORDPAR_TEST_OUT`), in
parallel (`--jobs`, at most BROWSER_JOBS of them browser files), and refuses on any failure, naming the failing
files, before it touches the clone. `--skip-tests "<reason>"` (a reason required) lets an urgent fix
through: the tests still run, and the override is appended, with the build and the failing files, to
OVERRIDE_LOG (`ordpar/deploy-overrides.jsonl`, in the repo) and printed. The gate adds about a
minute and a half to a deploy (111 files: 86 s at 8 at once, 123 s at 4, 313 s one by one; 2026-10-23);
by 2026-10-27, 175 files, 1,017 s with the browser files one at a time, 436 s and 426 s with three (site
decisions 145). `test` runs the gate alone, nothing copied: the full suite for a build's brief.

**The reports' receiver (site decisions 166).** Before anything else, `prepare` refuses a build
whose reports receiver — `out/build.json`'s `reports_166` and the address written into the shipped
`report.js`, `ordpar.js` and `shell-pages.js` — is anything but empty (reports off) or `https://` on
a public host name (`report_address_problem`: not http, not an IP address, not localhost or a local
name), or that has reports on but no `/privacy/` page with its section on reports (the form links
it; 2026-11-05), and says why. A look build (`ORDPAR_REPORT_RECEIVER`, the receiver's stand-in on the home
network, `ordpar/receiver/README.md` § A look build) can so never be published by mistake. The
README's `[if reports]` follows the same record.

**The check after the push.** `push` then waits (up to `--wait` seconds, default 900) until
`<site>/offline/version.json` names the build just pushed, and runs the browser tests
(`ordpar/tests/test_ordpar_browser_*.py`) against the site with `ORDPAR_TEST_BASE`. A failure undoes
nothing: it prints the failing files and the rollback commands. `verify` runs this check alone
(for the snapshot last pushed); `push --no-verify` skips it.

**The rollback.** `rollback` takes the previous good published snapshot (the deploy log, or the
remote-tracking branch's reflog; never one a rollback left, never one whose latest check failed; `--to REV`
names one) and commits its files unchanged, build id included, as a new snapshot: an installed
offline copy updates whenever `version.json` names a build different from its own, so a copy that
took the bad build goes back, and one that never took it sees its own build and does nothing
(`docs/offline-app.md` § 6; the session's change of 2026-10-23, after the build found a new id
needless). Like `prepare`, it never pushes; `push` publishes it.

**Two hosts (site decisions 156).** The offline copy's packs (`offline/*.bin`) and the audio names
files (`audio/o/<k>.<hash>.json`) are served by the files Worker (FILES_SITE, Workers static assets
on Cloudflare, `ordpar/files-worker/`), not by GitHub Pages, wherever the build's own scripts say
so (its `site/audio.js` and `site/offline.js` name FILES_SITE; a build from before the move, or a
snapshot of one, is published whole, as before). For such a build:
  * `prepare` fills the Worker's assets folder (ASSETS: `files_assets` in the local paths, else
    `ordpar-files` beside the clone; `--assets DIR`) with every pack and names file the build names,
    plus every one named by the snapshots `push` keeps a ref to (`refs/ordpar/pushed/*`), the live one
    and the one `rollback` would restore, so an open tab, an installed copy updating or a rollback
    never misses a file (for such a snapshot from before the move, its packs, written from the
    snapshot itself: a copy already on a later build fetches a restored snapshot's packs from the
    Worker); it removes from the folder what none of them names (never from Cloudflare:
    an earlier version keeps its files there); writes the Worker's `_headers` and `files.json` (every
    file with its size and SHA-256: what the Worker serves, read back by the check below); refuses
    above Cloudflare's FILE_CAP files or FILE_SIZE_CAP bytes a file; leaves the moved files out of the
    Pages snapshot (`moved`); and prints the one `wrangler deploy` command that uploads the folder
    (`files_command`), which is run before `push`;
  * `push` refuses unless the files Worker serves every file the snapshot names (`files_check`: its
    `files.json`, then a few HEAD requests, with this tool's own User-Agent, since workers.dev answers
    a default library agent with error 1010), and says what to run; `rollback` makes the same check
    for the snapshot it restores, and for one from before the move, once a build after the move has
    been published (`worker_used`), checks its packs; `files` makes it alone.

What is published: every file of `out/` except EXCLUDE and the moved files (prototypes and the build's own report,
which names local paths), plus `.nojekyll` (GitHub must not run Jekyll over the files) and `CNAME`
(`ordpar.no`; the docs are silent on a force-pushed branch without it, so every snapshot carries it —
`docs/sessions/2026-09-19-ordpar-site-review/evidence/reports/github-pages-deploy-2026-10-20-lookup-web.md`),
and `README.md`, the published repository's front page on GitHub: the About page's own source,
`ordpar/about.md`, with its README-only note on the repository's files and the numbers of the build
being published, read from `out/build.json` (`site_stats`), rendered by `sitegen/about.py` (one text
for both, site decisions 63, Robin 2026-10-22; until then a copy of `ordpar/deploy-README.md`, now
retired). `out/` has no README of its own, so nothing is overwritten. `readme --out FILE` renders it
alone, for a check without touching the clone.
The clone lives on E: (C: is nearly full) and is kept between deploys: the old snapshot's objects
stay in it, so a push sends only what changed, and `push` keeps a ref to each of the last KEEP
snapshots it published (`refs/ordpar/pushed/*`) and a line for each in the clone's deploy log
(`.git/ordpar-deploys.jsonl`), so a rollback finds them. GitHub Pages limits a site to 1 GB;
`prepare` refuses above LIMIT.

For tests: `--clone DIR` (an existing scratch clone with its own `origin`; `prepare` initialises
only the real one), `--out DIR`, `--log FILE` (the override log), `--test-dir DIR` (repeatable;
replaces the two test folders, and says so), `--site URL`, `--repo DIR` (the repository whose change
lists are checked), `--assets DIR` (the files Worker's folder), `--files-site URL` (the files Worker
checked).
"""
import argparse, concurrent.futures, datetime, glob, hashlib, io, ipaddress, json, os, re, shutil, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ordpar", "out")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_paths  # noqa: E402  -- one machine's paths

# the real clone is this machine's, named in ordpar/local-paths.json ("deploy_clone"); unset, a
# step needs --clone (no private path in the code)
CLONE = local_paths.get("deploy_clone")
REAL_CLONE = CLONE
REMOTE = "https://github.com/ordpar/ordpar.github.io.git"
DOMAIN = "ordpar.no"
SITE = "https://" + DOMAIN
BUILD_JSON = os.path.join(OUT, "build.json")   # the build's report: the README's numbers
BRANCH = "main"
LIMIT = 1_000_000_000          # GitHub Pages: "no larger than 1 GB", counted strictly
#: Top-level entries of out/ never published: the prototypes (decisions 53, 54; the demo pages) and
#: the build's report (local paths).
EXCLUDE = {"compare-53", "t54", "demo.html", "demo-full.html", "build.json"}
#: The gate's test folders (decisions 101, 103).
TEST_DIRS = [os.path.join(ROOT, "tests"), os.path.join(ROOT, "ordpar", "tests")]
#: The two change lists (decisions 95), relative to the repository; `prepare` checks them (decisions 109).
CHANGES = "ordpar/changes.md"
LIBRARY_CHANGES = "ordpar/library-changes.md"
REPO = ROOT                           # the repository whose lists are checked (`--repo`, for tests)
#: Every `--skip-tests` and `--skip-changes` override, one JSON line each (in the repo, committed with the session's work).
OVERRIDE_LOG = os.path.join(ROOT, "ordpar", "deploy-overrides.jsonl")
DEPLOY_LOG = "ordpar-deploys.jsonl"   # in the clone's .git: every push, check and rollback
PENDING = "ordpar-pending.json"       # in the clone's .git: what the unpushed snapshot is
KEEP = 3                              # published snapshots kept by a ref (refs/ordpar/pushed/*)
TEST_TIMEOUT = 1800                   # seconds, per test file
JOBS = min(8, os.cpu_count() or 4)    # the gate's test files run at once
#: the browser files run at once, within JOBS (site decisions 145, Robin 2026-10-27: one at a time
#: until then; each file serves the build on its own free port and starts its own Edge profile)
BROWSER_JOBS = 3
POLL = 15                             # seconds between two looks at the site's version.json
#: Site decisions 156: the files Worker, which serves the packs and the names files to the site
#: (the same address as in `ordpar/site/offline.js` and `audio.js` FILES), its source folder, and
#: Cloudflare's limits on Workers static assets (Workers limits page: "Files per Worker version |
#: 20,000", "Individual file size | 25 MiB")
FILES_SITE = "https://ordpar-files.ordpar.workers.dev"
FILES_WORKER = os.path.join(ROOT, "ordpar", "files-worker")
FILES_LIST = "files.json"             # in the assets folder: every file served, its size and SHA-256
FILE_CAP = 20_000
FILE_SIZE_CAP = 25 * 1024 * 1024
#: the assets folder (`--assets`, `files_assets` in the local paths); None: `ordpar-files` beside the clone
ASSETS = local_paths.get("files_assets")
#: workers.dev refuses a default library User-Agent (error 1010) before the Worker answers
USER_AGENT = "ordpar-deploy/1 (+https://ordpar.no)"
#: the HEAD requests `files_check` makes after the list: the files it samples
FILES_SAMPLE = 4


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def git(*args, check=True, capture=False):
    r = subprocess.run(["git", "-C", CLONE] + list(args), text=True, encoding="utf-8",
                       errors="replace", capture_output=capture)
    if check and r.returncode != 0:
        sys.exit("git %s failed (%d)%s" % (" ".join(args), r.returncode,
                                           (": " + r.stderr) if capture else ""))
    return r


def git_out(*args):
    """stdout of a git command, stripped; None if it failed."""
    r = git(*args, check=False, capture=True)
    return r.stdout.strip() if r.returncode == 0 else None


def tree_bytes(path):
    n = files = 0
    for dp, dn, fn in os.walk(path):
        if ".git" in dn:
            dn.remove(".git")
        for f in fn:
            n += os.path.getsize(os.path.join(dp, f))
            files += 1
    return n, files


def readme_text(build_json=None):
    """The README.md the clone gets: `ordpar/about.md` with its README lines, the numbers the
    build recorded (`site_stats`). Exits if the build recorded none."""
    build_json = build_json or BUILD_JSON
    sys.path.insert(0, ROOT)
    from ordpar.sitegen import about
    try:
        with io.open(build_json, encoding="utf-8") as f:
            stats = json.load(f).get("site_stats")
    except (OSError, ValueError) as e:
        sys.exit("cannot read %s: %s" % (build_json, e))
    if not stats:
        sys.exit("%s has no site_stats: rebuild with build_site.py" % build_json)
    # site decisions 166: the About text's `[if reports]` as this build's pages have it (its
    # `reports_166` record; a build from before it, the committed switch)
    rec = (read_json(build_json) or {}).get("reports_166")
    return about.readme(stats, reports=bool(rec.get("receiver")) if isinstance(rec, dict) else None)


#: The shipped scripts that carry the reports' switch (site decisions 166: `report.js`, written into
#: both bundles by the article build, `sitegen/page.py` `report_js`), in the long class names and
#: in the short ones the pages link (`site/c/`, site decisions 156 part B)
REPORT_SCRIPTS = ("site/report.js", "site/ordpar.js", "site/shell-pages.js",
                  "site/c/report.js", "site/c/ordpar.js", "site/c/shell-pages.js")
_REPORT_ASSIGN = re.compile(r"""\bREPORT_RECEIVER\s*=\s*(["'])(.*?)\1""")
#: Host names that never reach the public: this computer, the home network's own names
_LOCAL_NAMES = ("localhost",)
_LOCAL_SUFFIXES = (".localhost", ".local", ".lan", ".home", ".internal", ".intranet",
                   ".localdomain", ".home.arpa", ".test", ".invalid", ".example")


def report_address_problem(address):
    """Why the reports' receiver `address` may not be published (site decisions 166), or None: it
    must be empty (reports off) or `https://` on a public host name — not http, not an IP address
    (a home network's 192.168.…, this computer's 127.0.0.1), not localhost or a local name. A look
    build for :8098 (ORDPAR_REPORT_RECEIVER) points at the receiver's stand-in on the home network,
    so it can never pass."""
    if not address:
        return None
    try:
        u = urllib.parse.urlsplit(address)
        host = (u.hostname or "").rstrip(".").lower()
    except ValueError:
        return "%r is not an address" % address
    if u.scheme != "https":
        return "%s is not https" % address
    if not host:
        return "%s has no host" % address
    try:
        ipaddress.ip_address(host)
        return "%s is an IP address, not the receiver's public name (a local or home-network address)" % address
    except ValueError:
        pass
    if host in _LOCAL_NAMES or host.endswith(_LOCAL_SUFFIXES) or "." not in host:
        return "%s is a local name, not reachable from the internet" % address
    return None


def report_addresses(out):
    """Every reports receiver address the build in `out` names: [(where, address)] — `build.json`'s
    record (`reports_166.receiver`) and each assignment in the shipped scripts (REPORT_SCRIPTS);
    empty ones included, so a mismatch shows."""
    found = []
    bj = read_json(os.path.join(out, "build.json")) or {}
    rec = bj.get("reports_166")
    if isinstance(rec, dict) and "receiver" in rec:
        found.append(("build.json reports_166 (from %s)" % rec.get("source", "?"), rec.get("receiver") or ""))
    for rel in REPORT_SCRIPTS:
        try:
            with io.open(os.path.join(out, rel), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        for m in _REPORT_ASSIGN.finditer(text):
            found.append(("out/" + rel, m.group(2)))
    return found


#: The privacy page's section the report form links (site decisions 166: `report.js` PRIVACY_HREF)
PRIVACY_PAGE = os.path.join("privacy", "index.html")
PRIVACY_REPORTS_ID = 'id="reporting-a-mistake"'


def check_reports(out):
    """`prepare`'s guard (site decisions 166): a line for each reports address in the build that may
    not be published (`report_address_problem`), one when the build's record and its shipped
    scripts disagree, and one when reports are on but the build has no `/privacy/` page with its
    section on reports (the form links `/privacy/#reporting-a-mistake`; 2026-11-05); [] when all is
    well (reports off, or on with a public https receiver and the page)."""
    found = report_addresses(out)
    problems = ["%s: %s" % (where, why) for where, addr in found
                for why in [report_address_problem(addr)] if why]
    if len({addr for _w, addr in found}) > 1:
        problems.append("the build names different addresses: %s"
                        % "; ".join("%s %r" % (w, a) for w, a in found))
    if any(addr for _w, addr in found):
        try:
            with io.open(os.path.join(out, PRIVACY_PAGE), encoding="utf-8") as f:
                page = f.read()
        except OSError:
            page = None
        if page is None:
            problems.append("reports are on but the build has no /privacy/ page: the report form links "
                            "/privacy/#reporting-a-mistake (turn chrome.PRIVACY on, or reports off)")
        elif PRIVACY_REPORTS_ID not in page:
            problems.append("reports are on but /privacy/ has no section on reports (%s), which the "
                            "report form links" % PRIVACY_REPORTS_ID)
    return problems


def write_readme(path, build_json=None):
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(readme_text(build_json))


def read_json(path):
    try:
        with io.open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def build_of(out):
    """What the build in `out` is: its stamp, its time, and the offline build id the app sees."""
    bj = read_json(os.path.join(out, "build.json")) or {}
    vj = read_json(os.path.join(out, "offline", "version.json")) or {}
    return {"built_at": bj.get("built_at"), "stamp": bj.get("stamp"), "offline_build": vj.get("build")}


# ------------------------------------------------------------------------------------- the gate

def test_files(dirs):
    files = []
    for d in dirs:
        files += sorted(glob.glob(os.path.join(d, "test_*.py")))
    return files


def _summary(text):
    """unittest's last verdict line ("OK", "OK (skipped=2)", "FAILED (failures=1)"), or ''."""
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("OK") or line.startswith("FAILED"):
            return line
    return ""


def run_tests(files, env_extra, jobs=JOBS, browser_jobs=BROWSER_JOBS):
    """Run each file as `python <file>` from the repo root, `jobs` at a time, at most `browser_jobs`
    of them browser files (each starts its own Edge; site decisions 145). Returns
    ([{file, rc, seconds, summary, tail}], seconds)."""
    env = dict(os.environ)
    env.pop("ORDPAR_TEST_BASE", None)
    env.update(env_extra)
    env["PYTHONIOENCODING"] = "utf-8"
    import threading
    browser_lock = threading.BoundedSemaphore(max(1, browser_jobs))

    def one(f):
        lock = browser_lock if "browser" in os.path.basename(f) else None
        if lock:
            lock.acquire()
        t0 = time.time()
        try:
            p = subprocess.run([sys.executable, f], cwd=ROOT, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=TEST_TIMEOUT)
            rc, text = p.returncode, (p.stdout or "") + (p.stderr or "")
        except subprocess.TimeoutExpired:
            rc, text = -1, "timed out after %d s" % TEST_TIMEOUT
        finally:
            if lock:
                lock.release()
        return {"file": shown(f), "rc": rc,
                "seconds": round(time.time() - t0, 1), "summary": _summary(text),
                "tail": "\n".join(text.strip().splitlines()[-25:])}

    t0 = time.time()
    # the browser files first, so their lanes overlap the rest
    order = sorted(files, key=lambda f: "browser" not in os.path.basename(f))
    with concurrent.futures.ThreadPoolExecutor(max(1, jobs)) as ex:
        results = list(ex.map(one, order))
    results.sort(key=lambda r: r["file"])
    return results, round(time.time() - t0, 1)


def report_tests(results, seconds, label):
    failed = [r for r in results if r["rc"] != 0]
    skipped = [r for r in results if "skipped" in r["summary"]]
    for r in failed:
        print("---- FAILED: %s (exit %s, %.0f s)\n%s" % (r["file"], r["rc"], r["seconds"], r["tail"]))
    print("%s: %d test files in %.0f s; %d failed%s" % (
        label, len(results), seconds, len(failed),
        "" if not skipped else "; with skips: " + ", ".join(
            "%s (%s)" % (r["file"], r["summary"]) for r in skipped)))
    return [r["file"] for r in failed]


def gate(out, dirs, jobs, browser_jobs=BROWSER_JOBS):
    files = test_files(dirs)
    if not files:
        sys.exit("refused: no test files in %s" % ", ".join(dirs))
    if dirs != TEST_DIRS:
        print("gate: NOT the full gate, only %s" % ", ".join(dirs))
    print("gate: running %d test files against %s ..." % (len(files), out))
    results, seconds = run_tests(files, {"ORDPAR_TEST_OUT": os.path.abspath(out)}, jobs, browser_jobs)
    return report_tests(results, seconds, "gate"), seconds


def log_override(path, out, reason, failing, seconds):
    entry = {"at": now_iso(), "build": build_of(out), "reason": reason, "failing": failing,
             "gate_seconds": seconds}
    if is_scratch():
        entry["clone"] = CLONE
    with io.open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print("OVERRIDE logged in %s:\n%s" % (path, json.dumps(entry)))


# ----------------------------------------------------------------------------- the change lists

def repo_git(*args):
    """stdout of a git command in REPO, stripped; None if it failed."""
    r = subprocess.run(["git", "-C", REPO] + list(args), text=True, encoding="utf-8", errors="replace",
                       capture_output=True)
    return r.stdout.strip() if r.returncode == 0 else None


def committed_at(rel):
    """Unix time of the last commit on REPO's HEAD touching `rel`, or None if HEAD does not hold it."""
    if repo_git("cat-file", "-e", "HEAD:" + rel) is None:
        return None
    t = repo_git("log", "-1", "--format=%ct", "HEAD", "--", rel)
    return int(t) if t else None


def library_counts(build):
    """The dictionary's content as a library entry reports it: `site_stats` whole (its counts and
    the source snapshot's date) and `change_notice`'s counts (its numbers, its per-kind tables, and
    the length of each list and of the per-article notice map)."""
    cn = {}
    for k, v in (build.get("change_notice") or {}).items():
        if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):
            cn[k] = v                                  # groups, about: {kind: {articles, corrections}}
        elif isinstance(v, (dict, list)):
            cn[k] = len(v)                             # the lists, the notice map
        else:
            cn[k] = v
    return {"site_stats": build.get("site_stats") or {}, "change_notice": cn}


def library_fingerprint(build_json=None):
    """(fingerprint, totals): a 16-hex hash of `library_counts`, and `site_stats.articles` (shown in
    a refusal). Exits if the build report cannot be read."""
    build = read_json(build_json or BUILD_JSON)
    if build is None:
        sys.exit("cannot read %s" % (build_json or BUILD_JSON))
    text = json.dumps(library_counts(build), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            (build.get("site_stats") or {}).get("articles"))


def last_published():
    """The last published snapshot, {commit, at (unix), entry (its deploy-log line, or {})}, or None
    when nothing was pushed: the deploy log's newest push at its time `at`; for a clone from before
    the log, the newest commit of the remote-tracking branch at its commit time (`pushed_history`)."""
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        return None
    hist = pushed_history()
    if not hist:
        return None
    c, e = hist[0]
    if e.get("at"):
        at = int(datetime.datetime.fromisoformat(e["at"]).timestamp())
    else:
        at = int(git_out("log", "-1", "--format=%ct", c) or 0)
    return {"commit": c, "at": at, "entry": e}


def _iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()


def check_changes(fingerprint, totals):
    """The change-list checks (decisions 109): [(check, message)] for each that fails; [] if both pass."""
    if repo_git("rev-parse", "--verify", "-q", "HEAD") is None:
        sys.exit("refused: %s is not a git repository with a commit; the change lists cannot be checked"
                 % REPO)
    last = last_published()
    since = last["at"] if last else None
    what = ("the last published snapshot (%s, published %s)" % (last["commit"][:11], _iso(since))
            if last else "the first deploy (nothing published yet)")
    fails = []

    def edited(rel):
        return " (the file has uncommitted edits: commit them)" if repo_git(
            "status", "--porcelain", "--", rel) else ""

    t = committed_at(CHANGES)
    if t is None or (since is not None and t <= since):
        fails.append(("changes", "%s has no commit since %s%s%s.\n  Write this deploy's entry in it "
                      "(decisions 95), commit it, and run prepare again." % (
                          CHANGES, what, "" if t is None else "; its last commit is " + _iso(t),
                          edited(CHANGES))))
    t = committed_at(LIBRARY_CHANGES)
    before = ((last or {}).get("entry") or {}).get("library")
    changed = before != fingerprint                    # no fingerprint recorded counts as changed
    if t is None:
        fails.append(("library-changes", "%s is not in the repository%s.\n  Create it with a baseline "
                      "entry (this build's totals from out/build.json site_stats, no changes listed; "
                      "decisions 109), commit it, and run prepare again." % (
                          LIBRARY_CHANGES, " (it exists but is not committed)"
                          if os.path.exists(os.path.join(REPO, LIBRARY_CHANGES)) else "")))
    elif changed and since is not None and t <= since:
        fails.append(("library-changes", "the library changed since %s (%s), and %s has no commit "
                      "since; its last commit is %s%s.\n  Write this deploy's entry in it (the new "
                      "totals and what changed), commit it, and run prepare again." % (
                          what, ("article totals %s -> %s" % (
                              json.dumps(last["entry"].get("library_totals")), json.dumps(totals)))
                          if before else "no fingerprint recorded for it",
                          LIBRARY_CHANGES, _iso(t), edited(LIBRARY_CHANGES))))
    if not fails:
        print("change lists: since %s, %s committed; %s" % (
            what, CHANGES, ("%s committed" % LIBRARY_CHANGES) if changed
            else "the library unchanged (fingerprint %s), so no %s entry needed" % (fingerprint,
                                                                                    LIBRARY_CHANGES)))
    return fails


def log_skip_changes(path, out, reason, fails):
    entry = {"at": now_iso(), "build": build_of(out), "override": "--skip-changes", "reason": reason,
             "skipped": [k for k, _m in fails]}
    if is_scratch():
        entry["clone"] = CLONE
    with io.open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print("OVERRIDE logged in %s:\n%s" % (path, json.dumps(entry)))


def shown(path):
    """A path relative to the repository where it can be, else absolute: `relpath` raises across
    drives (a test folder on C: while the checkout is on E:, the public export's run, 2026-11-12)."""
    try:
        return os.path.relpath(path, ROOT).replace(os.sep, "/")
    except ValueError:
        return os.path.abspath(path).replace(os.sep, "/")


def is_scratch():
    """True when CLONE is not the machine's real clone (a test's, given by --clone)."""
    return REAL_CLONE is None or os.path.abspath(CLONE) != os.path.abspath(REAL_CLONE)


# ---------------------------------------------------------------------- the files Worker (156)

_NAMES_HASH = re.compile(r"\bNAMES_HASH\s*=\s*(\[[^\]]*\])")


def moved(rel):
    """True for a path of `out/` (forward slashes) that the files Worker serves instead of GitHub
    Pages, for a build that fetches from it (site decisions 156): an offline pack or bundle
    (`offline/*.bin`) and every names file (`audio/…json`). `offline/version.json` and
    `offline/manifest.json` stay on Pages."""
    rel = rel.replace("\\", "/")
    return (rel.startswith("offline/") and rel.endswith(".bin") and rel.count("/") == 1) or \
        (rel.startswith("audio/") and rel.endswith(".json"))


def out_reader(out):
    """A reader of a built folder: rel path -> its text, or None."""
    def read(rel):
        try:
            with io.open(os.path.join(out, rel), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None
    return read


def rev_reader(rev):
    """A reader of a snapshot in the clone: rel path -> its text at `rev`, or None."""
    def read(rel):
        r = git("show", "%s:%s" % (rev, rel), check=False, capture=True)
        return r.stdout if r.returncode == 0 else None
    return read


def rev_bytes(rev, rel):
    """The bytes of `rel` in the clone's snapshot `rev`, or None."""
    r = subprocess.run(["git", "-C", CLONE, "cat-file", "blob", "%s:%s" % (rev, rel)], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def manifest_packs(read):
    """{`offline/<name>`: its SHA-256 or None} for every bundle and pack the manifest of a build or
    snapshot (`read`) names, whatever its scripts fetch from."""
    try:
        man = json.loads(read("offline/manifest.json") or "null") or {}
    except ValueError:
        man = {}
    return {"offline/" + p["name"]: p.get("sha256")
            for p in (man.get("bundles") or []) + (man.get("packs") or []) if p.get("name")}


def named_files(read):
    """(files, fetches) for a build or snapshot (`read`, `out_reader` or `rev_reader`): `fetches`
    True when its scripts fetch from the files Worker (`site/audio.js` and `site/offline.js` name
    FILES_SITE), and then `files` every path the Worker must serve for it: each bundle and pack its
    `offline/manifest.json` names (`offline/<name>`), and each names file in order the map in its
    `site/audio.js` names (`audio/o/<k>.<hash>.json`). A build from before the move: (set(), False),
    its files being in the snapshot itself."""
    js, off = read("site/audio.js"), read("site/offline.js")
    if not js or not off or FILES_SITE not in js or FILES_SITE not in off:
        return set(), False
    files = set(manifest_packs(read))
    m = _NAMES_HASH.search(js)
    if m:
        for k, h in enumerate(json.loads(m.group(1))):
            if h:
                files.add("audio/o/%d.%s.json" % (k, h))
    return files, True


def assets_dir():
    """The files Worker's assets folder: `--assets`, `files_assets` in the local paths, or
    `ordpar-files` beside the clone."""
    return ASSETS or os.path.join(os.path.dirname(os.path.abspath(CLONE)), "ordpar-files")


def kept_snapshots():
    """The snapshots whose files the assets folder keeps: those `push` keeps a ref to
    (`refs/ordpar/pushed/*`, the last KEEP), the live one, and the one `rollback` would restore."""
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        return []
    revs = (git_out("for-each-ref", "--format=%(objectname)", "refs/ordpar/pushed/") or "").split()
    live = live_commit()
    if live:
        revs.append(live)
        try:
            revs.append(rollback_target()[0])
        except SystemExit:                             # nothing to roll back to
            pass
    out = []
    for r in revs:
        if r not in out:
            out.append(r)
    return out


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


#: the environment variable that holds the files Worker's Cloudflare token (never a file here)
TOKEN_VAR = "ORDPAR_FILES_TOKEN"


def files_command(assets):
    """The one command that uploads the assets folder (Bash, from anywhere): Wrangler under Node,
    never `bun x` (under bun, `deploy` exits with nothing done), first on PATH (the folder of the
    `node` this process finds, else a placeholder), from the Worker's folder, with the account's
    token from TOKEN_VAR for this command only (`ordpar/files-worker/README.md` § Deploying)."""
    node = shutil.which("node")
    node = os.path.dirname(node).replace("\\", "/") if node else "<the folder holding node.exe>"
    if re.match(r"[A-Za-z]:/", node):              # Bash's PATH separates by ":": /e/… not E:/…
        node = "/" + node[0].lower() + node[2:]
    return ('cd "%s" && env -u CLOUDFLARE_ACCOUNT_ID PATH="%s:$PATH" CLOUDFLARE_API_TOKEN="$%s" '
            'npx wrangler deploy --assets "%s"' % (
                FILES_WORKER.replace("\\", "/"), node, TOKEN_VAR,
                os.path.abspath(assets).replace("\\", "/")))


def fill_assets(out, assets):
    """Fill the files Worker's assets folder for the build in `out` (site decisions 156; the module
    doc): every file the build names, copied from `out/`; every file a kept snapshot from after the
    move names (`kept_snapshots`), kept from the folder; and every pack a kept snapshot from before
    the move names (`manifest_packs`), written from the snapshot itself (`rev_bytes`) where the
    folder lacks it and checked against its manifest's SHA-256, because a copy already on a later
    build fetches the packs of a restored snapshot from the Worker. What none names is removed from
    the folder. Writes `_headers` (from `ordpar/files-worker/`) and `files.json`. -> {files, bytes,
    copied, removed, from_snapshots, lost: {snapshot: [paths the folder lacks]}, problems: [why it
    cannot be deployed]}."""
    need, problems, lost = {}, [], {}
    files, _fetches = named_files(out_reader(out))
    for rel in sorted(files):
        src = os.path.join(out, rel)
        if not os.path.isfile(src):
            problems.append("the build names %s, which out/ does not hold" % rel)
        need[rel] = src
    from_snapshots = 0
    for rev in kept_snapshots():
        read = rev_reader(rev)
        snap, fetches = named_files(read)
        if fetches:
            for rel in sorted(snap - set(need)):
                have = os.path.join(assets, rel)
                if os.path.isfile(have):
                    need[rel] = have
                else:
                    lost.setdefault(rev[:11], []).append(rel)
            continue
        # a snapshot from before the move: its packs, which it holds itself
        for rel, sha in sorted(manifest_packs(read).items()):
            if rel in need:
                continue
            have = os.path.join(assets, rel)
            if not os.path.isfile(have):
                body = rev_bytes(rev, rel)
                if body is None:
                    lost.setdefault(rev[:11], []).append(rel)
                    continue
                if sha and hashlib.sha256(body).hexdigest() != sha:
                    problems.append("%s in the snapshot %s is not its manifest's SHA-256" % (rel, rev[:11]))
                    continue
                os.makedirs(os.path.dirname(have), exist_ok=True)
                with open(have, "wb") as fh:
                    fh.write(body)
                from_snapshots += 1
            need[rel] = have
    copied = removed = 0
    for rel, src in sorted(need.items()):
        dst = os.path.join(assets, rel)
        if os.path.abspath(src) == os.path.abspath(dst) or not os.path.isfile(src):
            continue
        if not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
    for top in ("offline", "audio"):
        for dp, _dn, fn in os.walk(os.path.join(assets, top)):
            for f in fn:
                rel = os.path.relpath(os.path.join(dp, f), assets).replace(os.sep, "/")
                if rel not in need:
                    os.remove(os.path.join(dp, f))
                    removed += 1
    os.makedirs(assets, exist_ok=True)
    shutil.copy2(os.path.join(FILES_WORKER, "_headers"), os.path.join(assets, "_headers"))
    listing, total = {}, 0
    for rel in sorted(need):
        path = os.path.join(assets, rel)
        if not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        total += size
        if size > FILE_SIZE_CAP:
            problems.append("%s is %d bytes, over the Workers static assets limit of %d a file"
                            % (rel, size, FILE_SIZE_CAP))
        listing[rel] = {"size": size, "sha256": _sha256(path)}
    with io.open(os.path.join(assets, FILES_LIST), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"files": listing}, fh, sort_keys=True, separators=(",", ":"))
    count = len(listing) + 2                           # _headers, files.json
    if count > FILE_CAP:
        problems.append("%d files is over the Workers static assets limit of %d a version"
                        % (count, FILE_CAP))
    return {"files": count, "bytes": total, "copied": copied, "removed": removed,
            "from_snapshots": from_snapshots, "lost": lost, "problems": problems}


def _request(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={
        "User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
    return urllib.request.urlopen(req, timeout=30)


def worker_files(read, restore=False):
    """(files, needed): what the files Worker must serve for the build or snapshot `read`, and
    whether it must serve anything. A build whose scripts fetch from it: `named_files`. One from
    before the move: nothing to publish it; but to RESTORE it (`restore`, a rollback), its packs
    (`manifest_packs`), since a copy already on a later build fetches them from the Worker."""
    files, fetches = named_files(read)
    if fetches or not restore:
        return files, fetches
    files = set(manifest_packs(read))
    return files, bool(files)


def files_check(read, site=None, restore=False):
    """Why the files Worker does not yet serve every file the build or snapshot `read` needs
    (`worker_files`; `restore` for a snapshot a rollback restores), or [] when it does or when
    nothing is needed (site decisions 156). Reads the Worker's `files.json` (each file and, for a
    pack, its SHA-256 against the manifest's), then HEADs up to FILES_SAMPLE of the files, which
    must answer 200."""
    site = (site or FILES_SITE).rstrip("/")
    files, fetches = worker_files(read, restore)
    if not fetches:
        return []
    try:
        with _request("%s/%s?t=%d" % (site, FILES_LIST, int(time.time() * 1000))) as r:
            served = json.loads(r.read().decode("utf-8")).get("files") or {}
    except Exception as e:                             # not deployed yet, the network, a bad answer
        return ["cannot read %s/%s: %s" % (site, FILES_LIST, e)]
    shas = manifest_packs(read)
    missing = sorted(f for f in files if f not in served)
    wrong = sorted(f for f in files if f in served and shas.get(f)
                   and served[f].get("sha256") != shas[f])
    problems = []
    if missing:
        problems.append("%d file(s) the snapshot names are not served by %s: %s%s" % (
            len(missing), site, ", ".join(missing[:8]), " …" if len(missing) > 8 else ""))
    if wrong:
        problems.append("%d pack(s) served with another SHA-256 than the manifest's: %s"
                        % (len(wrong), ", ".join(wrong[:8])))
    if problems:
        return problems
    names = sorted(files)
    step = max(1, len(names) // FILES_SAMPLE)
    for rel in names[::step][:FILES_SAMPLE]:
        try:
            with _request("%s/%s" % (site, rel), "HEAD") as r:
                status = r.status
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception as e:
            status = "unreachable (%s)" % e
        if status != 200:
            problems.append("HEAD %s/%s answered %s" % (site, rel, status))
    return problems


def check_files(read, what, site=None, command=None, restore=False):
    """`files_check`, printed; exits naming the problems and what to run when there are any."""
    problems = files_check(read, site, restore)
    if problems:
        sys.exit("refused: the files Worker does not serve every file %s names:\n%s\nUpload the assets "
                 "folder first (the command prepare printed%s), then run this again." % (
                     what, "\n".join("- " + p for p in problems),
                     ":\n    " + command if command else ""))
    files, fetches = worker_files(read, restore)
    if fetches and not named_files(read)[1]:
        print("files Worker: serves all %d packs of %s (a build from before the move), for the copies "
              "on a later build" % (len(files), what))
    else:
        print("files Worker: %s" % ("serves all %d files %s names" % (len(files), what) if fetches
                                    else "%s fetches nothing from it (a build from before the move)" % what))


# ---------------------------------------------------------------------------------- the snapshot

def init_clone():
    os.makedirs(CLONE, exist_ok=True)
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        if is_scratch():
            sys.exit("refused: %s is not a clone; a scratch clone must exist with its own origin" % CLONE)
        subprocess.run(["git", "init", "-q", "-b", BRANCH, CLONE], check=True)
        git("remote", "add", "origin", REMOTE)
        git("config", "core.autocrlf", "false")       # publish the bytes as built


def commit_snapshot(message):
    """Commit the clone's working tree as the one commit of BRANCH (an orphan replaces the old)."""
    if git_out("rev-parse", "--abbrev-ref", "HEAD") != "snapshot" and \
            git_out("rev-parse", "--verify", "-q", "refs/heads/snapshot"):
        git("branch", "-D", "snapshot")                # a leftover of a run that stopped half-way
    git("checkout", "-q", "--orphan", "snapshot")
    git("add", "-A")
    git("-c", "user.name=Ordpar build", "-c", "user.email=post@ordpar.no",
        "commit", "-q", "-m", message)
    if git("rev-parse", "--verify", "-q", BRANCH, check=False, capture=True).returncode == 0:
        git("branch", "-D", BRANCH)
    git("branch", "-m", BRANCH)
    print("snapshot:", git("log", "--oneline", "-1", capture=True).stdout.strip())


def pending_path():
    return os.path.join(CLONE, ".git", PENDING)


def _moved_ignore(out):
    """A `copytree` ignore that leaves out every file `moved` names (site decisions 156)."""
    def ignore(folder, names):
        rel = os.path.relpath(folder, out).replace(os.sep, "/")
        return {n for n in names if moved(n if rel == "." else rel + "/" + n)}
    return ignore


def prepare(skip_reason=None, dirs=None, jobs=JOBS, override_log=None, skip_changes=None):
    if not os.path.isfile(os.path.join(OUT, "index.html")):
        sys.exit("no built site at %s" % OUT)
    problems = check_reports(OUT)                      # site decisions 166: no look build published
    if problems:
        sys.exit("refused: this build's reports receiver cannot be published:\n%s\nA look build "
                 "(ORDPAR_REPORT_RECEIVER, ordpar/receiver/README.md § A look build) is for :8098 "
                 "only: rebuild without it, or with the Worker's https address, and run prepare "
                 "again." % "\n".join("- " + p for p in problems))
    readme = readme_text()                             # before the clone is touched
    fingerprint, totals = library_fingerprint()
    fails = check_changes(fingerprint, totals)         # decisions 109: seconds, before the gate
    if fails and not skip_changes:
        sys.exit("refused: %s for this deploy:\n%s\nFor a re-deploy with nothing reader-visible to say: "
                 "--skip-changes \"<reason>\" (logged)." % (
                     "the change lists are not written" if len(fails) > 1
                     else "a change list is not written", "\n".join("- " + m for _k, m in fails)))
    if fails:
        for _k, m in fails:
            print("skipped (--skip-changes): " + m.splitlines()[0])
        log_skip_changes(override_log or OVERRIDE_LOG, OUT, skip_changes, fails)
    elif skip_changes:
        print("--skip-changes: nothing to skip, both checks pass; not logged")
    failing, seconds = gate(OUT, dirs or TEST_DIRS, jobs)
    if failing and not skip_reason:
        sys.exit("refused: %d test file(s) failed: %s\nFix them, or let an urgent fix through with "
                 "--skip-tests \"<reason>\" (logged)." % (len(failing), ", ".join(failing)))
    if skip_reason:
        log_override(override_log or OVERRIDE_LOG, OUT, skip_reason, failing, seconds)
    # site decisions 156: the files Worker's folder, before the clone is touched
    files, fetches = named_files(out_reader(OUT))
    command = None
    if fetches:
        assets = assets_dir()
        t0 = time.time()
        got = fill_assets(OUT, assets)
        if got["problems"]:
            sys.exit("refused: the files Worker's folder cannot be deployed:\n%s"
                     % "\n".join("- " + p for p in got["problems"]))
        for rev, rels in sorted(got["lost"].items()):
            print("WARNING: snapshot %s names %d file(s) the assets folder no longer holds (a rollback "
                  "to it will be refused): %s" % (rev, len(rels), ", ".join(rels[:5])))
        command = files_command(assets)
        print("files Worker: %d files, %.1f MB in %s (%d copied, %d from snapshots before the move, "
              "%d removed) in %.0f s; the build names %d" % (
                  got["files"], got["bytes"] / 1e6, assets, got["copied"], got["from_snapshots"],
                  got["removed"], time.time() - t0, len(files)))
    else:
        print("files Worker: this build fetches nothing from it (its scripts are from before the move); "
              "published whole")
    init_clone()
    for name in os.listdir(CLONE):                     # the old snapshot's files, not .git
        if name == ".git":
            continue
        p = os.path.join(CLONE, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    t0 = time.time()
    for name in os.listdir(OUT):
        if name in EXCLUDE:
            continue
        src, dst = os.path.join(OUT, name), os.path.join(CLONE, name)
        if os.path.isdir(src):
            # site decisions 156: the files the files Worker serves stay out of the Pages snapshot
            shutil.copytree(src, dst, ignore=_moved_ignore(OUT) if fetches else None)
        else:
            shutil.copy2(src, dst)
    open(os.path.join(CLONE, ".nojekyll"), "w").close()
    with open(os.path.join(CLONE, "CNAME"), "w", newline="\n") as fh:
        fh.write(DOMAIN + "\n")
    with io.open(os.path.join(CLONE, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(readme)                               # the repository's front page
    size, files = tree_bytes(CLONE)
    print("copied %d files, %.1f MB, in %.0f s" % (files, size / 1e6, time.time() - t0))
    if size > LIMIT:
        sys.exit("refused: %d bytes is over GitHub Pages' limit (%d)" % (size, LIMIT))
    stamp = build_of(OUT)["built_at"] or "unknown"
    # one commit, no history: an orphan branch replaces the old one
    commit_snapshot("ordpar.no, built %s (%d files, %.0f MB)" % (stamp, files, size / 1e6))
    pend = {"kind": "snapshot", "commit": git_out("rev-parse", "HEAD"), "at": now_iso(),
            "library": fingerprint, "library_totals": totals}
    if skip_reason:
        pend["override"] = skip_reason
    if fails:
        pend["skip_changes"] = skip_changes
    if command:
        pend["files_command"] = command
    with io.open(pending_path(), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(pend, fh)
    if command:
        print("NEXT, before push: upload the files Worker's folder (Node first on PATH, a Cloudflare "
              "token; ordpar/files-worker/README.md § Deploying):\n    %s" % command)


# ----------------------------------------------------------------------------- the deploy log

def log_path():
    return os.path.join(CLONE, ".git", DEPLOY_LOG)


def read_log():
    out = []
    try:
        with io.open(log_path(), encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    out.append(json.loads(line))
    except OSError:
        pass
    return out


def append_log(entry):
    with io.open(log_path(), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def version_at(rev):
    """offline/version.json at `rev` in the clone (a dict), or None."""
    t = git_out("show", "%s:offline/version.json" % rev)
    try:
        return json.loads(t) if t else None
    except ValueError:
        return None


def live_commit():
    return git_out("rev-parse", "--verify", "-q", "refs/remotes/origin/%s" % BRANCH)


# ------------------------------------------------------------------------------- push and verify

def push(verify_after=True, site=None, wait=900, dirs=None, files_site=None):
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        sys.exit("no clone at %s: run prepare first" % CLONE)
    head = git_out("rev-parse", BRANCH)
    before = live_commit()
    pend = read_json(pending_path()) or {}
    if pend.get("commit") != head:
        pend = {"kind": "snapshot"}
    # site decisions 156: never a snapshot whose packs or names files the files Worker lacks
    check_files(rev_reader(head), "the snapshot %s" % head[:11], files_site, pend.get("files_command"))
    print("pushing %s to %s" % (git("log", "--oneline", "-1", BRANCH, capture=True).stdout.strip(),
                                git_out("remote", "get-url", "origin")))
    git("push", "--force", "origin", BRANCH)
    entry = {"at": now_iso(), "pushed": head, "kind": pend.get("kind", "snapshot"),
             "build": (version_at(head) or {}).get("build"), "replaced": before}
    for k in ("restored", "left", "override", "skip_changes", "library", "library_totals"):
        if k in pend:
            entry[k] = pend[k]
    append_log(entry)
    try:
        os.remove(pending_path())
    except OSError:
        pass
    keep_refs(head)
    print("pushed %s (build %s)" % (head[:11], entry["build"]))
    if verify_after:
        return verify(site, wait, dirs)
    print("not checked (--no-verify); later: python ordpar/deploy.py verify")
    return 0


def keep_refs(head):
    """A ref to each of the last KEEP published snapshots, so their objects outlive the reflog."""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    git("update-ref", "refs/ordpar/pushed/%s-%s" % (stamp, head[:11]), head)
    refs = (git_out("for-each-ref", "--format=%(refname)", "refs/ordpar/pushed/") or "").split()
    for r in sorted(refs)[:-KEEP]:
        git("update-ref", "-d", r)


def fetch_build(site):
    url = "%s/offline/version.json?t=%d" % (site.rstrip("/"), int(time.time() * 1000))
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "ordpar-deploy"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8")).get("build")


def wait_for_build(site, want, wait, every=None):
    """Poll `<site>/offline/version.json` until it names `want`; True when it does in `wait` s."""
    every = every or POLL
    t0 = time.time()
    seen, last_print = None, -60
    while True:
        try:
            seen = fetch_build(site)
        except Exception as e:                         # not up yet, a network blip: keep polling
            seen = "unreachable (%s)" % e
        if seen == want:
            print("%s serves build %s (after %.0f s)" % (site, want, time.time() - t0))
            return True
        if time.time() - t0 >= wait:
            print("%s still serves %s after %.0f s, not %s" % (site, seen, time.time() - t0, want))
            return False
        if time.time() - t0 - last_print >= 60:
            print("waiting for %s to serve build %s (it serves %s) ..." % (site, want, seen))
            last_print = time.time() - t0
        time.sleep(every)


def verify(site=None, wait=900, dirs=None):
    site = (site or SITE).rstrip("/")
    live = live_commit()
    if not live:
        sys.exit("nothing pushed from %s yet" % CLONE)
    want = (version_at(live) or {}).get("build")
    if not want:
        sys.exit("the pushed snapshot %s has no offline/version.json" % live[:11])
    entry = {"at": now_iso(), "verified": live, "build": want, "site": site}
    if not wait_for_build(site, want, wait):
        entry.update(verify="not served")
        append_log(entry)
        print("NOT CHECKED: GitHub has not served the build yet; run `python ordpar/deploy.py verify` later.")
        return 1
    files = [f for f in test_files(dirs or [TEST_DIRS[1]]) if "browser" in os.path.basename(f)]
    print("verify: running %d browser test files against %s ..." % (len(files), site))
    results, seconds = run_tests(files, {"ORDPAR_TEST_BASE": site}, jobs=BROWSER_JOBS)
    failing = report_tests(results, seconds, "verify")
    entry.update(verify="failed" if failing else "passed", failing=failing, seconds=seconds)
    append_log(entry)
    if failing:
        print("THE LIVE SITE FAILS %d browser test file(s): %s\nNothing has been undone. To put the "
              "previous good snapshot back:\n    python ordpar/deploy.py rollback\n"
              "    python ordpar/deploy.py push" % (len(failing), ", ".join(failing)))
        return 1
    print("verify: the live site passes every browser test (build %s)" % want)
    return 0


# ------------------------------------------------------------------------------------- rollback

def pushed_history():
    """The published snapshots, newest first: [(commit, log entry or {})]. The deploy log first;
    the remote-tracking branch's reflog for what was pushed before the log existed."""
    seen, out = set(), []
    for e in reversed(read_log()):
        c = e.get("pushed")
        if c and c not in seen:
            seen.add(c)
            out.append((c, e))
    refl = git_out("reflog", "show", "--format=%H", "refs/remotes/origin/%s" % BRANCH) or ""
    for c in refl.split():
        if c not in seen:
            seen.add(c)
            out.append((c, {}))
    return out


def rollback_target(to=None):
    """(commit, why) — the snapshot a rollback restores. Skips the live one, any that a rollback
    left, any whose latest check failed (a check run again that passed makes it good again), and
    any whose objects are gone."""
    live = live_commit()
    if not live:
        sys.exit("nothing pushed from %s yet: nothing to roll back" % CLONE)
    if to:
        c = git_out("rev-parse", "--verify", "-q", to + "^{commit}")
        if not c:
            sys.exit("no commit %s in %s" % (to, CLONE))
        return c, "named by --to"
    log = read_log()
    left = {e.get("left") for e in log if e.get("kind") == "rollback"}
    latest = {}
    for e in log:                           # the log is in time order: the last check of each wins
        if e.get("verify") in ("failed", "passed"):
            latest[e.get("verified")] = e["verify"]
    failed = {c for c, v in latest.items() if v == "failed"}
    live_tree = git_out("rev-parse", live + "^{tree}")
    for c, e in pushed_history():
        if c == live or c in left or c in failed:
            continue
        if git("cat-file", "-e", c + "^{commit}", check=False, capture=True).returncode != 0:
            continue
        if git_out("rev-parse", c + "^{tree}") == live_tree:
            continue
        return c, "the newest published snapshot before the live one" + (
            "" if e else " (from the reflog of origin/%s)" % BRANCH)
    sys.exit("no earlier published snapshot to roll back to (the deploy log and the reflog of "
             "origin/%s hold none); name one with --to" % BRANCH)


def worker_used():
    """True once any published snapshot (`pushed_history`) fetched from the files Worker (site
    decisions 156): from then on a reader's copy may run an `offline.js` that fetches the packs of
    whatever is published from the Worker, so a snapshot from before the move can be restored only
    while the Worker serves its packs too. Before that, no copy fetches anything from it."""
    for c, _e in pushed_history():
        if named_files(rev_reader(c))[1]:
            return True
    return False


def rollback(to=None, files_site=None):
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        sys.exit("no clone at %s" % CLONE)
    live = live_commit()
    target, why = rollback_target(to)
    old = (version_at(target) or {}).get("build")
    live_build = (version_at(live) or {}).get("build")
    if not old:
        sys.exit("refused: %s has no offline/version.json" % target[:11])
    # site decisions 156: the restored snapshot's packs and names files must still be served
    check_files(rev_reader(target), "the snapshot %s" % target[:11], files_site,
                files_command(assets_dir()), restore=worker_used())
    print("rolling back: live %s (build %s)\n         to: %s (build %s), %s" % (
        git("log", "--format=%h %s", "-1", live, capture=True).stdout.strip(), live_build,
        git("log", "--format=%h %s", "-1", target, capture=True).stdout.strip(), old, why))
    t0 = time.time()
    git("checkout", "-q", "-f", target + "^0")         # the old snapshot's files, detached
    git("clean", "-q", "-f", "-d", "-x")
    subject = git_out("log", "--format=%s", "-1", target)
    commit_snapshot("ordpar.no, rollback to %s [%s], build %s (live was %s)"
                    % (subject.replace("ordpar.no, ", ""), target[:11], old, live_build))
    pend = {"kind": "rollback", "commit": git_out("rev-parse", "HEAD"), "at": now_iso(),
            "restored": target, "left": live, "build": old}
    for e in reversed(read_log()):                     # the restored snapshot's library fingerprint
        if e.get("pushed") == target:
            pend.update({k: e[k] for k in ("library", "library_totals") if k in e})
            break
    with io.open(pending_path(), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(pend, fh)
    print("rollback snapshot ready in %.0f s: the files of %s, build id %s (unchanged). Nothing is published "
          "until: python ordpar/deploy.py push" % (time.time() - t0, target[:11], old))


def status():
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        print("no clone at", CLONE)
        return
    print("clone: ", git("log", "--oneline", "-1", capture=True).stdout.strip(),
          "(build %s)" % (version_at("HEAD") or {}).get("build"))
    live = live_commit()
    if live:
        print("pushed:", git("log", "--format=%h %s", "-1", live, capture=True).stdout.strip(),
              "(build %s)" % (version_at(live) or {}).get("build"))
    pend = read_json(pending_path())
    if pend and pend.get("commit") == git_out("rev-parse", "HEAD"):
        print("unpushed:", pend.get("kind"))
    for e in read_log()[-5:]:
        print("log:", json.dumps(e))
    size, files = tree_bytes(CLONE)
    print("%d files, %.1f MB in the working tree" % (files, size / 1e6))
    assets = assets_dir()
    if os.path.isdir(assets):
        size, files = tree_bytes(assets)
        print("files Worker's folder %s: %d files, %.1f MB" % (assets, files, size / 1e6))


def main(argv=None):
    global CLONE, OUT, BUILD_JSON, REPO, ASSETS
    # a test's tail may hold any character; under Windows' cp1252 a pipe or file refused one (2026-10-27)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("prepare", "push", "verify", "rollback", "status", "readme", "test",
                                     "files"))
    ap.add_argument("--skip-tests", metavar="REASON",
                    help="prepare: publish even if tests fail; the reason is required and logged")
    ap.add_argument("--skip-changes", metavar="REASON",
                    help="prepare: publish without this deploy's change-list entries (a re-deploy with "
                    "nothing reader-visible to say); the reason is required and logged. rollback never "
                    "needs it")
    ap.add_argument("--jobs", type=int, default=JOBS, help="prepare, test: test files run at once (default %d)" % JOBS)
    ap.add_argument("--no-verify", action="store_true", help="push: skip the check after the push")
    ap.add_argument("--wait", type=int, default=900, metavar="S",
                    help="push, verify: how long to wait for the site to serve the build (default 900)")
    ap.add_argument("--site", metavar="URL", help="push, verify: the site checked (default %s)" % SITE)
    ap.add_argument("--to", metavar="REV", help="rollback: the snapshot to restore (default: the "
                    "previous good one)")
    ap.add_argument("--out", metavar="FILE", help="readme: where to write it (required); with any other "
                    "step, the built folder (default ordpar/out)")
    ap.add_argument("--build-json", default=None, metavar="FILE",
                    help="readme: the build report to read the numbers from (default out/build.json)")
    ap.add_argument("--clone", metavar="DIR", help="for tests: an existing scratch clone instead of the real one")
    ap.add_argument("--log", metavar="FILE", help="for tests: the override log (default %s)"
                    % os.path.relpath(OVERRIDE_LOG, ROOT))
    ap.add_argument("--repo", metavar="DIR", help="for tests: the repository whose %s and %s are "
                    "checked (default this one)" % (CHANGES, LIBRARY_CHANGES))
    ap.add_argument("--test-dir", action="append", metavar="DIR",
                    help="for tests: the test folder(s) instead of tests/ and ordpar/tests/")
    ap.add_argument("--assets", metavar="DIR", help="prepare, rollback, status: the files Worker's assets "
                    "folder (default: files_assets in ordpar/local-paths.json, else ordpar-files beside the clone)")
    ap.add_argument("--files-site", metavar="URL", help="push, rollback, files: the files Worker checked "
                    "(default %s)" % FILES_SITE)
    args = ap.parse_args(argv)
    if args.clone:
        CLONE = args.clone.replace("\\", "/")
    if CLONE is None and args.step != "readme":
        local_paths.require("deploy_clone", "--clone DIR")
    if args.step == "readme":
        if not args.out:
            ap.error("readme needs --out FILE")
        write_readme(args.out, args.build_json)
        print("wrote", args.out)
        return 0
    if args.out:
        OUT = os.path.abspath(args.out)
        BUILD_JSON = os.path.join(OUT, "build.json")
    if args.skip_tests is not None and not args.skip_tests.strip():
        ap.error("--skip-tests needs a reason")
    if args.skip_tests and args.step != "prepare":
        ap.error("--skip-tests is for prepare")
    if args.skip_changes is not None and not args.skip_changes.strip():
        ap.error("--skip-changes needs a reason")
    if args.skip_changes and args.step != "prepare":
        ap.error("--skip-changes is for prepare (rollback never needs it)")
    if args.repo:
        REPO = os.path.abspath(args.repo)
    if args.assets:
        ASSETS = os.path.abspath(args.assets)
    dirs = [os.path.abspath(d) for d in args.test_dir] if args.test_dir else None
    if args.step == "test":
        failing, _seconds = gate(OUT, dirs or TEST_DIRS, args.jobs)
        return 1 if failing else 0
    if args.step == "prepare":
        prepare(args.skip_tests and args.skip_tests.strip(), dirs, args.jobs, args.log,
                args.skip_changes and args.skip_changes.strip())
    elif args.step == "push":
        return push(not args.no_verify, args.site, args.wait, dirs, args.files_site)
    elif args.step == "verify":
        return verify(args.site, args.wait, dirs)
    elif args.step == "rollback":
        rollback(args.to, args.files_site)
    elif args.step == "files":
        if not os.path.isdir(os.path.join(CLONE, ".git")):
            sys.exit("no clone at %s" % CLONE)
        pend = read_json(pending_path()) or {}
        check_files(rev_reader("HEAD"), "the snapshot %s" % (git_out("rev-parse", "HEAD") or "")[:11],
                    args.files_site, pend.get("files_command"))
    else:
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
