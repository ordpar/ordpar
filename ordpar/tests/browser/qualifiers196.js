// Site decisions 196: the summary gloss's qualifiers in normal weight, explanation entries plain
// and upright, mentions in italics — read in every place the gloss shows.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context, each place is opened
// and the gloss read piece by piece: each text node with the computed weight and style of the
// element it sits in and that element's tag. The articles: *borgerlig* (7049: three entries, the
// first and the second with a qualifier since 2026-12-09, the first and the last until then; *vel*,
// 67402, until 2026-11-29, when its gloss lost its qualifiers), *dugnad* (11113: a qualifier in its first entry, the word's one article),
// *alkekonge* (804: two variety labels), *a* (8: "particle used only in exclamations, before
// meg", an explanation entry with a mention; 7: an explanation entry), *blåruss* (6713: an
// explanation entry with a mention first, then a qualifier) and *rødruss* (49320, the same).
// - the article head: 7049, 11113, 804, 8, 7, 6713;
// - the list view's row of the article for "borgerlig", "dugnad", "alkekonge", "a", "blåruss";
// - the suggestions for "borgerlig", "dugnad", "alkekonge" and "blåruss" (every row's side; "a"
//   lists 8 under "+ 4 more");
// - the hover peek: *borgerlig* on *borgerlig moral* (118557), *alkekonge* on 31175 (a Norwegian-only page), *rødruss* on
//   6713 and *a* 7 on 104 (no page links to *a* 8);
// - the small article's header opened from the *borgerlig* link on 118557 (a computer only).
// With args.shots ({dir, prefix}) each place is also photographed (the peek shown by hovering it),
// and *bane* (4359) and *gå* (21740) in the head, the list view and the suggestions besides.
//
// args: { dark: bool, phone: bool, shots?: {dir, prefix} }
// Result: { base, dark, places: { <place>: [{ t, w, st, tag }] }, shots: [paths] }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 10000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

// the pieces of the first shown element `sel` finds (or, with `all`, every one), text nodes only
const PIECES = (sel, all) => `(() => {
  const out = [];
  const boxes = [...document.querySelectorAll(${JSON.stringify(sel)})];
  for (const box of ${all ? 'boxes' : 'boxes.slice(0, 1)'}) {
    const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const e = n.parentElement;
      if (!n.data.trim() || e.closest('.ordbok-homograph, .ordpar-visually-hidden, .sr-only, .ordpar-option-more')) continue;
      const cs = getComputedStyle(e);
      out.push({ t: n.data, w: cs.fontWeight, st: cs.fontStyle, tag: e.tagName.toLowerCase() });
    }
  }
  return out;
})()`;

const shots = [];
async function shot(p, sel, name) {
  if (!args.shots) return;
  const box = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null;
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

async function list(p, q, id) {
  await p.goto(base + '/bm-en/?q=' + encodeURIComponent(q), 500);
  const sel = `.ordpar-row-snippet[data-snip="${id}"]`;
  await until(p, `!!document.querySelector(${JSON.stringify(sel + ':not(.is-pending)')})`);
  await sleep(300);
  await shot(p, `.ordpar-row:has(${sel})`, 'list-' + id);
  return p.eval(PIECES(sel));
}

async function suggest(p, typed, name) {
  await p.goto(base + '/', 800);
  await until(p, `!!document.getElementById('ordpar-q') && document.getElementById('ordpar-q').getAttribute('role') === 'combobox'`);
  await p.eval(`(() => { const i = document.getElementById('ordpar-q'); i.focus(); i.click(); i.value = ${JSON.stringify(typed)};
    i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await until(p, `document.querySelectorAll('#ordpar-listbox > li:not(.ordpar-option-recent)').length > 0
    && !document.querySelector('#ordpar-listbox .is-pending')`);
  await sleep(900);
  await shot(p, '#ordpar-listbox', 'suggest-' + name);
  return p.eval(PIECES('#ordpar-listbox > li:not(.ordpar-option-recent) .ordpar-option-side', true));
}

async function peek(p, page, target, name) {
  await p.goto(base + '/bm-en/' + page + '/', 800);
  const sel = `a.ordbok-xword[href="/bm-en/${target}/"] + .ordbok-xpeek`;
  if (args.shots && !args.phone) {
    const at = await p.eval(`(() => { const a = document.querySelector('a.ordbok-xword[href="/bm-en/${target}/"]'); if (!a) return null;
      a.scrollIntoView({ block: 'center' }); const r = a.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
    if (at) {
      await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: at.x, y: at.y });
      await sleep(400);
      await shot(p, sel, 'peek-' + name);
    }
  }
  return p.eval(PIECES(sel));
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const places = {};
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  for (const id of [7049, 11113, 804, 8, 7, 6713]) {
    await p.goto(base + '/bm-en/' + id + '/', 600);
    places['head' + id] = await p.eval(PIECES('.ordbok-head .ordpar-gloss'));
    await shot(p, '.ordbok-head', 'head-' + id);
  }
  await p.eval(`localStorage.setItem('listview', 'on'); true`);
  places.list7049 = await list(p, 'borgerlig', 7049);
  places.list11113 = await list(p, 'dugnad', 11113);
  places.list804 = await list(p, 'alkekonge', 804);
  places.list8 = await list(p, 'a', 8);
  places.list6713 = await list(p, 'blåruss', 6713);
  await p.eval(`localStorage.removeItem('listview'); true`);
  places.suggest7049 = await suggest(p, 'borgerlig', 'borgerlig');
  places.suggest11113 = await suggest(p, 'dugnad', 'dugnad');
  places.suggest804 = await suggest(p, 'alkekonge', 'alkekonge');
  places.suggest6713 = await suggest(p, 'blåruss', 'blaruss');
  places.peek7049 = await peek(p, 118557, 7049, 'borgerlig');
  places.peek804 = await peek(p, 31175, 804, 'alkekonge');
  places.peek49320 = await peek(p, 6713, 49320, 'russ');
  places.peek7 = await peek(p, 104, 7, 'a7');
  if (!args.phone) {
    await p.goto(base + '/bm-en/118557/', 800);
    await p.eval(`(() => {
      const a = document.querySelector('a.ordbok-xword[href="/bm-en/7049/"]'); if (!a) return false;
      a.scrollIntoView({ block: 'center' });
      a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, button: 0 }));
      return true; })()`);
    await until(p, `!!document.querySelector('.ordpar-mopen .ordpar-fmini:not([aria-busy]) .mini-head .mini-gloss')`, 20000);
    await sleep(300);
    places.mini7049 = await p.eval(PIECES('.ordpar-mopen .mini-head .mini-gloss'));
    await shot(p, '.ordpar-mopen .mini-head', 'mini-borgerlig');
  }
  if (args.shots) {
    // photographs only: *bane* (4359) and *gå* (21740), each place but the peek
    for (const [w, id] of [['bane', 4359], ['gå', 21740]]) {
      await p.goto(base + '/bm-en/' + id + '/', 600);
      await shot(p, '.ordbok-head', 'head-' + id);
    }
    await p.eval(`localStorage.setItem('listview', 'on'); true`);
    await list(p, 'bane', 4359);
    await list(p, 'gå', 21740);
    await p.eval(`localStorage.removeItem('listview'); true`);
    await suggest(p, 'bane', 'bane');
    await suggest(p, 'gå', 'ga');
  }
  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, places, shots });
});
