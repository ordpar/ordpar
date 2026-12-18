// Site decisions 156 (part B, P1): the changeover between the long and the short class names.
//
// Served: the build in short names (its pages link `/site/c/…`; `/site/…` holds the scripts and
// sheets in long names). The build before part B (args.before, a folder) is served IN PLACE of
// chosen addresses by the browser itself (CDP `Fetch`), so a page or a script from before meets the
// pages and scripts of after, as on a reader's device in the minutes after a deploy:
//
//   new         the page 24627 (args.page), its own; then a small article (args.target) opened
//   oldpage     the page as the build before wrote it, with the scripts and sheets it links
//               (`/site/…`, now the long copies of today's code); the small article fetched new
//   oldfetched  today's page; the small article's page as the build before wrote it (an installed
//               copy not yet updated, a page the browser cached)
//   oldtab      the page AND its scripts and sheets from before (a tab opened before the deploy);
//               then the interception off: the small article is fetched new by the old script
//   newsearch   the search for args.query, today's
//   oldsearch   the search page from before (cached) with today's long scripts; the article new
//   oldtabsearch the search page and its scripts from before; the article new
//
// For each: the computed style of a few elements, each found by its class in either set of names
// (the page's), the small article's or the result's likewise, and what happened (the address
// after the small article was asked for, the result's list fallback).
//
// Every page here bypasses the site's service worker (CDP `Network.setBypassServiceWorker`, with
// `Network.enable`, without which the bypass is not honoured). A request the worker answers is
// fetched by the worker itself, out of this page's sight, so the interception never sees it: in a
// fresh context the worker (`sw.js`) registers on the first load, claims the page, and answers
// every request until its first look at its cache has settled (`known`), so a small article asked
// for in that window came from today's build, not the build before, and `oldfetched.served` stayed
// empty. Which side of that window the click fell on was a matter of load: the test passed alone
// and failed in the deploy gate (2026-12-06). What the worker serves is not this test's subject.
//
// Run with `Site.check(…, mapped=False)`: the names here are the long ones, and each selector
// matches both forms itself (`sel`), from the map the site serves.
import { open, base, args, run, done, sleep } from './cdp.js';
import { readFileSync, existsSync } from 'fs';
import { join } from 'path';

const MAP = (await (await fetch(base + '/site/classmap.json')).json()).map;
const sel = names => names.split(/\s+/).map(n => {
  const [tag, cls] = n.includes('.') ? n.split('.') : ['', n];
  return MAP[cls] ? `${tag}.${cls}, ${tag}.${MAP[cls]}` : `${tag}.${cls}`;
}).join(', ');

const PAGE_PARTS = ['ordpar-header', 'ordpar-hw', 'ordbok-lemma', 'ordbok-def', 'ordbok-xref', 'ordpar-level',
  'ordpar-infl-toggle', 'ordpar-section-title', 'ordpar-footer'];
const MINI_PARTS = ['ordpar-fmini', 'mini-head', 'mini-hw', 'ordbok-def'];
const RESULT_PARTS = ['ordpar-hw', 'ordbok-lemma', 'ordbok-def', 'ordbok-pos', 'ordbok-head'];
const PROPS = ['display', 'fontSize', 'fontWeight', 'fontStyle', 'color', 'backgroundColor', 'marginTop', 'paddingLeft',
  'borderTopWidth', 'lineHeight'];

const styleOf = (root, parts) => `(() => {
  const root = ${root};
  if (!root) return null;
  const out = {};
  for (const [name, s] of ${JSON.stringify(parts.map(n => [n, sel(n)]))}) {
    const e = root.matches && root.matches(s) ? root : root.querySelector(s);
    if (!e) { out[name] = null; continue; }
    const c = getComputedStyle(e);
    out[name] = ${JSON.stringify(PROPS)}.map(p => c[p]).join('|');
  }
  return out;
})()`;

const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.html': 'text/html; charset=utf-8' };
function fileFor(path) {
  let rel = path.replace(/^\/+/, '');
  if (rel === '' || rel.endsWith('/')) rel += 'index.html';
  const f = join(args.before, rel);
  return existsSync(f) ? f : null;
}

/** Answer the requests whose path `take(path)` accepts from the build before; let the rest through. */
async function intercept(p, take) {
  const state = { on: true, served: [] };
  p.on(async m => {
    if (m.method !== 'Fetch.requestPaused') return;
    const { requestId, request } = m.params;
    const path = new URL(request.url).pathname;
    const f = state.on && take(path) ? fileFor(path) : null;
    try {
      if (f) {
        state.served.push(path);
        const ext = (f.match(/\.[a-z]+$/) || [''])[0];
        await p.send('Fetch.fulfillRequest', { requestId, responseCode: 200,
          responseHeaders: [{ name: 'Content-Type', value: TYPES[ext] || 'application/octet-stream' }],
          body: readFileSync(f).toString('base64') });
      } else {
        await p.send('Fetch.continueRequest', { requestId });
      }
    } catch (e) { /* the page went away */ }
  });
  await p.send('Fetch.enable', { patterns: [{ urlPattern: '*', requestStage: 'Request' }] });
  return state;
}

/** A page opened for one case, the service worker bypassed (the note at the top). */
async function openPage() {
  const p = await open({ w: 1280, h: 900 });
  await p.send('Network.enable');
  await p.send('Network.setBypassServiceWorker', { bypass: true });
  return p;
}

async function waitFor(p, expr, ms = 8000) {
  for (let t = 0; t < ms / 100; t++) {
    // a page that navigates away (the tab from before follows the link) can destroy the context
    // an evaluation runs in: not yet, rather than a thrown check
    let v = null;
    try { v = await p.eval(expr); } catch (e) { v = null; }
    if (v) return v;
    await sleep(100);
  }
  return null;
}

/** The small article for args.target opened from the page: its style, or where the browser went. */
async function openMini(p) {
  const clicked = await p.eval(`(() => {
    const a = [...document.querySelectorAll('a[href^="/bm-en/${args.target}/"]')].filter(e => e.getClientRects().length)[0];
    if (!a) return false; a.scrollIntoView({ block: 'center' }); a.click(); return true; })()`);
  const filled = await waitFor(p, `(() => { const b = document.querySelector(${JSON.stringify(sel('ordpar-fmini'))});
    return !!(b && b.querySelector(${JSON.stringify(sel('ordbok-def'))})); })()`.replace(/\n\s*/g, ' '), 6000);
  await sleep(300);
  let style = null;
  try {
    style = filled ? await p.eval(styleOf(`document.querySelector(${JSON.stringify(sel('ordbok-xmini'))})`, MINI_PARTS)) : null;
  } catch (e) { style = null; }
  let where = null;
  try { where = await p.eval('location.pathname'); } catch (e) { where = null; }
  return { clicked, filled: !!filled, style, where };
}

async function pageCase(name, take, after) {
  const p = await openPage();
  const st = take ? await intercept(p, take) : null;
  await p.goto(base + '/bm-en/' + args.page + '/', 800);
  const r = { links: await p.eval(`[...document.querySelectorAll('link[rel=stylesheet], script[src]')].map(e => e.getAttribute('href') || e.getAttribute('src'))`),
    style: await p.eval(styleOf('document', PAGE_PARTS)) };
  if (after) await after(p, st);
  r.mini = await openMini(p);
  if (r.mini.where && r.mini.where !== '/bm-en/' + args.page + '/') {
    await sleep(1500);
    try {
      r.landed = { where: await p.eval('location.pathname'), style: await p.eval(styleOf('document', PAGE_PARTS)) };
    } catch (e) { r.landed = { error: String(e) }; }
  }
  r.served = st ? st.served : [];
  await p.close();
  out[name] = r;
}

async function searchCase(name, take) {
  const p = await openPage();
  const st = take ? await intercept(p, take) : null;
  await p.goto(base + '/bm-en/#q=' + encodeURIComponent(args.query), 800);
  const full = await waitFor(p, `!!document.querySelector('[data-ordpar-results] ' + ${JSON.stringify(sel('ordbok-def'))}.split(', ').join(', [data-ordpar-results] '))`, 6000);
  const list = await p.eval(`!!document.querySelector('[data-ordpar-results] a[href="/bm-en/${args.searchId}/"]')`);
  await sleep(300);
  out[name] = { full: !!full, list,
    style: full ? await p.eval(styleOf(`document.querySelector('[data-ordpar-results] article')`, RESULT_PARTS)) : null,
    links: await p.eval(`[...document.querySelectorAll('link[rel=stylesheet], script[src]')].map(e => e.getAttribute('href') || e.getAttribute('src'))`),
    served: st ? st.served : [] };
  await p.close();
}

const out = {};
const pagePath = '/bm-en/' + args.page + '/';
const targetPath = '/bm-en/' + args.target + '/';
await run(async () => {
  await pageCase('new', null);
  await pageCase('oldpage', path => path === pagePath);
  await pageCase('oldfetched', path => path === targetPath);
  await pageCase('oldtab', path => path === pagePath || path.startsWith('/site/'),
    async (p, st) => { st.on = false; await p.send('Fetch.disable'); });
  await searchCase('newsearch', null);
  await searchCase('oldsearch', path => path === '/bm-en/');
  await searchCase('oldtabsearch', path => path === '/bm-en/' || path.startsWith('/site/'));
  done(out);
});
