// Site decisions 209 (Robin, 2026-12-07): inflected forms in the Norwegian search's suggestions.
//
// For one viewport (args.phone) and theme (args.dark): each of args.typed typed into the box on the
// search page, the dropdown read as drawn — every option and label in order (its word, its side's
// text, form row or not, its word's colour, the headwords' colours and weights on the right, the
// " · " between them, its data-q), the "Inflected forms" and "Norwegian only" labels and where the
// rules are; then the first form row of args.pick pressed (what the box searches, History and Recent
// after it); then the similar words after a miss (args.miss, whose row args.missForm is an inflected
// form): its headwords' colour and weight; with args.nbrows, the dropdown again under Norwegian only
// with the rows on Norwegian definitions. With args.shots = {dir, tag}, a PNG of each dropdown
// (scrolled to the inflected forms' group where form rows are at the bottom).
//
// Result: { base, phone, dark, accent, text, typed: {t: {items: [...], scroll}}, picked, recent,
//           history, similar, nbrows, shots }
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

const COLOUR = v => `(() => { const s = document.createElement('span'); s.style.color = ${JSON.stringify(v)};
  document.body.appendChild(s); const c = getComputedStyle(s).color; s.remove(); return c; })()`;

async function shot(p, name, selector, end) {
  if (!args.shots) return null;
  // where form rows are at the bottom: the list scrolled to bring their group to its top
  if (end) { await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
    const g = e && e.querySelector('.ordpar-option-forms');
    if (e && g) e.scrollTop += g.getBoundingClientRect().top - e.getBoundingClientRect().top - 4; return true; })()`); }
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + name + '-' + args.shots.tag + '.png';
  await Bun.write(file, Buffer.from(data, 'base64'));
  if (end) { await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (e) e.scrollTop = 0; return true; })()`); }
  return file;
}

// a form side's pieces: the text, then each headword's text, colour, weight; the separators
const READ = `(() => {
  const lb = document.getElementById('ordpar-listbox');
  const items = [];
  const walk = (node, group) => {
    Array.from(node.children).forEach(c => {
      if (c.classList.contains('ordpar-option-section')) {
        const lab = c.querySelector(':scope > .ordpar-option-label');
        items.push({ kind: 'label', text: lab ? lab.textContent : '', group: c.classList.contains('ordpar-option-forms') ? 'forms' : 'nb',
          ruleAbove: !!c.querySelector(':scope > .ordpar-option-sep'),
          visible: !!lab && lab.getBoundingClientRect().width > 2 && lab.getBoundingClientRect().height > 2 });
        const sub = c.querySelector(':scope > .ordpar-option-sublist');
        if (sub) walk(sub, c.classList.contains('ordpar-option-forms') ? 'forms' : 'nb');
        return;
      }
      if (c.classList.contains('ordpar-option-sep')) { items.push({ kind: 'rule' }); return; }
      if (!c.classList.contains('ordpar-option')) return;
      const w = c.querySelector('.ordpar-option-word');
      const side = c.querySelector('.ordpar-option-side');
      const heads = Array.from(c.querySelectorAll('.ordpar-option-formhead')).map(h => ({ w: h.textContent,
        colour: getComputedStyle(h).color, weight: getComputedStyle(h).fontWeight, lang: h.getAttribute('lang') }));
      const seps = Array.from(c.querySelectorAll('.ordpar-option-formline .ordpar-gsep')).map(s => s.textContent);
      const formof = c.querySelector('.ordpar-option-formof');
      items.push({ kind: 'option', group, word: w ? w.textContent : '', side: side ? side.textContent : '',
        form: c.classList.contains('ordpar-option-form'), q: c.getAttribute('data-q'), role: c.getAttribute('role'),
        colour: w ? getComputedStyle(w).color : '', weight: w ? getComputedStyle(w).fontWeight : '',
        pos: !!c.querySelector('.ordpar-pos'), heads, seps,
        formofColour: formof ? getComputedStyle(formof).color : '' });
    });
  };
  walk(lb, '');
  const popup = lb.closest('.ordpar-popup') || lb.parentNode;
  return { items, scroll: document.documentElement.scrollWidth <= innerWidth + 1,
    open: !!popup && !popup.hidden };
})()`;

async function typeIn(p, t) {
  await p.eval(`(() => { const i = document.getElementById('ordpar-q'); i.focus(); i.value = '';
    i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await sleep(150);
  await p.eval(`(() => { const i = document.getElementById('ordpar-q'); i.focus(); i.value = ${JSON.stringify(t)};
    i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  const stem = t.trim().toLowerCase().slice(0, 2);
  await until(p, `(() => { const w = document.querySelector('#ordpar-listbox .ordpar-option .ordpar-option-word');
    return !!w && w.textContent.toLowerCase().startsWith(${JSON.stringify(stem)}) && !document.querySelector('#ordpar-listbox .is-pending')
      && !document.querySelector('#ordpar-listbox .ordpar-option-recent'); })()`);
  await sleep(500);
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  await p.goto(base + '/bm-en/', 600);
  const out = { base, phone: !!args.phone, dark: !!args.dark, typed: {}, shots: [] };
  out.accent = await p.eval(COLOUR('var(--ordpar-accent)'));
  out.text = await p.eval(COLOUR('var(--ordpar-text)'));
  out.muted = await p.eval(COLOUR('var(--ordpar-muted)'));

  for (const t of args.typed) {
    await typeIn(p, t);
    out.typed[t] = await p.eval(READ);
    const bottom = out.typed[t].items.some(x => x.kind === 'option' && x.group === 'forms');
    out.shots.push(await shot(p, 'suggestforms209-' + t.trim(), '.ordpar-popup', bottom));
  }

  // a form row pressed: the box searches the form; History and Recent keep it
  await typeIn(p, args.pick);
  const at = await p.eval(`(() => { const li = document.querySelector('#ordpar-listbox .ordpar-option.ordpar-option-form');
    if (!li) return null; const r = li.getBoundingClientRect(); return { x: r.left + 20, y: r.top + r.height / 2, q: li.getAttribute('data-q') }; })()`);
  if (at) {
    if (args.phone) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
    await until(p, `JSON.parse(localStorage.getItem('history') || '[]').some(e => e.q === ${JSON.stringify(at.q)})`, 8000);
    await until(p, `!!document.querySelector('[data-ordpar-results] .ordpar-inflected')`, 8000);
  }
  out.picked = await p.eval(`({ q: ${JSON.stringify(at && at.q)}, box: (document.getElementById('ordpar-q') || {}).value,
    inflected: Array.from(document.querySelectorAll('[data-ordpar-results] .ordpar-inflected .ordpar-section-title')).map(h => h.textContent),
    history: JSON.parse(localStorage.getItem('history') || '[]') })`);
  await p.goto(base + '/bm-en/', 600);
  await p.eval(`(() => { const i = document.getElementById('ordpar-q'); i.value = ''; i.focus(); i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await until(p, `document.querySelectorAll('#ordpar-listbox .ordpar-option-recent').length > 0 && !document.querySelector('#ordpar-listbox .is-pending')`);
  await sleep(400);
  out.recent = await p.eval(READ);
  await p.goto(base + '/history/', 700);
  await until(p, `document.querySelectorAll('main a.ordpar-history-link').length > 0 && !document.querySelector('main .is-pending')`);
  await sleep(300);
  out.history = await p.eval(`Array.from(document.querySelectorAll('main a.ordpar-history-link')).map(a => {
    const w = a.querySelector('.ordpar-option-word'); const h = a.querySelector('.ordpar-option-formhead');
    return { word: w ? w.textContent : '', side: (a.querySelector('.ordpar-option-side') || {}).textContent || '',
      colour: w ? getComputedStyle(w).color : '', head: h ? h.textContent : '', headColour: h ? getComputedStyle(h).color : '',
      headWeight: h ? getComputedStyle(h).fontWeight : '' }; })`);

  // the similar words after a miss: the form row's headwords in the one style
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#q=' + encodeURIComponent(args.miss), 600);
  await until(p, `(() => { const ul = document.querySelector('[data-ordpar-results] .ordpar-similar-list');
    return !!ul && ul.children.length > 0 && !ul.querySelector('.is-pending'); })()`);
  await sleep(400);
  out.similar = await p.eval(`Array.from(document.querySelectorAll('[data-ordpar-results] .ordpar-similar-list a.ordpar-similar-form')).map(a => {
    const w = a.querySelector('.ordpar-option-word');
    return { word: w ? w.textContent : '', side: (a.querySelector('.ordpar-option-side') || {}).textContent || '',
      colour: w ? getComputedStyle(w).color : '',
      heads: Array.from(a.querySelectorAll('.ordpar-option-formhead')).map(h => ({ w: h.textContent,
        colour: getComputedStyle(h).color, weight: getComputedStyle(h).fontWeight })),
      seps: Array.from(a.querySelectorAll('.ordpar-gsep')).map(s => s.textContent) }; })`);
  out.shots.push(await shot(p, 'suggestforms209-similar-' + args.miss, '[data-ordpar-results]', false));

  // Norwegian only, the rows on Norwegian definitions: the form rows unchanged
  if (args.nbrows) {
    await p.eval(`localStorage.setItem('nbonly', 'on'); localStorage.setItem('nbrows', 'nbdef'); true`);
    await p.goto(base + '/bm-en/', 600);
    await typeIn(p, args.nbrows);
    out.nbrows = await p.eval(READ);
  }
  await done(out);
});
