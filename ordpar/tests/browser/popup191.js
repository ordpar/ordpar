// Site decisions 191 (Robin, 2026-11-18): THE COMPACT MODE for a pop-up, switched on by the address
// (`#popup=on`): no site header, no footer, no development note, and the headword's Norwegian-only
// button (`.ordpar-nbhw`) shown, from the first paint and for the whole visit (the tab or pop-up).
//
// For one viewport (args.mobile: a phone; else a computer), in a fresh context whose saved settings
// are `listview` = multi (site decisions 158: *hus*, also an inflected form of *huse*, then opens its
// article, whose headword carries the button; the default shows the list):
//   first    — `/bm-en/#popup=on&q=hus` opened: the search goes on to the word's page; the header,
//              the footer and the note not shown, `.ordpar-nbhw` shown; the class on <html> when
//              <body> is first made (before the first paint); `popup=on` gone from the address;
//   onward   — a cross-reference's address followed in the same tab (another article): the same three;
//   settings — `/settings/` opened in the same tab: its header and footer shown;
//   back     — an article again after Settings, in the same tab: compact again (the visit kept);
//   fresh    — the same word's page in a new tab of the same browser, no flag: the header and the
//              footer shown, no `.ordpar-nbhw` shown;
//   oldcss   — in that tab, the old Definer CSS line laid over the page (args.css): as before, the
//              header hidden and the button shown;
//   direct   — in that tab, the word's page opened as `/bm-en/hus/#popup=on`: compact, and the
//              address without the flag (`#` and nothing after it, or no fragment).
// A reading: { path, hash, href, cls, header, footer, devnote, nbhw, firstBody }, each element count
// the number SHOWN (laid out, not `display: none`).
//
// args: { mobile, word, css }
import { open, base, args, run, done, sleep, LONG_NAMES } from './cdp.js';

async function until(s, expr, ms = 12000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try { if (await s.eval(`!!(${expr})`)) return true; } catch (e) { /* navigating */ }
    await sleep(100);
  }
  return false;
}

/** A page-like handle on another target (a second tab), over the same connection. */
function tab(p, sessionId) {
  return {
    async eval(expr) {
      // the long class names defined on this tab's page too (`cdp.js` LONG_NAMES; site decisions 156)
      const r = await p.raw('Runtime.evaluate', { expression: (LONG_NAMES ? LONG_NAMES + ';\n' : '') + expr,
        awaitPromise: true, returnByValue: true }, sessionId);
      if (r.exceptionDetails) throw new Error(expr.slice(0, 100) + ' :: ' + JSON.stringify(r.exceptionDetails).slice(0, 500));
      return r.result.value;
    },
    send: (m, prm) => p.raw(m, prm, sessionId),
  };
}

const SHOWN = sel => `[...document.querySelectorAll(${JSON.stringify(sel)})].filter(e => e.getClientRects().length
  && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden').length`;
const READ = `({ path: location.pathname, hash: location.hash, href: location.href,
  cls: document.documentElement.className, firstBody: window.__firstBody || null,
  header: ${SHOWN('.ordpar-header')}, footer: ${SHOWN('.ordpar-footer')},
  devnote: ${SHOWN('.ordpar-devnote')}, nbhw: ${SHOWN('.ordpar-nbhw')} })`;
const ARTICLE = `document.readyState === 'complete' && document.querySelector('main .ordpar-article .ordbok-head')`;
const FIRST_BODY = `new MutationObserver(function (ms, o) { if (document.body) {
  window.__firstBody = document.documentElement.className; o.disconnect(); } })
  .observe(document, { childList: true, subtree: true });`;

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const R = {};
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source: FIRST_BODY });
  await p.goto(base + '/', 300);
  await p.eval(`localStorage.clear(); sessionStorage.clear(); localStorage.setItem('listview', 'multi'); true`);
  const word = base + '/bm-en/' + encodeURIComponent(args.word) + '/';

  // ---- first: the pop-up's address
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#popup=on&q=' + encodeURIComponent(args.word), 300);
  await until(p, `location.pathname !== '/bm-en/' && ${ARTICLE}`);
  await sleep(700);
  R.first = await p.eval(READ);

  // ---- onward: a cross-reference's article, followed in the same tab (a page load)
  const next = await p.eval(`(() => { const a = [...document.querySelectorAll('main a.ordbok-xword[href]')]
    .map(a => a.getAttribute('href')).find(h => /^\\/bm-en\\/\\d+\\/$/.test(h) && h !== location.pathname);
    return a || null; })()`);
  R.next = next;
  if (next) {
    const loaded = p.waitEvent('Page.loadEventFired');
    await p.eval(`location.assign(${JSON.stringify(next)}); true`);
    await loaded;
    await until(p, ARTICLE);
    await sleep(700);
    R.onward = await p.eval(READ);
  }

  // ---- settings in the same tab: the header shown (the visit never on /settings/)
  await p.goto(base + '/settings/', 300);
  await until(p, `document.querySelector('.ordpar-settings-popup')`, 8000);
  await sleep(300);
  R.settings = await p.eval(READ);

  // ---- back to an article in the same tab: compact again
  await p.goto(word, 300);
  await until(p, ARTICLE);
  await sleep(700);
  R.back = await p.eval(READ);

  // ---- a fresh tab in the same browser: no flag
  const { targetInfos } = await p.raw('Target.getTargets', {});
  const href = await p.eval('location.href');
  const me = targetInfos.find(t => t.type === 'page' && t.url === href);
  const { targetId } = await p.raw('Target.createTarget', { url: word, browserContextId: me && me.browserContextId });
  const { sessionId } = await p.raw('Target.attachToTarget', { targetId, flatten: true });
  const t2 = tab(p, sessionId);
  await t2.send('Page.enable', {}); await t2.send('Runtime.enable', {});
  await t2.send('Emulation.setDeviceMetricsOverride', { width: args.mobile ? 390 : 1280, height: args.mobile ? 844 : 900,
    deviceScaleFactor: args.mobile ? 3 : 1, mobile: !!args.mobile });
  await until(t2, ARTICLE);
  await sleep(700);
  R.fresh = await t2.eval(READ);

  // ---- the old setup: the CSS line laid over a page without the flag
  await t2.eval(`(() => { const s = document.createElement('style'); s.textContent = ${JSON.stringify(args.css)};
    document.head.appendChild(s); return true; })()`);
  await sleep(300);
  R.oldcss = await t2.eval(READ);

  // ---- direct: in that tab, the word's page itself opened with the flag (reloaded, so the head
  // script runs again): compact, and the flag gone from the address (no search to drop it)
  await t2.eval(`(() => { window.__old = 1; location.href = location.pathname + '#popup=on'; location.reload(); return true; })()`);
  await sleep(300);
  await until(t2, `!window.__old && ${ARTICLE}`);
  await sleep(700);
  R.direct = await t2.eval(READ);
  try { await p.raw('Target.closeTarget', { targetId }); } catch (e) { /* closed with the context */ }

  await done({ base, R });
});
