// GET /stats (site decisions 229, 2026-12-18): the counting's numbers for Robin's /reports page
// (its Statistics tab), behind the reports' token. Counts only — no code, no reply address — and
// a read writes nothing. Run by ordpar/tests/test_ordpar_receiver104.py, or here with `bun test`.
// D1 is stood in for by bun:sqlite running every migration and the same SQL strings.
import { describe, expect, test, beforeEach, setSystemTime } from 'bun:test';
import { Database } from 'bun:sqlite';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { handle } from '../src/worker.js';
import * as SQL from '../src/sql.js';

setSystemTime(new Date('2026-12-18T12:00:00Z'));

const ROOT = join(import.meta.dir, '..');
const TOKEN = 'a-test-token-of-some-length-0123456789';
const NOW = new Date('2026-12-18T14:30:00Z');

function d1() {
  const db = new Database(':memory:');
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

let env;
function call(path, o = {}) {
  const headers = new Headers();
  if (o.token) headers.set('Authorization', 'Bearer ' + o.token);
  const req = new Request('https://ordpar-receiver.example.workers.dev' + path, { method: o.method || 'GET', headers });
  return handle(req, env, (p) => p, o.now || NOW);
}
const exec = (sql) => env.DB.raw.exec(sql);
const all = (sql) => env.DB.raw.query(sql).all();

/** A small history: three counted days, one day the daily run has not reached yet (2026-12-17,
 *  its lines still in reader_codes), today's lines, page views per hour, installs in two months. */
function seed() {
  exec(`INSERT INTO daily_readers (day, readers) VALUES
    ('2026-11-29', 4), ('2026-11-30', 6), ('2026-12-15', 10), ('2026-12-16', 20)`);
  exec(`INSERT INTO reader_codes (day, code) VALUES
    ('2026-12-17', 'a'), ('2026-12-17', 'b'), ('2026-12-17', 'c'),
    ('2026-12-18', 'a'), ('2026-12-18', 'd')`);
  exec(`INSERT INTO hourly_views (hour, views) VALUES
    ('2026-11-30T10', 9), ('2026-12-15T08', 15), ('2026-12-15T21', 15), ('2026-12-16T00', 50),
    ('2026-12-17T23', 7), ('2026-12-18T09', 4), ('2026-12-18T14', 3)`);
  exec(`INSERT INTO installs (day, n) VALUES ('2026-11-30', 2), ('2026-12-16', 1), ('2026-12-18', 1)`);
}

function snapshot() {
  return JSON.stringify(['daily_readers', 'reader_codes', 'hourly_views', 'installs', 'reports', 'surveys', 'report_hours']
    .map((t) => all('SELECT * FROM ' + t)));
}

beforeEach(() => { env = { DB: d1(), REPORTS_TOKEN: TOKEN, COUNTING: '1' }; });

describe('GET /stats: behind the token', () => {
  test('without the token, a wrong one, or the secret unset: 401, no body', async () => {
    seed();
    for (const o of [{}, { token: 'wrong-token-of-some-length-0000' }]) {
      const res = await call('/stats', o);
      expect(res.status).toBe(401);
      expect(await res.text()).toBe('');
    }
    delete env.REPORTS_TOKEN;
    expect((await call('/stats', { token: TOKEN })).status).toBe(401);
  });
  test('another method or path: 404, nothing written', async () => {
    seed();
    const before = snapshot();
    expect((await call('/stats', { method: 'POST', token: TOKEN })).status).toBe(404);
    expect((await call('/stats/x', { token: TOKEN })).status).toBe(404);
    expect(snapshot()).toBe(before);
  });
});

describe('GET /stats: the numbers', () => {
  test('JSON, no CORS, no-store; counts only', async () => {
    seed();
    const res = await call('/stats', { token: TOKEN });
    expect(res.status).toBe(200);
    expect(res.headers.get('Content-Type')).toContain('application/json');
    expect(res.headers.get('Cache-Control')).toBe('no-store');
    expect(res.headers.get('Access-Control-Allow-Origin')).toBe(null);
    const got = await res.json();
    expect(Object.keys(got).sort()).toEqual(['days', 'generated', 'installs_total', 'months', 'today']);
    // no reader's code anywhere in the answer
    const text = JSON.stringify(got);
    for (const code of ['"a"', '"b"', '"c"', '"d"']) expect(text).not.toContain(code);
  });
  test('today so far: its distinct codes and its hours\' views', async () => {
    seed();
    const got = await (await call('/stats', { token: TOKEN })).json();
    expect(got.today).toEqual({ day: '2026-12-18', readers: 2, views: 7 });
    expect(got.generated).toBe('2026-12-18T14:30:00.000Z');
  });
  test('days: every calendar day from today back to the first counted day, newest first', async () => {
    seed();
    const got = await (await call('/stats', { token: TOKEN })).json();
    expect(got.days.length).toBe(20);                    // 2026-11-29 … 2026-12-18
    expect(got.days[0]).toEqual({ day: '2026-12-18', readers: null, views: 7 });
    // the day the daily run has not reached: its lines counted as the run would count them
    expect(got.days[1]).toEqual({ day: '2026-12-17', readers: 3, views: 7 });
    expect(got.days[2]).toEqual({ day: '2026-12-16', readers: 20, views: 50 });
    expect(got.days[3]).toEqual({ day: '2026-12-15', readers: 10, views: 30 });
    expect(got.days[4]).toEqual({ day: '2026-12-14', readers: 0, views: 0 });   // nobody that day
    expect(got.days.at(-2)).toEqual({ day: '2026-11-30', readers: 6, views: 9 });
    expect(got.days.at(-1)).toEqual({ day: '2026-11-29', readers: 4, views: 0 });
  });
  test('?days= limits the list (default 30, at most 400; nonsense the default)', async () => {
    seed();
    const n = async (q) => (await (await call('/stats' + q, { token: TOKEN })).json()).days.length;
    expect(await n('?days=3')).toBe(3);
    expect(await n('?days=0')).toBe(1);
    expect(await n('?days=x')).toBe(20);
    exec("INSERT INTO daily_readers (day, readers) VALUES ('2024-01-01', 1)");
    expect(await n('')).toBe(30);
    expect(await n('?days=100000')).toBe(400);
  });
  test('months: average daily readers of counted days, views and installs, newest first; the installs\' total', async () => {
    seed();
    const got = await (await call('/stats', { token: TOKEN })).json();
    expect(got.months).toEqual([
      { month: '2026-12', avg_daily_readers: 15, days_counted: 2, views: 94, installs: 2 },
      { month: '2026-11', avg_daily_readers: 5, days_counted: 2, views: 9, installs: 2 },
    ]);
    expect(got.installs_total).toBe(4);
  });
  test('no hourly list: page views per day only (Robin, 2026-12-18)', async () => {
    seed();
    const got = await (await call('/stats', { token: TOKEN })).json();
    expect(got.hours).toBe(undefined);
    expect(JSON.stringify(got)).not.toMatch(/T\d\d"/);
  });
  test('an empty database: today alone, zeros, no months', async () => {
    const got = await (await call('/stats', { token: TOKEN })).json();
    expect(got).toEqual({ generated: '2026-12-18T14:30:00.000Z', today: { day: '2026-12-18', readers: 0, views: 0 },
      days: [{ day: '2026-12-18', readers: null, views: 0 }], months: [], installs_total: 0 });
  });
  test('a read writes nothing', async () => {
    seed();
    const before = snapshot();
    await call('/stats', { token: TOKEN });
    await call('/stats?days=400', { token: TOKEN });
    await call('/stats');
    expect(snapshot()).toBe(before);
  });
  test('every statement it runs only reads', () => {
    for (const k of Object.keys(SQL).filter((k) => k.startsWith('STATS_'))) {
      expect(SQL[k].trim().toUpperCase().startsWith('SELECT')).toBe(true);
    }
    expect(Object.keys(SQL).filter((k) => k.startsWith('STATS_')).length).toBeGreaterThan(3);
  });
});
