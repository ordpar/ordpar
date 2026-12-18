// Site decisions 156, the installed copies across the move (test_ordpar_browser_copies156.py): a copy
// installed from build A (its offline.js from before the move), the site moved to build B (the pack
// on the files Worker only), the copy opened again: does it update?
// args: { a, b } the two build ids. `base` is https://ordpar.no (the test's own server).
import { open, base, args, run, done, sleep } from './cdp.js';

const REC = `JSON.parse(localStorage.getItem('offline-update') || 'null')`;

async function until(p, expr, ms = 20000) {
  for (let t = 0; t < ms; t += 200) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* navigating */ }
    await sleep(200);
  }
  return false;
}

run(async () => {
  const p = await open();
  const out = { a: {}, b: {} };
  // ---- A: the site before the move; the copy downloaded
  await p.goto(base + '/', 500);
  if (!await until(p, '!!window.ordparOffline')) throw new Error('offline.js did not load');
  out.a.error = await p.eval(`ordparOffline.download().then(() => ordparOffline.lastError())`);
  out.a.current = await p.eval(`ordparOffline.current().then(m => m && m.build)`);
  await p.goto(base + '/', 500);
  out.a.controlled = await p.eval('!!navigator.serviceWorker.controller');
  out.a.title = await p.eval('document.title');
  // the copy's last check an hour ago: the first opening after the move checks
  await p.eval(`(() => { const r = JSON.parse(localStorage.getItem('offline-update') || '{}');
    r.checked = new Date(Date.now() - 3600e3).toISOString();
    localStorage.setItem('offline-update', JSON.stringify(r)); })()`);
  // ---- the move: the server switches to B
  await p.eval(`fetch('/__switch', { cache: 'no-store' }).then(r => r.status)`);
  // ---- B: the copy opened again, online
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source:
    "navigator.serviceWorker && navigator.serviceWorker.addEventListener('controllerchange', function () { window.__cc = performance.now(); });" });
  const t0 = Date.now();
  await p.goto(base + '/', 100);
  out.b.first_title = await p.eval('document.title');
  let rec = null;
  for (let i = 0; i < 240; i++) {
    rec = await p.eval(REC);
    if (rec && rec.result && rec.checked && Date.parse(rec.checked) >= t0 - 1000) break;
    await sleep(250);
  }
  out.b.first = { ms: Date.now() - t0, upd: rec || {} };
  out.b.controllerchange_ms = await p.eval('window.__cc == null ? null : Math.round(window.__cc)');
  out.b.result = rec && rec.result;
  if (out.b.result !== 'updated') {
    // the next check (15 minutes later, or at the next return to the screen), run once the new
    // worker is in charge (it took over after the first check)
    await until(p, 'window.__cc != null', 30000);
    out.b.controllerchange_ms = await p.eval('window.__cc == null ? null : Math.round(window.__cc)');
    out.b.second = await p.eval(`ordparOffline.checkUpdate(true)`);
    out.b.result = out.b.second;
    out.b.second_record = await p.eval(REC);
  }
  out.b.current = await p.eval(`ordparOffline.current().then(m => m && m.build)`);
  await p.goto(base + '/', 500);
  out.b.title = await p.eval('document.title');
  await done(out);
});
