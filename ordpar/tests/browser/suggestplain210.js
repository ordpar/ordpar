// Site decisions 210 (Robin, 2026-12-07): the suggestions a plain list, and a Norwegian-only exact
// match with its Norwegian definition.
//
// For one viewport (args.phone) and theme (args.dark): each of args.typed typed into the box on the
// search page, the dropdown read as drawn — every option (its word, its word's colour, its side's
// text, whether the side holds the "Norwegian only" tag), every group (its name as its
// `aria-labelledby` gives it, whether that label is seen: its box), every rule (`.ordpar-option-sep`
// or any element inside the list with a top border and no bottom one); then, on args.keys, the arrow keys pressed
// down the whole list, each `aria-activedescendant` recorded with whether it names an option; then
// the similar words after args.miss, the form row's word colour. With args.shots = {dir, tag}, a PNG
// of each dropdown (scrolled to its inflected forms where there are some at the bottom) and of the
// similar words.
//
// Result: { base, phone, dark, accent, text, typed: {t: {options, groups, rules, open}}, keys, similar, shots }
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

const COLOUR = v => `(() => { const s = document.createElement('span'); s.style.color = ${JSON.stringify(v)};
  document.body.appendChild(s); const c = getComputedStyle(s).color; s.remove(); return c; })()`;

async function shot(p, name, scrollForms) {
  if (!args.shots) return null;
  if (scrollForms) {
    await p.eval(`(() => { const e = document.querySelector('.ordpar-popup');
      const g = e && e.querySelector('.ordpar-option-forms');
      if (e && g) e.scrollTop += g.getBoundingClientRect().top - e.getBoundingClientRect().top - 40; return true; })()`);
  }
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + name + '-' + args.shots.tag + '.png';
  await Bun.write(file, Buffer.from(data, 'base64'));
  return file;
}

const READ = `(() => {
  const lb = document.getElementById('ordpar-listbox');
  const popup = lb.closest('.ordpar-popup') || lb.parentNode;
  const options = Array.from(lb.querySelectorAll('.ordpar-option')).map(li => {
    const w = li.querySelector('.ordpar-option-word'), side = li.querySelector('.ordpar-option-side');
    return { word: w ? w.textContent : '', colour: w ? getComputedStyle(w).color : '',
      side: side ? side.textContent : '', tag: !!(side && side.querySelector('.ordpar-tag')),
      nb: !!(side && side.querySelector('.ordpar-option-nb')), form: li.classList.contains('ordpar-option-form'),
      id: li.id, h: Math.round(li.getBoundingClientRect().height) };
  });
  const groups = Array.from(lb.querySelectorAll('[role="group"]')).map(g => {
    const id = g.getAttribute('aria-labelledby'), lab = id ? document.getElementById(id) : null;
    const r = lab ? lab.getBoundingClientRect() : null;
    return { name: lab ? lab.textContent : '', seen: !!r && r.width > 2 && r.height > 2,
      forms: g.classList.contains('ordpar-option-forms'), options: g.querySelectorAll('.ordpar-option').length };
  });
  // a rule: the old separator, or any element drawing a line above it alone (not a box such as the tag)
  const rules = Array.from(lb.querySelectorAll('*')).filter(e => { const cs = getComputedStyle(e);
    return e.classList.contains('ordpar-option-sep') || (parseFloat(cs.borderTopWidth) > 0 && cs.borderTopStyle !== 'none'
      && !(parseFloat(cs.borderBottomWidth) > 0 && cs.borderBottomStyle !== 'none')); }).length;
  return { options, groups, rules, open: !!popup && !popup.hidden };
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
  await sleep(600);
}

async function key(p, k) {
  const code = { ArrowDown: 40, ArrowUp: 38 }[k];
  await p.send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code: k, windowsVirtualKeyCode: code });
  await p.send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code: k, windowsVirtualKeyCode: code });
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  await p.goto(base + '/bm-en/', 600);
  const out = { base, phone: !!args.phone, dark: !!args.dark, typed: {}, shots: [] };
  out.accent = await p.eval(COLOUR('var(--ordpar-accent)'));
  out.text = await p.eval(COLOUR('var(--ordpar-text)'));

  for (const t of args.typed) {
    await typeIn(p, t);
    out.typed[t] = await p.eval(READ);
    if ((args.shoot || []).includes(t)) {
      out.shots.push(await shot(p, 'suggestplain210-' + t.trim(), out.typed[t].groups.some(g => g.forms)));
    }
  }

  // the arrow keys down the whole list: every step an option
  if (args.keys) {
    await typeIn(p, args.keys);
    const n = await p.eval(`document.querySelectorAll('#ordpar-listbox .ordpar-option').length`);
    out.keys = { n, steps: [] };
    for (let i = 0; i < n; i++) {
      await key(p, 'ArrowDown');
      await sleep(40);
      out.keys.steps.push(await p.eval(`(() => { const id = document.getElementById('ordpar-q').getAttribute('aria-activedescendant');
        const e = id ? document.getElementById(id) : null; return { id, option: !!e && e.classList.contains('ordpar-option') && e.getAttribute('role') === 'option' }; })()`));
    }
  }

  // the similar words after a miss: the form row's word in the text colour
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#q=' + encodeURIComponent(args.miss), 600);
  await until(p, `(() => { const ul = document.querySelector('[data-ordpar-results] .ordpar-similar-list');
    return !!ul && ul.children.length > 0 && !ul.querySelector('.is-pending'); })()`);
  await sleep(400);
  out.similar = await p.eval(`Array.from(document.querySelectorAll('[data-ordpar-results] .ordpar-similar-list a.ordpar-similar-form')).map(a => {
    const w = a.querySelector('.ordpar-option-word'), h = a.querySelector('.ordpar-option-formhead');
    return { word: w ? w.textContent : '', colour: w ? getComputedStyle(w).color : '',
      head: h ? h.textContent : '', headColour: h ? getComputedStyle(h).color : '' }; })`);
  out.shots.push(await shot(p, 'suggestplain210-similar-' + args.miss, false));
  await done(out);
});
