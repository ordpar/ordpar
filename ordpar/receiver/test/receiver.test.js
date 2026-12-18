// The receiver's own tests, under bun with no network (site decisions 26, 104): run by
// ordpar/tests/test_ordpar_receiver104.py, or here with `bun test`. D1 is stood in for by
// bun:sqlite running the migration and the same SQL strings; KV by a Map that keeps expirations.
import { describe, expect, test, beforeEach, setSystemTime } from 'bun:test';
import { Database } from 'bun:sqlite';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import * as R from '../src/rules.js';
import { isCrawler, isDataCentre, LISTS } from '../src/bots.js';
import { dailyCode, importKey, newSecret } from '../src/code.js';
import { keyFor, rotate, expiry, forget, PREFIX } from '../src/secret.js';
import { handle, daily } from '../src/worker.js';

// The tests run the receiver at fixed dates around 2026-10-23, and the KV stand-in refuses an expiration
// under 60 s from Date.now(), as KV does; so the clock is fixed there too, or every test that writes a
// secret fails once the real date passes those days (it did on 2026-10-24).
setSystemTime(new Date('2026-10-23T00:00:00Z'));

const ROOT = join(import.meta.dir, '..');

/* ------------------------------------------------------------ stand-ins */

function d1() {
  const db = new Database(':memory:');
  // every migration, in order (site decisions 166 added 0002_reports.sql)
  for (const f of readdirSync(join(ROOT, 'migrations')).filter((n) => n.endsWith('.sql')).sort()) {
    db.exec(readFileSync(join(ROOT, 'migrations', f), 'utf8'));
  }
  const prep = (sql) => {
    const st = { sql, args: [] };
    st.bind = (...a) => { st.args = a; return st; };
    st.run = async () => { db.query(sql).run(...st.args); return { success: true }; };
    st.all = async () => ({ results: db.query(sql).all(...st.args) });
    st.first = async () => db.query(sql).get(...st.args);
    return st;
  };
  return {
    raw: db,
    prepare: prep,
    batch: async (stmts) => { db.transaction(() => stmts.forEach((s) => db.query(s.sql).run(...s.args)))(); },
  };
}

function kv() {
  const m = new Map();
  return {
    m,
    get: async (k) => (m.has(k) ? m.get(k).v : null),
    put: async (k, v, o) => {
      if (o && o.expiration && o.expiration * 1000 < Date.now() + 60000) throw new Error('expiration < 60 s');
      m.set(k, { v, exp: o && o.expiration });
    },
    delete: async (k) => { m.delete(k); },
  };
}

const CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0';

function request(body, o = {}) {
  const headers = new Headers({
    Origin: o.origin === undefined ? 'https://ordpar.no' : o.origin,
    'User-Agent': o.ua === undefined ? CHROME : o.ua,
    'CF-Connecting-IP': o.ip || '192.0.2.1',
    'Content-Type': 'text/plain;charset=UTF-8',
  });
  if (o.origin === null) headers.delete('Origin');
  for (const [k, v] of Object.entries(o.headers || {})) headers.set(k, v);
  const r = new Request('https://ordpar-receiver.example.workers.dev' + (o.path || '/e'), {
    method: o.method || 'POST', headers,
    body: (o.method || 'POST') === 'POST' ? (typeof body === 'string' ? body : JSON.stringify(body)) : undefined,
  });
  Object.defineProperty(r, 'cf', { value: { asn: o.asn || 2119, asOrganization: 'Telenor Norge AS' } });
  return r;
}

let env, pending;
async function send(body, o) {
  pending = [];
  const res = await handle(request(body, o), env, (p) => pending.push(p), o && o.now);
  await Promise.all(pending);
  return res;
}
const rows = (sql) => env.DB.raw.query(sql).all();

// the counting ON here (COUNTING '1'): these are the counting's tests; with it off, as
// configured, /e is not served (site decisions 166: test/report.test.js)
beforeEach(() => { env = { DB: d1(), SECRETS: kv(), ALLOW_LOCAL: '0', COUNTING: '1' }; forget(); });

/* ------------------------------------------------------------ validation */

describe('parseEvent: what an event may carry (site decisions 104, 2026-11-30: daily readers only)', () => {
  test('two kinds, a visit and an install, each its kind and nothing else; any other field dropped', () => {
    expect(R.parseEvent('{"type":"view","path":"/bm-en/12/","id":"x","ua":"y","query":"hus","lang":"en"}'))
      .toEqual({ status: 'ok', event: { type: 'view' } });
    expect(R.parseEvent('{"type":"view"}')).toEqual({ status: 'ok', event: { type: 'view' } });
    expect(R.parseEvent('{"type":"install","path":"/x"}')).toEqual({ status: 'ok', event: { type: 'install' } });
  });

  test('the search messages of the earlier design are not events', () => {
    for (const t of ['{"type":"hit","query":"hus"}', '{"type":"hit","query":"hus","lang":"en"}',
      '{"type":"miss","query":"vus"}', '{"type":"miss","query":"vus","word":"hus","position":2}',
      '{"type":"pick","query":"hu","word":"hus","position":1}']) {
      expect(R.parseEvent(t)).toEqual({ status: 'bad' });
    }
  });

  test('not an event: 400 material', () => {
    for (const t of ['', 'x', '[]', 'null', '{}', '{"type":"click"}', '{"type":"toString"}', '{"type":"__proto__"}',
      '{"type":["view"]}', '{"type":"VIEW"}', JSON.stringify({ type: 'view', pad: 'a'.repeat(600) })]) {
      expect(R.parseEvent(t).status).toBe('bad');
    }
  });

  test('origins: ordpar.no; 127.0.0.1 only when ALLOW_LOCAL', () => {
    expect(R.allowedOrigin('https://ordpar.no', false)).toBe(true);
    expect(R.allowedOrigin('http://ordpar.no', false)).toBe(false);
    expect(R.allowedOrigin('https://ordpar.no.evil.example', false)).toBe(false);
    expect(R.allowedOrigin('http://127.0.0.1:8099', false)).toBe(false);
    expect(R.allowedOrigin('http://127.0.0.1:8099', true)).toBe(true);
    expect(R.allowedOrigin(null, true)).toBe(false);
  });

  test('the day in UTC; no minute', () => {
    const d = new Date('2026-10-23T23:59:30Z');
    expect(R.dayOf(d)).toBe('2026-10-23');
    expect(R.minuteOf).toBe(undefined);
    expect(R.daysBefore('2026-03-01', 1)).toBe('2026-02-28');
    expect(R.daysBefore('2026-10-23', 90)).toBe('2026-07-25');
  });
});

/* ------------------------------------------------------------ the bot lists */

describe('layers 2 and 5: the kept lists', () => {
  test('ordinary browsers pass; crawlers, headless browsers and no browser name do not', () => {
    for (const ua of [CHROME,
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
      'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1',
      'Mozilla/5.0 (Linux; Android 14; SAMSUNG SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36',
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15',
      'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Mobile Safari/537.36',
      'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 OPR/120.0.0.0']) {
      expect(isCrawler(ua)).toBe(false);
    }
    for (const ua of ['Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
      'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/116.0.1938.76 Safari/537.36',
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/141.0.0.0 Safari/537.36',
      'curl/8.9.1', 'python-requests/2.32.3', '', null, undefined]) {
      expect(isCrawler(ua)).toBe(true);
    }
  });

  test('the big clouds are on the data-centre list; home and mobile networks and the privacy relays are not', () => {
    for (const asn of [16509, 14618, 15169, 8075, 14061, 24940, 16276]) expect(isDataCentre(asn)).toBe(true);
    // Telenor, Telia, Ice (NO); Cloudflare, Akamai, Fastly (iCloud Private Relay egress); Apple
    for (const asn of [2119, 12929, 29695, 13335, 20940, 36183, 54113, 714, undefined, 'x']) {
      expect(isDataCentre(asn)).toBe(false);
    }
  });

  test('the lists name their source and commit', () => {
    expect(LISTS.crawlers.source).toContain('monperrus/crawler-user-agents');
    expect(LISTS.networks.source).toContain('brianhama/bad-asn-list');
    expect(LISTS.crawlers.commit).toMatch(/^[0-9a-f]{40}$/);
    expect(LISTS.networks.commit).toMatch(/^[0-9a-f]{40}$/);
    expect(LISTS.crawlers.count).toBeGreaterThan(1000);
  });

  test('the crawler check stays well inside 10 ms of CPU', () => {
    const t0 = performance.now();
    for (let i = 0; i < 200; i++) isCrawler(CHROME + i);
    expect((performance.now() - t0) / 200).toBeLessThan(2);
  });
});

/* ------------------------------------------------------------ the code */

describe('104: the daily scrambled code', () => {
  test('one address and browser give one code under one secret, another under the next day\'s', async () => {
    const k1 = await importKey(newSecret()), k2 = await importKey(newSecret());
    const a = await dailyCode(k1, '192.0.2.1', CHROME);
    expect(a).toMatch(/^[0-9a-f]{16}$/);
    expect(await dailyCode(k1, '192.0.2.1', CHROME)).toBe(a);
    expect(await dailyCode(k1, '192.0.2.2', CHROME)).not.toBe(a);
    expect(await dailyCode(k1, '192.0.2.1', CHROME + ' x')).not.toBe(a);
    expect(await dailyCode(k2, '192.0.2.1', CHROME)).not.toBe(a);
  });

  test('a known vector: HMAC-SHA-256, the first 8 bytes', async () => {
    // RFC 4231 test case 2 has a short key; ours are 32 bytes: checked against bun's own HMAC
    const secret = '00'.repeat(31) + '01';
    const want = new Bun.CryptoHasher('sha256', Buffer.from(secret, 'hex')).update('ip\nua').digest('hex').slice(0, 16);
    expect(await dailyCode(await importKey(secret), 'ip', 'ua')).toBe(want);
  });

  test('the secret: made once a day, expiring five minutes after its day, yesterday\'s deleted', async () => {
    const today = R.dayOf(new Date());
    const k = await keyFor(env.SECRETS, today);
    expect(env.SECRETS.m.get(PREFIX + today).v).toMatch(/^[0-9a-f]{64}$/);
    expect(env.SECRETS.m.get(PREFIX + today).exp).toBe(expiry(today));
    expect(expiry('2026-10-23')).toBe(Date.parse('2026-10-24T00:05:00Z') / 1000);
    forget();
    const k2 = await keyFor(env.SECRETS, today);              // read back, not made again
    expect(await dailyCode(k2, 'a', 'b')).toBe(await dailyCode(k, 'a', 'b'));
    const yesterday = R.daysBefore(today, 1);
    env.SECRETS.m.set(PREFIX + yesterday, { v: newSecret(), exp: 0 });
    await rotate(env.SECRETS, today);
    expect(env.SECRETS.m.has(PREFIX + yesterday)).toBe(false);
    const keys = [...env.SECRETS.m.keys()].sort();
    expect(keys.length).toBe(2);                               // today's and tomorrow's
    expect(keys[0]).toBe(PREFIX + today);
    expect(keys[1]).toBe(PREFIX + R.daysBefore(today, -1));          // tomorrow's, a day ahead
  });
});

/* ------------------------------------------------------------ the endpoint */

const count = (table) => rows(`SELECT count(*) AS n FROM ${table}`)[0].n;

describe('the endpoint: POST /e', () => {
  test('a visit: 204, no body, CORS for ordpar.no; stored as exactly one line (the day and the code) and one more in the hour\'s count', async () => {
    const res = await send({ type: 'view' }, { now: new Date('2026-10-23T10:15:00Z') });
    expect(res.status).toBe(204);
    expect(await res.text()).toBe('');
    expect(res.headers.get('Access-Control-Allow-Origin')).toBe('https://ordpar.no');
    const all = everyRow();
    expect(all.map((r) => r.table).sort()).toEqual(['hourly_views', 'reader_codes']);   // nothing else
    expect(rows('SELECT * FROM hourly_views')).toEqual([{ hour: '2026-10-23T10', views: 1 }]);
    const v = rows('SELECT * FROM reader_codes');
    expect(Object.keys(v[0]).sort()).toEqual(['code', 'day']);
    expect(v[0].day).toBe('2026-10-23');
    expect(v[0].code).toMatch(/^[0-9a-f]{16}$/);
    // the address and the browser name are nowhere in the database
    const dump = JSON.stringify(all);
    expect(dump).not.toContain('192.0.2.1');
    expect(dump).not.toContain('Chrome');
  });

  test('a second visit with the same code that day adds no reader line, only to the hour\'s count; whatever a visit carries is dropped', async () => {
    await send({ type: 'view' }, { now: new Date('2026-10-23T10:15:00Z') });
    const before = JSON.stringify(rows('SELECT * FROM reader_codes'));
    await send({ type: 'view' }, { now: new Date('2026-10-23T10:16:00Z') });
    await send({ type: 'view', path: '/bm-en/hus/', query: 'hus' }, { now: new Date('2026-10-23T23:59:00Z') });
    expect(JSON.stringify(rows('SELECT * FROM reader_codes'))).toBe(before);
    expect(rows('SELECT * FROM hourly_views')).toEqual([
      { hour: '2026-10-23T10', views: 2 }, { hour: '2026-10-23T23', views: 1 }]);
    expect(everyRow().map((r) => r.table).sort()).toEqual(['hourly_views', 'hourly_views', 'reader_codes']);
    expect(count('reader_codes')).toBe(1);
    expect(JSON.stringify(everyRow())).not.toContain('hus');
  });

  test('a search message is refused (400) and nothing is stored', async () => {
    for (const body of [{ type: 'hit', query: 'hus' }, { type: 'hit', query: 'house', lang: 'en' },
      { type: 'miss', query: 'vus', word: 'hus', position: 1 }, { type: 'miss', query: 'kvs', word: null, position: null },
      { type: 'pick', query: 'hu', word: 'hus', position: 3 }]) {
      const res = await send(body);
      expect(res.status).toBe(400);
      expect(await res.text()).toBe('');
    }
    expect(everyRow()).toEqual([]);
    expect(env.SECRETS.m.size).toBe(0);
  });

  test('an install: a count per day, no code, no secret read', async () => {
    await send({ type: 'install' });
    await send({ type: 'install', path: '/x' });
    expect(rows('SELECT * FROM installs')).toEqual([{ day: '2026-10-23', n: 2 }]);
    expect(everyRow().length).toBe(1);
    expect(env.SECRETS.m.size).toBe(0);
  });

  test('bots (layers 2 and 5): 204, nothing stored', async () => {
    expect((await send({ type: 'view' }, { ua: 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)' })).status).toBe(204);
    expect((await send({ type: 'view' }, { asn: 16509 })).status).toBe(204);
    expect((await send({ type: 'view' }, { ua: '' })).status).toBe(204);
    expect(everyRow()).toEqual([]);
  });

  test('decisions 104: Sec-GPC: 1 — answered 204, nothing stored, no secret made', async () => {
    const gpc = { headers: { 'Sec-GPC': '1' } };
    expect((await send({ type: 'view' }, gpc)).status).toBe(204);
    expect((await send({ type: 'install' }, gpc)).status).toBe(204);
    expect(everyRow()).toEqual([]);
    expect(env.SECRETS.m.size).toBe(0);
    // any other value is no signal
    await send({ type: 'view' }, { headers: { 'Sec-GPC': '0' } });
    expect(count('reader_codes')).toBe(1);
  });

  test('anything else: 400 with no body and no echo', async () => {
    const cases = [
      [{ type: 'view' }, { origin: 'https://example.com' }],
      [{ type: 'view' }, { origin: null }],
      [{ type: 'view' }, { origin: 'http://127.0.0.1:8099' }],
      [{ type: 'view' }, { path: '/x' }],
      [null, { method: 'GET' }],
      ['<script>alert(1)</script>', {}],
      [{ type: 'view', pad: 'x'.repeat(600) }, {}],
      [{ type: 'unknown' }, {}],
    ];
    for (const [body, o] of cases) {
      const res = await send(body, o);
      expect(res.status).toBe(400);
      expect(await res.text()).toBe('');
    }
    expect(everyRow()).toEqual([]);
  });

  test('a preflight from ordpar.no is answered; local test origins only with ALLOW_LOCAL', async () => {
    const res = await send(null, { method: 'OPTIONS' });
    expect(res.status).toBe(204);
    expect(res.headers.get('Access-Control-Allow-Methods')).toBe('POST');
    env.ALLOW_LOCAL = '1';
    expect((await send({ type: 'view' }, { origin: 'http://127.0.0.1:8099' })).status).toBe(204);
  });

  test('one day: one line per device; the next day, a new code', async () => {
    const d1 = new Date('2026-10-23T08:00:00Z'), d2 = new Date('2026-10-24T08:00:00Z');
    await send({ type: 'view' }, { now: d1 });
    await send({ type: 'view' }, { now: d1 });
    await send({ type: 'view' }, { now: d1, ip: '198.51.100.7' });
    await send({ type: 'view' }, { now: d2 });
    const c = rows('SELECT day, code FROM reader_codes');
    expect(c.length).toBe(3);
    const first = c.filter((r) => r.day === '2026-10-23').map((r) => r.code);
    expect(first.length).toBe(2);
    expect(first).not.toContain(c.find((r) => r.day === '2026-10-24').code);
  });

  test('a body over 512 bytes is refused when it comes without a Content-Length, counted in bytes', async () => {
    // Found in the local run under wrangler dev (2026-10-23): a chunked body has no Content-Length,
    // and the text check counted characters, so 625 bytes of "ø" (325 characters) got through.
    const streamed = (text) => {
      const bytes = new TextEncoder().encode(text);
      const r = new Request('https://ordpar-receiver.example.workers.dev/e', {
        method: 'POST', duplex: 'half',
        headers: { Origin: 'https://ordpar.no', 'User-Agent': CHROME, 'CF-Connecting-IP': '192.0.2.1' },
        body: new ReadableStream({ start(c) { c.enqueue(bytes.slice(0, 100)); c.enqueue(bytes.slice(100)); c.close(); } }),
      });
      Object.defineProperty(r, 'cf', { value: { asn: 2119 } });
      return r;
    };
    const big = JSON.stringify({ type: 'view', pad: 'ø'.repeat(300) });
    expect(big.length).toBeLessThan(R.MAX_BODY);
    expect(new TextEncoder().encode(big).length).toBeGreaterThan(R.MAX_BODY);
    pending = [];
    const res = await handle(streamed(big), env, (p) => pending.push(p));
    await Promise.all(pending);
    expect(res.status).toBe(400);
    expect(await res.text()).toBe('');
    expect(everyRow()).toEqual([]);
    // a small streamed body is read whole and acted on
    pending = [];
    const ok = await handle(streamed(JSON.stringify({ type: 'view', pad: 'ø'.repeat(40) })), env, (p) => pending.push(p));
    await Promise.all(pending);
    expect(ok.status).toBe(204);
    expect(count('reader_codes')).toBe(1);
  });
});

/* ------------------------------------------------------------ the stored shape */

/** Every table and view in the schema, with its columns, and every index with its columns. */
function schema() {
  const db = env.DB.raw;
  const tables = db.query("SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'")
    .all().map((t) => ({ name: t.name, cols: db.query(`PRAGMA table_info("${t.name}")`).all().map((c) => c.name) }));
  const indexes = db.query("SELECT name, tbl_name FROM sqlite_master WHERE type = 'index'").all()
    .map((i) => ({ name: i.name, table: i.tbl_name, cols: db.query(`PRAGMA index_info("${i.name}")`).all().map((c) => c.name) }));
  return { tables, indexes };
}

/** Every row of every table, as {table, values}. */
function everyRow() {
  const out = [];
  for (const t of schema().tables) {
    for (const r of rows(`SELECT * FROM "${t.name}"`)) out.push({ table: t.name, values: Object.values(r).map(String) });
  }
  return out;
}

/** The reports' and the survey's tables (site decisions 166, 173): what a reader writes and sends
 *  themselves, under their own rules, apart from the counting. */
const READERS_OWN = ['reports', 'report_hours', 'surveys'];

describe('site decisions 104 (2026-11-30): the counting stores daily readers, hourly page views and installs, nothing else', () => {
  test('the counting\'s tables, exactly: the reader lines, the daily readers, the hourly views, the installs', () => {
    const { tables } = schema();
    const counting = tables.filter((t) => !READERS_OWN.includes(t.name));
    expect(counting.map((t) => t.name).sort()).toEqual(['daily_readers', 'hourly_views', 'installs', 'reader_codes']);
    expect(tables.find((t) => t.name === 'hourly_views').cols.sort()).toEqual(['hour', 'views']);
    expect(tables.find((t) => t.name === 'reader_codes').cols.sort()).toEqual(['code', 'day']);
    expect(tables.find((t) => t.name === 'daily_readers').cols.sort()).toEqual(['day', 'readers']);
    expect(tables.find((t) => t.name === 'installs').cols.sort()).toEqual(['day', 'n']);
  });

  test('no table has a column that could hold a path, a query, a word or a minute (the reports and the survey apart); only the reader lines hold a code', () => {
    const { tables, indexes } = schema();
    // `hour` is the hourly count's key ("2026-10-23T10"), in the one table with no code
    const ALLOWED = new Set(['day', 'code', 'readers', 'n', 'hour', 'views']);
    expect(tables.filter((t) => t.cols.includes('code')).map((t) => t.name)).toEqual(['reader_codes']);
    expect(tables.filter((t) => t.cols.includes('hour') && !READERS_OWN.includes(t.name)).map((t) => t.name))
      .toEqual(['hourly_views']);
    for (const t of tables.filter((x) => !READERS_OWN.includes(x.name))) {
      expect([t.name, t.cols.filter((c) => !ALLOWED.has(c))]).toEqual([t.name, []]);
    }
    for (const i of indexes.filter((x) => !READERS_OWN.includes(x.table))) {
      expect([i.name, i.cols.filter((c) => !ALLOWED.has(c))]).toEqual([i.name, []]);
    }
  });

  test('the reader lines keep no order of arrival: no rowid, the key (day, code) alone', async () => {
    for (const ip of ['192.0.2.9', '192.0.2.1', '198.51.100.7', '203.0.113.4']) await send({ type: 'view' }, { ip });
    expect(() => rows('SELECT rowid FROM reader_codes')).toThrow();          // WITHOUT ROWID
    const got = rows('SELECT * FROM reader_codes');                           // the table's own order
    expect(got.length).toBe(4);
    expect(got.map((r) => r.code)).toEqual(got.map((r) => r.code).slice().sort());   // the key's order
  });
});

/* ------------------------------------------------------------ the hourly count of page views */

describe('site decisions 104 (2026-11-30): page views counted per UTC hour, nothing else', () => {
  test('three visits from one code in one hour: one reader line, an hourly count of 3', async () => {
    for (const m of ['10:05', '10:20', '10:59']) {
      expect((await send({ type: 'view' }, { now: new Date('2026-10-23T' + m + ':00Z') })).status).toBe(204);
    }
    expect(count('reader_codes')).toBe(1);
    expect(rows('SELECT * FROM hourly_views')).toEqual([{ hour: '2026-10-23T10', views: 3 }]);
  });

  test('visits in two hours give two rows, in the key\'s order', async () => {
    await send({ type: 'view' }, { now: new Date('2026-10-23T14:10:00Z') });
    await send({ type: 'view' }, { now: new Date('2026-10-23T09:59:00Z'), ip: '198.51.100.7' });
    await send({ type: 'view' }, { now: new Date('2026-10-23T14:50:00Z'), ip: '198.51.100.7' });
    expect(rows('SELECT * FROM hourly_views')).toEqual([
      { hour: '2026-10-23T09', views: 1 }, { hour: '2026-10-23T14', views: 2 }]);
    expect(count('reader_codes')).toBe(2);
  });

  test('the table holds the hour and a count only: no code, no path, no minute, no rowid', () => {
    const t = schema().tables.find((x) => x.name === 'hourly_views');
    expect(t.cols.sort()).toEqual(['hour', 'views']);
    expect(() => rows('SELECT rowid FROM hourly_views')).toThrow();          // WITHOUT ROWID
    expect(schema().indexes.filter((i) => i.table === 'hourly_views')).toEqual([]);
  });

  test('a refused or dropped message raises nothing', async () => {
    await send({ type: 'hit', query: 'hus' });                                  // refused, 400
    await send({ type: 'view' }, { origin: 'https://example.com' });            // another origin
    await send({ type: 'view' }, { ua: 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)' });
    await send({ type: 'view' }, { asn: 16509 });                               // a data centre
    await send({ type: 'view' }, { headers: { 'Sec-GPC': '1' } });              // Global Privacy Control
    await send({ type: 'install' });                                            // an install is not a page view
    expect(rows('SELECT * FROM hourly_views')).toEqual([]);
    expect(count('reader_codes')).toBe(0);
  });

  test('the reader line and the hour\'s count are written in one batch; the daily run leaves the counts', async () => {
    const calls = [];
    const db = env.DB;
    env.DB = Object.assign({}, db, { batch: async (stmts) => { calls.push(stmts.map((s) => s.sql)); return db.batch(stmts); } });
    await send({ type: 'view' }, { now: new Date('2026-10-22T23:30:00Z') });
    env.DB = db;
    expect(calls.length).toBe(1);
    expect(calls[0].length).toBe(2);
    expect(calls[0].join(' ')).toContain('reader_codes');
    expect(calls[0].join(' ')).toContain('hourly_views');
    await daily(env, new Date('2026-10-23T00:05:00Z'));
    expect(rows('SELECT * FROM hourly_views')).toEqual([{ hour: '2026-10-22T23', views: 1 }]);
    expect(count('reader_codes')).toBe(0);
  });
});

/* ------------------------------------------------------------ the daily run */

/** One reader line as the Worker stores it (`store`). */
function line(day, code) {
  env.DB.raw.query('INSERT INTO reader_codes (day, code) VALUES (?1, ?2) ON CONFLICT DO NOTHING').run(day, code);
}

describe('the daily run: a finished day counted, its lines deleted', () => {
  test('every finished day: its readers are its lines, stored; its lines deleted in the same run; today left alone', async () => {
    line('2026-10-21', 'a');
    line('2026-10-22', 'a'); line('2026-10-22', 'b'); line('2026-10-22', 'b');   // the second b stores nothing
    line('2026-10-23', 'c');
    const out = await daily(env, new Date('2026-10-23T00:05:00Z'));
    expect(out.counted).toEqual(['2026-10-21', '2026-10-22']);
    expect(rows('SELECT * FROM daily_readers ORDER BY day')).toEqual([
      { day: '2026-10-21', readers: 1 },
      { day: '2026-10-22', readers: 2 },
    ]);
    expect(rows('SELECT day, code FROM reader_codes')).toEqual([{ day: '2026-10-23', code: 'c' }]);
    // run again the same morning: nothing to do, nothing doubled
    expect((await daily(env, new Date('2026-10-23T03:00:00Z'))).counted).toEqual([]);
    expect(rows('SELECT * FROM daily_readers ORDER BY day').map((r) => r.readers)).toEqual([1, 2]);
  });

  test('visits through the Worker, then the run: one number for the day, no line left', async () => {
    const day = new Date('2026-10-22T09:00:00Z');
    for (const ip of ['192.0.2.1', '192.0.2.1', '198.51.100.7', '192.0.2.1']) await send({ type: 'view' }, { ip, now: day });
    await send({ type: 'install' }, { now: day });
    expect(count('reader_codes')).toBe(2);
    await daily(env, new Date('2026-10-23T00:05:00Z'));
    expect(rows('SELECT * FROM daily_readers')).toEqual([{ day: '2026-10-22', readers: 2 }]);
    expect(count('reader_codes')).toBe(0);
    expect(rows('SELECT * FROM installs')).toEqual([{ day: '2026-10-22', n: 1 }]);
  });

  test('a line that arrives for a day already counted is added to it, not lost', async () => {
    line('2026-10-22', 'a');
    await daily(env, new Date('2026-10-23T00:05:00Z'));
    line('2026-10-22', 'b');
    await daily(env, new Date('2026-10-24T00:05:00Z'));
    expect(rows('SELECT * FROM daily_readers')).toEqual([{ day: '2026-10-22', readers: 2 }]);
    expect(count('reader_codes')).toBe(0);
  });

  test('the count and the deletion go together: one batch', async () => {
    line('2026-10-22', 'a');
    const calls = [];
    const db = env.DB;
    env.DB = Object.assign({}, db, { batch: async (stmts) => { calls.push(stmts.map((s) => s.sql)); return db.batch(stmts); } });
    await daily(env, new Date('2026-10-23T00:05:00Z'));
    env.DB = db;
    expect(calls.length).toBe(1);
    expect(calls[0].length).toBe(2);
    expect(calls[0][0]).toContain('INSERT INTO daily_readers');
    expect(calls[0][1]).toContain('DELETE FROM reader_codes');
  });

  test('the run rotates the secret', async () => {
    env.SECRETS.m.set(PREFIX + '2026-10-22', { v: newSecret(), exp: 0 });
    const now = new Date();
    await daily(env, now);
    expect(env.SECRETS.m.has(PREFIX + R.daysBefore(R.dayOf(now), 1))).toBe(false);
    expect(env.SECRETS.m.has(PREFIX + R.dayOf(now))).toBe(true);
  });
});

/* ------------------------------------------------------------ the configuration */

describe('wrangler.jsonc', () => {
  const text = readFileSync(join(ROOT, 'wrangler.jsonc'), 'utf8');
  const cfg = JSON.parse(text.replace(/^\s*\/\/.*$/gm, ''));
  test('Workers Logs off (104\'s box, item 3), no Logpush, no traces', () => {
    expect(cfg.observability.enabled).toBe(false);
    expect(cfg.observability.logs.enabled).toBe(false);
    expect(cfg.observability.logs.invocation_logs).toBe(false);
    expect(cfg.observability.traces.enabled).toBe(false);
    expect(cfg.logpush).toBe(false);
  });
  test('one daily Cron Trigger, local origins off, D1 bound; KV (the daily secret) bound with the counting on (104)', () => {
    expect(cfg.triggers.crons).toEqual(['5 0 * * *']);
    expect(cfg.vars.ALLOW_LOCAL).toBe('0');
    expect(cfg.d1_databases[0].binding).toBe('DB');
    expect(cfg.kv_namespaces.length).toBe(1);
    expect(cfg.kv_namespaces[0].binding).toBe('SECRETS');
    expect(cfg.kv_namespaces[0].id).toMatch(/^[0-9a-f]{32}$/);
    expect(cfg.workers_dev).toBe(true);
  });
  test('the Worker never logs', () => {
    for (const f of ['worker.js', 'rules.js', 'bots.js', 'code.js', 'secret.js', 'sql.js']) {
      expect(readFileSync(join(ROOT, 'src', f), 'utf8')).not.toMatch(/console\./);
    }
  });
});
