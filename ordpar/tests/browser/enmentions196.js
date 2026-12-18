// Site decisions 196 in the English search's result rows: a Norwegian word a summary gloss names
// is drawn in italics, `lang="nb"`, and the matched equivalent stays bold.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context: the address
// `/bm-en/#en=<args.q>` is opened (a search that finds two or more articles, so the list of rows),
// and the snippet line of the row for article args.id is read piece by piece: each text node with
// the computed weight and style of the element it sits in, that element's tag, the nearest
// `lang`, and whether it sits in a matched equivalent (`ordpar-en-hit`).
// With args.shots ({dir, prefix}) the row is photographed.
//
// args: { q, id, dark: bool, phone: bool, shots?: {dir, prefix} }
// Result: { base, dark, rows: n, found: bool, pieces: [{ t, w, st, tag, lang, hit }], shots: [paths] }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

const SETTLED = `(() => { const R = document.querySelector('[data-ordpar-results]');
  if (!R || R.querySelector('[aria-busy="true"]')) return false;
  if (!(R.querySelector('.ordpar-hits') || R.querySelector('.ordpar-miss'))) return false;
  return !R.querySelector('.is-pending'); })()`;

const SEL = `.ordpar-rows-en .ordpar-row-snippet[data-snip="${args.id}"]`;

const PIECES = `(() => {
  const s = document.querySelector(${JSON.stringify(SEL)});
  const out = [];
  if (!s) return out;
  const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const e = n.parentElement;
    if (!n.data.trim()) continue;
    const cs = getComputedStyle(e);
    out.push({ t: n.data, w: cs.fontWeight, st: cs.fontStyle, tag: e.tagName.toLowerCase(),
      lang: (e.closest('[lang]') || { getAttribute: () => '' }).getAttribute('lang'),
      hit: !!e.closest('.ordpar-en-hit') });
  }
  return out;
})()`;

const shots = [];
async function shot(p, sel, name) {
  if (!args.shots) return;
  const box = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null;
    e.scrollIntoView({ block: 'center' });
    const r = e.getBoundingClientRect(); if (!r.width) return null;
    return { x: Math.max(0, r.left - 10), y: Math.max(0, r.top + scrollY - 10), w: Math.min(r.width + 20, innerWidth), h: Math.min(r.height + 20, 600) }; })()`);
  if (!box) return;
  await p.eval('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))');
  const { data } = await p.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
    clip: { x: box.x, y: box.y, width: box.w, height: box.h, scale: 1 } });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  shots.push(file);
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#en=' + encodeURIComponent(args.q), 700);
  await until(p, SETTLED);
  await until(p, `!!document.querySelector(${JSON.stringify(SEL)})`, 5000);
  await sleep(400);
  const rows = await p.eval(`document.querySelectorAll('[data-ordpar-results] .ordpar-rows-en .ordpar-row').length`);
  const found = await p.eval(`!!document.querySelector(${JSON.stringify(SEL)})`);
  const pieces = await p.eval(PIECES);
  await shot(p, `.ordpar-rows-en .ordpar-row:has(.ordpar-row-snippet[data-snip="${args.id}"])`, 'row-' + args.id);
  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, rows, found, pieces, shots });
});
