#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared, crash-safe storage primitives for every writer in the pipeline.

Two file shapes live here so no tool hand-rolls a write:

1. **Canonical JSON** (``sources/articles/{id}.json``, ``sources/concepts.json``): a
   deterministic ``sort_keys``/``indent=1`` serialization, so a re-fetch is byte-identical
   whenever the upstream content is unchanged and a diff is always meaningful
   (``docs/schemas.md`` § sources).
2. **JSONL** (``articles.jsonl``, ``cards.jsonl``, ``review/pos-variants.jsonl``): one
   object per line, ``ensure_ascii=False``, LF, sorted by the file's key.

Every write is atomic (temp file in the destination dir + ``os.replace``), cleaned up on
exception, so a crash mid-write can never leave a half-written file. Upsert is **insert-
only by default**: an existing row is kept untouched, never regenerated — the merge, never
overwrite rule of ``docs/library.md``.

A third piece serves the stint's per-row merge (``author_kit.author``, 2026-11-28): a JSONL
file sorted by ``id`` read as bytes, one row's line found by binary search
(``line_rewrite_span``), the other rows looked up lazily (``SortedLines``), and the file
rewritten with only that line replaced (``replace_line``). ``jsonl_form_problems`` is the
whole-file check of the form it relies on, run outside any lock.
"""
import io
import os
import re
import sys
import json
import time
import threading
import tempfile
import contextlib

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


LOCK_TIMEOUT = 120.0   # seconds to wait for a held lock before giving up
LOCK_POLL = 0.05
REPLACE_TIMEOUT = 20.0  # seconds to keep retrying os.replace against a concurrent READER
REPLACE_POLL = 0.05
READ_TIMEOUT = 20.0     # seconds to keep retrying an open() against a concurrent WRITER
READ_POLL = 0.05


class LibraryUnreadable(OSError):
    """A read of a library file lost its race with a concurrent writer for the whole retry
    window. Its own class so a caller can say *"could not read the library"* rather than
    reporting the failure of whatever check it was in the middle of (Robin, 2026-08-09 — the
    per-card gates that printed ``GUARDRAILS FAILED`` on a ``PermissionError``)."""


def _retry_open(path, mode="r", **kw):
    """``open`` with the same bounded retry ``_atomic_write_chunks`` gives the writer.

    The two sides of this race were asymmetric until now. A writer whose ``os.replace`` hits a
    reader retries for ``REPLACE_TIMEOUT``; a reader whose ``open`` hits a writer mid-replace
    got the ``PermissionError`` straight out. That is the same window seen from the other end,
    and at 25 parallel slots it fired twice in one wave (cards 1575 and 1677, 2026-08-09) —
    both times inside ``check_library``, which then printed the words ``GUARDRAILS FAILED``
    for a card whose guardrails it had never managed to run.

    Past the window the error is real and is raised as ``LibraryUnreadable``, which callers
    catch to report the read failure honestly instead of attributing it to their own check."""
    deadline = time.time() + READ_TIMEOUT
    while True:
        try:
            return open(path, mode, **kw)
        except PermissionError as exc:
            if time.time() >= deadline:
                raise LibraryUnreadable(
                    "could not read %s — a concurrent writer held it for the whole %.0fs "
                    "retry window (this is a LOCK failure, not a content failure)"
                    % (path, READ_TIMEOUT)) from exc
            time.sleep(READ_POLL)

# Byte 0 of the lockfile IS the lock; everything from byte 1 is a human-readable "pid time"
# note for the timeout message. Split that way on purpose: on Windows `msvcrt.locking` is
# MANDATORY, so a waiter reading byte 0 would itself fail — reading from byte 1 never touches
# the locked region on either platform.
_LOCK_BYTE = 1
_NOTE_AT = 1

if os.name == "nt":
    import msvcrt

    def _try_acquire(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, _LOCK_BYTE)
            return True
        except OSError:
            return False        # held by someone else — LK_NBLCK never blocks

    def _unlock(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, _LOCK_BYTE)
else:
    import fcntl

    def _try_acquire(fd):
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _unlock(fd):
        fcntl.flock(fd, fcntl.LOCK_UN)


@contextlib.contextmanager
def lock(path, timeout=LOCK_TIMEOUT):
    """Hold an exclusive lock on ``path`` for the duration of the block.

    Atomic writes make a *single* write crash-safe; they do nothing for a **read-modify-
    write**, which is what every merge in this pipeline is (`author_kit.author` reads all
    10,000 rows, mutates one, writes them all back). Two of those interleaving is a lost
    update: the second writer's snapshot predates the first writer's merge, so `os.replace`
    silently discards it. That is invisible — the file stays well-formed, one card's English
    simply is not there — which is exactly the failure class the guardrails cannot see.
    Serial stints never raced; parallel stints (2026-07-26) do.

    **The lock is the kernel's, not ours** (Robin, 2026-08-09). The first version was a
    lockfile created with ``O_CREAT|O_EXCL`` and *deleted* on release, with the holder's pid
    and birth time inside so an abandoned one could be broken by hand. Every hard part of that
    design came from the delete: a killed holder left the file behind, so `_stale`/`_pid_alive`
    had to guess whether a pid was alive (and lost to pid reuse); a failed remove leaked the
    lock outright; and on Windows the remove itself raced a waiter that had the file open to
    read that pid. The first 25-wide wave lost two merges anyway (2026-08-09), which is where
    guessing gets you.

    So: acquire ``msvcrt.locking`` / ``fcntl.flock`` on byte 0 of the lockfile, and **never
    delete the file**. The kernel drops the lock when the holder exits or crashes — including
    a `kill -9`, which no user-space scheme can survive — so there is no staleness to judge,
    nothing to break by hand, and no release that can fail. A leftover ``.lock`` file on disk
    now means nothing at all; it is an empty handle, not a claim.

    The cost is a per-platform branch, which the old docstring named as the reason not to do
    this. Two four-line functions, both stdlib, is the whole of it.

    Re-entrant per THREAD, so a locked helper may call another; a second thread genuinely
    contends, because both platforms' locks conflict across handles within one process too."""
    lockfile = path + ".lock"
    state = getattr(_held, "state", None)
    if state is None:
        state = _held.state = {}
    entry = state.get(lockfile)
    if entry:
        entry[0] += 1                                   # already ours — nest, don't deadlock
        try:
            yield
        finally:
            entry[0] -= 1
        return
    os.makedirs(os.path.dirname(os.path.abspath(lockfile)) or ".", exist_ok=True)
    fd = os.open(lockfile, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        deadline = time.time() + timeout
        while not _try_acquire(fd):
            if time.time() >= deadline:
                raise RuntimeError(
                    "timed out after %.0fs waiting for %s — %s is holding it. The lock is "
                    "the kernel's: it is released the moment that process exits, so there is "
                    "nothing to delete and nothing to clean up."
                    % (timeout, lockfile, _holder(lockfile)))
            time.sleep(LOCK_POLL)
        try:
            os.lseek(fd, _NOTE_AT, os.SEEK_SET)
            os.write(fd, ("pid %d since %f\n" % (os.getpid(), time.time())).encode("ascii"))
            os.ftruncate(fd, _NOTE_AT + 64)
        except OSError:
            pass                                        # diagnostics only; never fail on them
        state[lockfile] = [1, fd]
        try:
            yield
        finally:
            del state[lockfile]
            _unlock(fd)
    finally:
        os.close(fd)


def _holder(lockfile):
    """Who holds this lock, for the timeout message only. Read from byte 1 — see ``_LOCK_BYTE``."""
    try:
        with open(lockfile, "rb") as f:
            f.seek(_NOTE_AT)
            note = f.read(64).split(b"\n")[0].decode("ascii", "replace").strip("\0 ")
        return note or "another process"
    except Exception:
        return "another process"


# Thread-local, not process-global: the re-entrancy shortcut must only fire for the thread
# that actually holds the lock. Process-global, a second thread sees the first thread's entry,
# takes the nested path and skips locking entirely — which is worse than no lock at all,
# because it looks locked.
_held = threading.local()


def _atomic_write_chunks(path, chunks):
    """Write an ITERABLE of text chunks to ``path`` via a temp file + ``os.replace``.

    Streaming, so the whole file never exists as one string in memory. ``write_jsonl`` used to
    ``"".join`` every serialized row before writing — at 6,703 rows that is a ~5.6 MB string
    built on *every* merge, and with four parallel stint agents merging at once one of them
    died with ``MemoryError`` inside the join (2026-07-31). Nothing was corrupted, because the
    join happens before the temp file is opened, but the peak is pure waste and grows with the
    deck. Chunks are written one at a time instead.

    The replace is **retried** on ``PermissionError`` (Robin's parallel stints, 2026-07-26).
    On Windows a rename onto a destination another process merely has *open* fails, and the
    readers here never take the write lock — every slot's packet generation reads
    ``articles.jsonl`` freely, which is exactly what makes concurrent authoring cheap. So the
    lock serialises writers correctly and the write still lost a race with a reader: a
    grouped packet merges row by row, and slot 4's packet 18 died after two of its eight rows
    had landed, leaving the agent to hand-drop the merged rows and resubmit the rest. A short
    bounded retry covers the window a reader holds the file; past it the error is real and is
    raised as before."""
    d = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            for chunk in chunks:
                f.write(chunk)
        _replace_retrying(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _replace_retrying(tmp, path):
    """``os.replace(tmp, path)``, retried on ``PermissionError`` for ``REPLACE_TIMEOUT`` — the
    bounded retry against a concurrent reader that ``_atomic_write_chunks`` documents, shared
    with ``replace_line``."""
    deadline = time.time() + REPLACE_TIMEOUT
    while True:
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if time.time() >= deadline:
                raise
            time.sleep(REPLACE_POLL)


def _atomic_write(path, text):
    """Atomic write of one whole string — ``_atomic_write_chunks`` with a single chunk."""
    _atomic_write_chunks(path, (text,))


def write_json(path, obj):
    """Canonical atomic JSON write: ``sort_keys``, ``indent=1``, ``ensure_ascii=False``,
    LF, trailing newline. A re-write with the same content produces identical bytes."""
    text = json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n"
    _atomic_write(path, text)


def read_json(path, missing_ok=False):
    """Read a JSON file, or ``None`` when missing and ``missing_ok``."""
    if not os.path.exists(path):
        if missing_ok:
            return None
        raise FileNotFoundError(path)
    with _retry_open(path, encoding="utf-8") as f:
        return json.load(f)


def read_jsonl(path, missing_ok=True):
    """Read a JSONL file into a list of dicts (blank lines skipped).

    The open is retried against a concurrent writer (``_retry_open``) — readers deliberately
    take no lock, so this is the only thing standing between a parallel wave and a spurious
    failure in whatever the caller was doing.

    **Read, close, then parse** (2026-11-28, tool-efficiency decisions 18). The file is read
    whole as bytes and closed before a line is parsed. Parsing the 26.6 MB library takes about
    a second, and on Windows a writer's ``os.replace`` cannot land while any reader still has
    the file open — so with the parse inside the open, every lockless reader in a wave (each
    slot's ``next``, the card gates) held the library writer in its replace retry, 0.3–0.5 s of
    every stint row's lock hold (``docs/sessions/2026-11-21-tool-efficiency/evidence/reports/
    stint-lock-timing-2026-11-28.md``). Now a reader holds the file for the read alone, ~20 ms.
    The cost is the raw bytes held while parsing: the file's size in memory on top of the rows
    (+25 MB on the library, +56 MB on the A8 assessment log); iterating ``io.BytesIO`` over
    them keeps it to that, with no decoded copy of the whole text and no list of its lines.

    The rows are exactly what the text-mode read gave: each line is decoded as UTF-8 and
    stripped as a ``str``, blank lines are skipped, and a line holding a ``\\r`` is split the
    way universal newlines split it (``\\r\\n`` and a lone ``\\r`` both end a line)."""
    if not os.path.exists(path):
        if missing_ok:
            return []
        raise FileNotFoundError(path)
    with _retry_open(path, "rb") as f:
        data = f.read()                       # the file is closed before any parsing
    out = []
    for raw in io.BytesIO(data):              # splits on b"\n" only; a UTF-8 tail never holds one
        line = raw.decode("utf-8")
        if "\r" in line:
            parts = line.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        else:
            parts = (line,)
        for part in parts:
            part = part.strip()
            if part:
                out.append(json.loads(part))
    return out


def write_jsonl(path, rows, key):
    """Atomically write ``rows`` as JSONL, sorted by ``key`` (a row -> sort-value fn).

    ``key=None`` preserves the given order — the append-ordered registries
    (`review/ex-terminal.jsonl`) rewrite minus a row without imposing a sort.
    Before 2026-08-17 ``key=None`` was passed straight to ``sorted``, which
    compares the dicts themselves and raises TypeError on any list of two or
    more — the triage Restore of a drop-terminal crashed mid-flight on exactly
    that, after its library write and before its log write."""
    rows = sorted(rows, key=key) if key is not None else list(rows)
    _atomic_write_chunks(path, (json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def upsert_jsonl(path, new_rows, key, replace=False):
    """Merge ``new_rows`` into the JSONL at ``path`` keyed by ``key(row)``.

    Insert-only by default: a row whose key already exists is left as it was on disk and
    the incoming one is dropped (manual compositions survive re-seeds). With
    ``replace=True`` an existing row is overwritten — the single-card repair path.

    Returns ``(added, replaced, skipped)``.
    """
    existing = {key(r): r for r in read_jsonl(path, missing_ok=True)}
    added = replaced = skipped = 0
    for r in new_rows:
        k = key(r)
        if k in existing:
            if replace:
                existing[k] = r
                replaced += 1
            else:
                skipped += 1
        else:
            existing[k] = r
            added += 1
    write_jsonl(path, list(existing.values()), key)
    return added, replaced, skipped


# ── The line rewrite (2026-11-28, tool-efficiency decisions 18) ─────────────────────────────
# A stint row's merge (`author_kit.author`) changes one row of the 26.6 MB library. Parsing and
# re-serialising every row to do it was ~2 s of every lock hold, and the lock was 94–97 % busy
# at 15 slots (`docs/sessions/2026-11-21-tool-efficiency/evidence/reports/
# stint-lock-timing-2026-11-28.md`). These helpers let it work on the file's bytes instead:
# find the row's line by binary search, look other rows up lazily, write the bytes before the
# line, the new line and the bytes after. The result is byte-identical to `write_jsonl` only
# while the file is in the form `write_jsonl(key=id)` gives it — LF, no blank line, one
# `json.dumps(row, ensure_ascii=False)` per line with `"id"` first, sorted by id — so the
# writer checks the cheap part of that on every rewrite (`line_rewrite_span`) and falls back
# to the whole-file write otherwise; the whole-file check is `jsonl_form_problems`, run by the
# full gate outside any lock.

_ID_LINE = re.compile(rb'\{"id": (-?(?:0|[1-9][0-9]*))[,}]')


class NotCanonical(Exception):
    """The bytes of a JSONL file sorted by id are not in the form the line rewrite relies on.
    The caller falls back to the whole-file read and write, which normalise the file."""


def _line_id(b, s):
    """``(id, end)`` of the line that starts at byte ``s`` (``end`` just past its newline)."""
    m = _ID_LINE.match(b, s)
    if m is None:
        raise NotCanonical('the line at byte %d does not open with {"id": N' % s)
    e = b.find(b"\n", m.end())
    if e < 0:
        raise NotCanonical("the line at byte %d has no newline" % s)
    return int(m.group(1)), e + 1


def find_line(b, key, probes=None):
    """``(start, end)`` of the line whose id is ``key`` in ``b``, the bytes of a JSONL file
    sorted by id, by binary search over the bytes — or ``None`` if no line has that id.
    Every line the search lands on must open with ``{"id": N`` (else ``NotCanonical``); the
    search trusts the file to be sorted, which ``jsonl_form_problems`` checks in full.
    ``probes``, a dict kept across searches of the same bytes, remembers the line found at
    each midpoint: every search starts down the same few levels, so the live-members check's
    ~10,700 lookups find many of their probes there (``SortedLines`` keeps one)."""
    lo, hi = 0, len(b)                        # both always at a line start
    while lo < hi:
        mid = (lo + hi) // 2
        hit = probes.get(mid) if probes is not None else None
        if hit is None:
            s = b.rfind(b"\n", 0, mid) + 1    # the start of the line holding byte mid - 1
            i, e = _line_id(b, s)
            if probes is not None:
                probes[mid] = (s, i, e)
        else:
            s, i, e = hit
        if i == key:
            return s, e
        if i < key:
            lo = e
        else:
            hi = s
    return None


def _canonical_row(b, s, e, key):
    """The row on the line ``b[s:e]`` if it is exactly ``json.dumps(row, ensure_ascii=False)``
    of a dict whose first key is ``"id"`` = ``key``; ``NotCanonical`` otherwise."""
    line = b[s:e - 1]
    try:
        row = json.loads(line.decode("utf-8"))
    except ValueError as exc:                 # JSONDecodeError and UnicodeDecodeError alike
        raise NotCanonical("the line of id %s does not parse (%s)" % (key, exc)) from None
    if not isinstance(row, dict) or next(iter(row), None) != "id" or row["id"] != key:
        raise NotCanonical('the line of id %s is not a row with "id" first' % key)
    if json.dumps(row, ensure_ascii=False).encode("utf-8") != line:
        raise NotCanonical("the line of id %s is not serialised as write_jsonl writes it" % key)
    return row


def line_rewrite_span(b, key):
    """Where ``key``'s line sits in ``b`` — ``(start, end, row)``, the row parsed — if the
    cheap canonical-form checks pass; ``None`` when no line has that id (an empty file
    included); ``NotCanonical`` with the reason when a check fails.

    The checks: no ``\\r`` anywhere, a trailing newline, no blank line, every line the binary
    search lands on opening with ``{"id": N``, and the found line and both its neighbours
    serialised as ``write_jsonl`` writes them, their ids strictly in order. A file that is
    unsorted far from the row, or holds a non-canonical line elsewhere, passes them; the full
    gate's ``jsonl_form_problems`` is the check for that."""
    if not b:
        return None
    if b"\r" in b:
        raise NotCanonical("it holds a carriage return (CRLF line ends?)")
    if not b.endswith(b"\n"):
        raise NotCanonical("it does not end with a newline")
    if b.startswith(b"\n") or b"\n\n" in b:
        raise NotCanonical("it holds a blank line")
    span = find_line(b, key)
    if span is None:
        return None
    s, e = span
    row = _canonical_row(b, s, e, key)
    if s > 0:
        ps = b.rfind(b"\n", 0, s - 1) + 1
        pid, _pe = _line_id(b, ps)
        if not pid < key:
            raise NotCanonical("id %s follows id %s" % (key, pid))
        _canonical_row(b, ps, s, pid)
    if e < len(b):
        nid, ne = _line_id(b, e)
        if not nid > key:
            raise NotCanonical("id %s follows id %s" % (nid, key))
        _canonical_row(b, e, ne, nid)
    return s, e, row


def _int_key(k):
    """``k`` as the int a dict keyed by int ids would match it to, or ``None``."""
    if isinstance(k, int):
        return int(k)
    if isinstance(k, float) and k.is_integer():
        return int(k)
    return None


_ABSENT = object()


class SortedLines:
    """A lazy ``{id: row}`` over the bytes of a JSONL file sorted by id — what
    ``author_kit.merge_row``'s checks are handed instead of a fully parsed library.

    Membership is answered by binary search (``find_line``) without parsing; a row is parsed
    only when ``get`` or ``[]`` asks for it, and kept. A row set with ``[]=`` (the merge puts
    its merged copy in the row's place, and a refusal puts the old row back) shadows the
    bytes; ``rows`` seeds rows already parsed. Iteration walks every line in file order, as a
    dict built from the file would, then any key set that has no line; nothing on the merge
    path iterates today. A line the search cannot read raises ``NotCanonical``, and the caller
    falls back to the whole-file path."""

    def __init__(self, b, rows=None):
        self.b = b
        self._pos = {}                        # key -> (start, end), or None: no such line
        self._probes = {}                     # find_line's midpoint memory over these bytes
        self._rows = dict(rows or {})

    def _locate(self, k):
        if k in self._pos:
            return self._pos[k]
        ik = _int_key(k)
        span = find_line(self.b, ik, self._probes) if ik is not None else None
        self._pos[k] = span
        return span

    def __contains__(self, k):
        return k in self._rows or self._locate(k) is not None

    def get(self, k, default=None):
        if k in self._rows:
            return self._rows[k]
        span = self._locate(k)
        if span is None:
            return default
        s, e = span
        try:
            row = json.loads(self.b[s:e].decode("utf-8"))
        except ValueError as exc:
            raise NotCanonical("the line of id %s does not parse (%s)" % (k, exc)) from None
        self._rows[k] = row
        return row

    def __getitem__(self, k):
        row = self.get(k, _ABSENT)
        if row is _ABSENT:
            raise KeyError(k)
        return row

    def __setitem__(self, k, v):
        self._rows[k] = v

    def _file_ids(self):
        s, n = 0, len(self.b)
        while s < n:
            i, s = _line_id(self.b, s)
            yield i

    def __iter__(self):
        seen = set()
        for i in self._file_ids():
            seen.add(i)
            yield i
        for k in list(self._rows):
            if k not in seen:
                yield k

    def __len__(self):
        return sum(1 for _ in self)

    def keys(self):
        return list(self)

    def values(self):
        return [self[k] for k in self]

    def items(self):
        return [(k, self[k]) for k in self]


def replace_line(path, b, start, end, line):
    """Write ``b[:start] + line + b[end:]`` to ``path`` atomically: a temp file in the same
    folder, then ``os.replace`` with ``_atomic_write_chunks``'s bounded retry. ``b`` is the
    file's bytes as read under the caller's lock and ``line`` the new line's text with its
    newline. The whole file is still rewritten — as bytes, nothing parsed or re-serialised —
    and a reader sees the old file or the new one, never a mix."""
    data = line.encode("utf-8")
    d = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            view = memoryview(b)
            f.write(view[:start])
            f.write(data)
            f.write(view[end:])
        _replace_retrying(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def jsonl_form_problems(path, limit=3):
    """Every way the JSONL at ``path`` departs from the form ``write_jsonl(key=id)`` gives it,
    one string per kind with a count and the first ``limit`` places; ``[]`` when it is in that
    form (or missing, or empty). The whole-file half of the line rewrite's guard
    (``line_rewrite_span`` checks the cheap half, inside the lock): carriage returns, a missing
    trailing newline, blank lines, a line that does not open with ``{"id": N``, ids not
    strictly increasing (unsorted, or a duplicate), a line that does not parse, and a line that
    is not ``json.dumps(row, ensure_ascii=False)`` of its own row. Read-then-close, like
    ``read_jsonl``; it parses and re-serialises every line, ~2 s on the library."""
    if not os.path.exists(path):
        return []
    with _retry_open(path, "rb") as f:
        b = f.read()
    if not b:
        return []
    found = {}

    def note(kind, where):
        found.setdefault(kind, []).append(where)

    lines = b.split(b"\n")
    if lines[-1] == b"":
        lines.pop()                           # the empty tail after the last newline
    else:
        note("missing trailing newline", "end of file")
    prev = None
    for n, line in enumerate(lines, 1):
        if line.endswith(b"\r"):
            note("CRLF line end", "line %d" % n)
            line = line[:-1]
        if b"\r" in line:
            note("carriage return inside a line", "line %d" % n)
        if not line.strip():
            note("blank line", "line %d" % n)
            continue
        m = _ID_LINE.match(line)
        if m is None:
            note('line not opening with {"id": N', "line %d" % n)
        else:
            i = int(m.group(1))
            if prev is not None and i <= prev:
                note("id not above the line before it (unsorted or a duplicate)",
                     "line %d: id %d after %d" % (n, i, prev))
            prev = i
        try:
            row = json.loads(line.decode("utf-8"))
        except ValueError:
            note("line that does not parse", "line %d" % n)
            continue
        if json.dumps(row, ensure_ascii=False).encode("utf-8") != line:
            note("line not serialised as write_jsonl writes it", "line %d" % n)
    return ["%d %s (%s%s)" % (len(w), kind, ", ".join(w[:limit]), ", …" if len(w) > limit else "")
            for kind, w in found.items()]
