// The receiver's rules, pure functions with no Cloudflare in them (site decisions 26, 104):
// what an event may carry, the day, the allowed origins.
// Tested under bun with no network: ordpar/tests/test_ordpar_receiver104.py.
//
// Two kinds only (site decisions 104, narrowed 2026-11-30: daily readers only): a visit
// (`view`) and an install. No search, suggestion or page address is taken; any other kind is not
// an event (400, nothing stored).

/** Bytes: a larger body is refused unread. */
export const MAX_BODY = 512;

export const ORIGIN = 'https://ordpar.no';
const LOCAL_ORIGIN = /^http:\/\/127\.0\.0\.1(:\d{1,5})?$/;

/** The two kinds (no prototype: "toString" is not a kind). */
const TYPES = Object.assign(Object.create(null), { view: 1, install: 1 });

/** Is `origin` allowed to send events? `allowLocal` adds http://127.0.0.1:<port> (local tests). */
export function allowedOrigin(origin, allowLocal) {
  if (origin === ORIGIN) return true;
  return !!allowLocal && typeof origin === 'string' && LOCAL_ORIGIN.test(origin);
}

/** "2026-10-23" for a Date, in UTC (Cron Triggers run on UTC too). */
export function dayOf(date) {
  return date.toISOString().slice(0, 10);
}

/** The day `n` days before `day` ("YYYY-MM-DD"). */
export function daysBefore(day, n) {
  const d = new Date(day + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() - n);
  return dayOf(d);
}

/**
 * One event's body (the request's text) -> `{status, event}`:
 *   status 'ok'   — `event` is what is acted on: its kind and nothing else, every other field
 *                   dropped;
 *   status 'bad'  — not an event: answered 400, nothing stored.
 * The kinds (the page's `events.js` sends exactly these):
 *   {type: 'view'}                 a visit: a page of the site was opened, and nothing more
 *   {type: 'install'}              the offline app installed
 * Any other kind is not an event, the search messages of the earlier design ('hit', 'miss',
 * 'pick') included (site decisions 104, 2026-11-30).
 */
export function parseEvent(text) {
  if (typeof text !== 'string' || !text || text.length > MAX_BODY) return { status: 'bad' };
  let o;
  try { o = JSON.parse(text); } catch (e) { return { status: 'bad' }; }
  if (!o || typeof o !== 'object' || Array.isArray(o) || typeof o.type !== 'string' || !TYPES[o.type]) {
    return { status: 'bad' };
  }
  return { status: 'ok', event: { type: o.type } };
}
