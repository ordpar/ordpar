// Site decisions 224, 226 and 227 (2026-12-17) in a browser: the three new defaults, the fifth
// preset "Plain", and the one-time move of readers' stored old defaults.
//
// For one view (args.w x args.h, args.mobile a phone with touch; args.dark the saved theme dark), in
// a fresh context:
//   fresh     nothing stored: on hus (24627), the classes on <html> when the first level box is
//             parsed (the head script's, so nothing moves on load), the headword's level box shown,
//             each set-phrase section's translated blocks in the order drawn (their `data-level`);
//             the settings page: the three settings' choices in order and the one checked, the
//             presets' buttons in order, the one pressed, the "?" box's lines;
//   plain     Plain pressed on the settings page: the stored levels, phraseorder and audio, the
//             button pressed; then Default: the same three, Default pressed;
//   moved     the old defaults stored without the move's mark (nestminis second, levels off,
//             phraseorder alpha) with exeye on: hus loaded — what is stored after, the mark, the
//             classes on <html>, the level box shown, the eye's setting kept;
//   kept      then levels off stored again (the mark in place) and hus reloaded: off kept, no box;
//   nested    nothing stored (but the theme): on båt (8608) skip (52833)'s small article opened by a
//             real press, then slagskip (54202) pressed inside it: the boxes then (one, its headword
//             slagskip, the back line), as `nestminis` inplace does.
// With args.shots = {dir, prefix}: the presets' box, the "?" box's lines, hus's head and set
// phrases, the small article before and after the press inside it, hus after the move.
//
// args: { w, h, mobile, dark, shots }
import { writeFileSync, mkdirSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

const LEVELS = { A1: 1, A2: 2, B1: 3, B2: 4, C: 5 };

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(`!!(${expr})`)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

async function shot(p, name, selector, pad = 6) {
  if (!args.shots) return null;
  await p.frames();
  const rect = await p.eval(`(() => { const e = ${selector}; if (!e) return null;
    e.scrollIntoView({ block: 'start' }); window.scrollBy(0, -${pad + 4}); const r = e.getBoundingClientRect();
    return { x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }; })()`);
  if (!rect) return null;
  await p.frames();
  const scale = args.mobile ? 1 : 2;
  const clip = { x: Math.max(0, rect.x - pad), y: Math.max(0, rect.y - pad), width: rect.w + 2 * pad,
    height: Math.min(rect.h + 2 * pad, 2400), scale };
  const { data } = await p.send('Page.captureScreenshot', { format: 'png', clip, captureBeyondViewport: true });
  mkdirSync(args.shots.dir, { recursive: true });
  const file = `${args.shots.dir}/${args.shots.prefix}-${name}.png`;
  writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

async function windowShot(p, name) {
  if (!args.shots) return null;
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  mkdirSync(args.shots.dir, { recursive: true });
  const file = `${args.shots.dir}/${args.shots.prefix}-${name}.png`;
  writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

async function press(p, expr) {
  const at = await p.eval(`(() => { const b = ${expr}; if (!b) return null; b.scrollIntoView({ block: 'center' });
    const r = b.getClientRects()[0] || b.getBoundingClientRect(); return { x: r.left + Math.min(r.width / 2, 30), y: r.top + r.height / 2 }; })()`);
  if (!at) return false;
  if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
  await sleep(300);
  await p.frames();
  return true;
}

async function store(p, kv, clear = true) {
  await p.eval(`(() => { ${clear ? 'localStorage.clear();' : ''} localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')});
    const kv = ${JSON.stringify(kv)}; for (const k in kv) localStorage.setItem(k, kv[k]); return true; })()`);
}

const STORED = `(() => { const o = {}; for (const k of ['nestminis', 'levels', 'phraseorder', 'audio', 'exeye', 'ordpar-moved-226'])
  o[k] = localStorage.getItem(k); return o; })()`;
const CLS = `(() => { const c = document.documentElement.classList;
  return { levels: c.contains('ordpar-levels-on'), order: c.contains('ordpar-phraseorder-level') }; })()`;
// the article's state: the headword's box shown, each set-phrase section's translated blocks in the
// order drawn (by their place on the screen)
const ARTICLE = `(() => { const a = document.querySelector('main .ordpar-article'); if (!a) return null;
  const box = a.querySelector('.ordbok-head .ordpar-level');
  const secs = [...a.querySelectorAll('.ordpar-exprs')].map(s => [...s.querySelectorAll(':scope > .ordbok-expr')]
    .filter(b => b.getClientRects().length).map(b => ({ level: b.getAttribute('data-level'), top: b.getBoundingClientRect().top }))
    .sort((x, y) => x.top - y.top).map(b => b.level));
  return { box: !!box && box.getClientRects().length > 0, boxLevel: box ? box.getAttribute('data-level') : null, secs }; })()`;
const SETTINGS = `(() => { const out = {};
  for (const k of ['nestminis', 'levels', 'phraseorder']) {
    const f = document.querySelector('fieldset[data-setting="' + k + '"]');
    const rs = f ? [...f.querySelectorAll('input[type=radio]')] : [];
    out[k] = { values: rs.map(r => r.value), checked: rs.filter(r => r.checked).map(r => r.value) }; }
  const bs = [...document.querySelectorAll('button[data-preset]')];
  out.presets = bs.map(b => [b.getAttribute('data-preset'), b.textContent.trim()]);
  out.pressed = bs.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.getAttribute('data-preset'));
  return out; })()`;

const HELP = `window.H = {
  vis: a => !!a && a.getClientRects().length > 0,
  page(id) { return [...document.querySelectorAll('.ordbok-xref > a.ordbok-xword')]
    .filter(a => !a.closest('.ordbok-xmini') && (a.getAttribute('href') || '').indexOf('/bm-en/' + id + '/') === 0 && H.vis(a))[0] || null; },
  minis() { return [...document.querySelectorAll('.ordbok-xmini')].filter(m => m.getClientRects().length); },
  link(m, id) { return m ? [...m.querySelectorAll(':scope > .mini .ordbok-xref > a.ordbok-xword')]
    .filter(a => (a.getAttribute('href') || '').indexOf('/bm-en/' + id + '/') === 0 && H.vis(a))[0] || null : null; },
  boxes() { return H.minis().map(m => { const h = m.querySelector(':scope > .mini > .mini-head .mini-hw');
    return { nest: m.classList.contains('ordpar-mnest'), head: h ? h.textContent.replace(/\\s+/g, ' ').trim() : null,
      back: !!m.querySelector(':scope > .mini > .ordpar-mback'), busy: !!m.querySelector(':scope > .mini[aria-busy=true]') }; }); },
}; true`;

async function settle(p, n) {
  for (let t = 0; t < 80; t++) {
    const b = await p.eval(`H.boxes()`);
    if (b.length === n && !b.some(x => x.busy)) break;
    await sleep(100);
  }
  await sleep(400);
}

run(async () => {
  const res = { base, view: { w: args.w, mobile: !!args.mobile, dark: !!args.dark }, shots: {} };
  const p = await open({ w: args.w, h: args.h, mobile: !!args.mobile });
  await p.goto(base + '/about/', 300);
  await store(p, {});
  // the classes when the first level box is parsed (a watcher before the page's own scripts)
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => { window.__paint = null;
    new MutationObserver((ms, o) => { if (document.querySelector('.ordpar-level')) {
      const c = document.documentElement.classList;
      window.__paint = { levels: c.contains('ordpar-levels-on'), order: c.contains('ordpar-phraseorder-level') }; o.disconnect(); } })
      .observe(document, { childList: true, subtree: true }); })();` });

  // ---- fresh: nothing stored
  await p.goto(base + '/bm-en/24627/', 900);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome')`);
  await sleep(400);
  const f = res.fresh = {};
  f.paint = await p.eval('window.__paint');
  f.cls = await p.eval(CLS);
  f.article = await p.eval(ARTICLE);
  f.stored = await p.eval(STORED);
  res.shots.head = await shot(p, 'hus-head', `document.querySelector('main .ordpar-article .ordbok-head')`);
  res.shots.phrases = await shot(p, 'hus-setphrases', `document.querySelector('main .ordpar-article .ordpar-exprs')`);

  await p.goto(base + '/settings/', 700);
  await until(p, `document.querySelectorAll('button[data-preset]').length > 0 && document.querySelectorAll('fieldset[data-setting]').length > 5`);
  await sleep(300);
  f.settings = await p.eval(SETTINGS);
  res.shots.presets = await shot(p, 'settings-presets', `document.querySelector('#presets')`);
  await press(p, `document.querySelector('#presets .ordpar-hint-button')`);
  await sleep(200);
  f.hint = await p.eval(`(() => { const box = document.querySelector('#presets .ordpar-hint-box'); if (!box) return null;
    return [...box.querySelectorAll('.ordpar-hint-line')].filter(l => l.querySelector('strong'))
      .map(l => [l.querySelector('strong').textContent, l.textContent]); })()`);
  res.shots.hint = await shot(p, 'settings-presets-hint', `document.querySelector('#presets .ordpar-hint-box')`);
  await p.eval(`document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); true`);
  await sleep(150);

  // ---- Plain, then Default
  const pl = res.plain = {};
  pl.pressedOk = await press(p, `document.querySelector('button[data-preset="plain"]')`);
  pl.after = await p.eval(STORED);
  pl.settings = await p.eval(SETTINGS);
  res.shots.presetsPlain = await shot(p, 'settings-presets-plain-pressed', `document.querySelector('#presets')`);
  await press(p, `document.querySelector('button[data-preset="default"]')`);
  pl.thenDefault = await p.eval(STORED);
  pl.settingsDefault = await p.eval(SETTINGS);

  // ---- the one-time move
  await store(p, { nestminis: 'second', levels: 'off', phraseorder: 'alpha', exeye: 'on' });
  await p.goto(base + '/bm-en/24627/', 900);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome')`);
  await sleep(500);
  const m = res.moved = {};
  m.paint = await p.eval('window.__paint');
  m.stored = await p.eval(STORED);
  m.cls = await p.eval(CLS);
  m.article = await p.eval(ARTICLE);
  res.shots.moved = await shot(p, 'hus-after-move', `document.querySelector('main .ordpar-article .ordbok-head')`);
  // an old value chosen again afterwards (the mark stored): kept
  await p.eval(`localStorage.setItem('levels', 'off'); true`);
  await p.goto(base + '/bm-en/24627/', 900);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome')`);
  await sleep(400);
  res.kept = { stored: await p.eval(STORED), cls: await p.eval(CLS), article: await p.eval(ARTICLE) };

  // ---- a link inside a small article, nothing stored
  await store(p, {});
  await p.goto(base + '/bm-en/8608/', 900);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome')`);
  await p.eval(HELP);
  const n = res.nested = {};
  n.opened = await press(p, `H.page(52833)`);
  await settle(p, 1);
  n.first = await p.eval(`H.boxes()`);
  res.shots.miniBefore = await windowShot(p, 'mini-open');
  n.pressed = await press(p, `H.link(H.minis()[0], 54202)`);
  await sleep(300);
  await settle(p, (await p.eval(`H.boxes()`)).length);
  n.after = await p.eval(`H.boxes()`);
  res.shots.miniAfter = await windowShot(p, 'mini-link-pressed');

  await p.close();
  await done(res);
});
