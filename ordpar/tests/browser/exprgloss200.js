// Site decisions 200: a fixed expression's summary gloss shows nowhere on the site; it shows what
// a fixed expression with no gloss shows.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context:
// - the article page of each id in args.pages: how many gloss lines its head has, the text and
//   weight of each, its first Eng. phrase box, the page's own `data-snip` and `data-drop`;
// - the list view's row for each [query, id] in args.rows: its snippet's text, the weight of its
//   first text node, and whether it carries the gloss's class (`ordpar-sgloss`);
// - the suggestions for each typed text in args.suggest: the first option's side text and the
//   weight of its first text node.
// With args.shots ({dir, prefix, id}) the article page of `id` is photographed (its card).
//
// args: { dark, phone, pages: [id], rows: [[q, id]], suggest: [typed], shots?: {dir, prefix, id} }
// Result: { base, dark, pages: {id: {...}}, rows: {id: {...}}, suggest: {typed: {...}}, shots }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 10000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

// the visible text of `sel`'s first element and the weight of its first text node
const READ = (sel) => `(() => {
  const box = document.querySelector(${JSON.stringify(sel)});
  if (!box) return null;
  const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
  let weight = null;
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    if (!n.data.trim() || n.parentElement.closest('.ordpar-visually-hidden, .sr-only')) continue;
    weight = getComputedStyle(n.parentElement).fontWeight; break;
  }
  return { text: box.textContent.replace(/\\s+/g, ' ').trim(), weight, cls: box.className };
})()`;

const shots = [];

async function page(p, id) {
  await p.goto(base + '/bm-en/' + id + '/', 700);
  const got = await p.eval(`(() => {
    const lines = [...document.querySelectorAll('.ordbok-head .ordpar-gloss')];
    const box = document.querySelector('.ordbok-idiom-eng');
    const root = document.documentElement;
    return { glossLines: lines.length,
      glosses: lines.map(e => ({ text: e.textContent.trim(), weight: getComputedStyle(e).fontWeight,
        shown: e.getBoundingClientRect().height > 0 })),
      phrase: box ? box.textContent.trim() : null,
      snip: root.getAttribute('data-snip'), drop: root.getAttribute('data-drop'),
      head: (document.querySelector('.ordbok-head') || {}).textContent || '' };
  })()`);
  if (args.shots && args.shots.id === id) {
    await p.eval('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))');
    const box = await p.eval(`(() => { const e = document.querySelector('.ordpar-card'); if (!e) return null;
      const r = e.getBoundingClientRect();
      return { x: Math.max(0, r.left - 8), y: Math.max(0, r.top + scrollY - 8), w: Math.min(r.width + 16, innerWidth), h: Math.min(r.height + 16, 900) }; })()`);
    if (box) {
      const { data } = await p.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
        clip: { x: box.x, y: box.y, width: box.w, height: box.h, scale: 1 } });
      const file = args.shots.dir + '/' + args.shots.prefix + '-' + id + '.png';
      writeFileSync(file, Buffer.from(data, 'base64'));
      shots.push(file);
    }
  }
  return got;
}

async function row(p, q, id) {
  await p.goto(base + '/bm-en/?q=' + encodeURIComponent(q), 500);
  const sel = `.ordpar-row-snippet[data-snip="${id}"]`;
  await until(p, `!!document.querySelector(${JSON.stringify(sel + ':not(.is-pending)')})`);
  await sleep(300);
  return p.eval(READ(sel));
}

async function suggest(p, typed) {
  await p.goto(base + '/', 800);
  await until(p, `!!document.getElementById('ordpar-q') && document.getElementById('ordpar-q').getAttribute('role') === 'combobox'`);
  await p.eval(`(() => { const i = document.getElementById('ordpar-q'); i.focus(); i.click(); i.value = ${JSON.stringify(typed)};
    i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await until(p, `document.querySelectorAll('#ordpar-listbox > li:not(.ordpar-option-recent)').length > 0
    && !document.querySelector('#ordpar-listbox .is-pending')`);
  await sleep(900);
  const side = await p.eval(READ('#ordpar-listbox > li:not(.ordpar-option-recent) .ordpar-option-side'));
  const word = await p.eval(`(() => { const li = document.querySelector('#ordpar-listbox > li:not(.ordpar-option-recent)');
    return li ? li.textContent.replace(/\\s+/g, ' ').trim() : null; })()`);
  return Object.assign({ option: word }, side || {});
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  const pages = {}, rows = {}, sugg = {};
  for (const id of args.pages || []) pages[id] = await page(p, id);
  await p.eval(`localStorage.setItem('listview', 'on'); true`);
  for (const [q, id] of args.rows || []) rows[id] = await row(p, q, id);
  await p.eval(`localStorage.removeItem('listview'); true`);
  for (const typed of args.suggest || []) sugg[typed] = await suggest(p, typed);
  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, pages, rows, suggest: sugg, shots });
});
