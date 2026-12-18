// Site decisions 200, its follow-up: the English search finds a fixed expression by its English
// set phrase, and its row shows the set phrases as its units, the matched one bold.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context, for each search in
// args.searches ([q, id]): the address `/bm-en/#en=<q>` is opened, and read back are the number of
// results, the ids of the rows shown (a search with two or more results draws a row each) or of
// the article shown in full (a search with one), and, for the row of `id`, its snippet line piece
// by piece: each text node with the computed weight and style of the element it sits in, the
// nearest `lang`, and whether it sits in a matched equivalent (`ordpar-en-hit`).
// With args.shots ({dir, prefix}) the results of each search are photographed.
//
// args: { dark, phone, searches: [[q, id]], shots?: {dir, prefix} }
// Result: { base, dark, found: {q: {count, rows: [id], full: [id], text, pieces: [...]}}, shots }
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

const READ = (id) => `(() => {
  const R = document.querySelector('[data-ordpar-results]');
  const rows = [...R.querySelectorAll('.ordpar-rows-en .ordpar-row-snippet[data-snip]')].map(e => +e.getAttribute('data-snip'));
  const full = [...R.querySelectorAll('article.ordpar-result[data-id]')].map(e => +e.getAttribute('data-id'));
  const s = R.querySelector('.ordpar-rows-en .ordpar-row-snippet[data-snip="${id}"]');
  const pieces = [];
  if (s) {
    const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const e = n.parentElement;
      if (!n.data.trim()) continue;
      const cs = getComputedStyle(e);
      pieces.push({ t: n.data, w: cs.fontWeight, st: cs.fontStyle,
        lang: (e.closest('[lang]') || { getAttribute: () => '' }).getAttribute('lang'),
        hit: !!e.closest('.ordpar-en-hit') });
    }
  }
  const head = R.querySelector('.ordpar-hits h2, .ordpar-hits .ordpar-section-title');
  return { rows, full, heading: head ? head.textContent.replace(/\\s+/g, ' ').trim() : null,
    text: s ? s.textContent.replace(/\\s+/g, ' ').trim() : null, pieces };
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
  const found = {};
  for (let i = 0; i < args.searches.length; i++) {
    const [q, id] = args.searches[i];
    await p.goto('about:blank', 50);
    await p.goto(base + '/bm-en/#en=' + encodeURIComponent(q), 700);
    await until(p, SETTLED);
    await until(p, `!!document.querySelector('.ordpar-rows-en .ordpar-row-snippet[data-snip="${id}"]')`, 4000);
    await sleep(400);
    found[q] = await p.eval(READ(id));
    await shot(p, '[data-ordpar-results] .ordpar-hits', q.replace(/[^a-z]+/g, '-'));
  }
  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, found, shots });
});
