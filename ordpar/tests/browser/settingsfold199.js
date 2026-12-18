// Site decisions 199: Article's six groups on the Settings page folded under their headings, closed
// when the page opens, an address inside a group opening it, and the presets and a redraw leaving
// the folds as the reader left them.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context:
//   load      /settings/ loaded: the sections (id, open as a plain section, inside a fold or not),
//             every <details> on the page (class, data-fold, open, the id of its summary's heading),
//             the six group headings' ids and how often each occurs, whether anything of ours hides
//             a closed fold's body (a computed display:none or visibility:hidden on a field not
//             hidden by its own setting);
//   toggle    a group's summary pressed (a tap on a phone, a click on a computer) once and again;
//   address   /settings/#<id> loaded afresh for #article-mini-title, #ordpar-audiospeed-legend,
//             #article and #data: which folds are open, where the target sits in the viewport;
//   hash      on /settings/, the address changed in place to #article-xref-title (a `hashchange`);
//   same      on /settings/#article-mini-title with that group closed again, a click on a link to
//             the address already in the bar (added by the test): whether it opened again;
//   preset    on a fresh /settings/, Inflection opened by its summary, then Concise pressed: the
//             stored Article settings, whether the radios inside the closed folds follow, the folds
//             before and after; then a redraw of the page (the interface language set again, which
//             draws the page anew): whether the fold is a new element and still open.
// With args.shots ({dir, prefix}) the viewport is photographed on load, after #article (the groups closed)
// and after #article-mini-title.
// args: { dark: bool, phone: bool, shots?: {dir, prefix} }
// Result: { base, dark, phone, cases, shots }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 10000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

const DRAWN = `!!document.querySelector('.ordpar-settings-page > section#data')`;

// the folds and, for `id`, where it sits
const STATE = (id) => `(() => {
  const folds = [...document.querySelectorAll('details')].map(d => {
    const s = d.querySelector(':scope > summary');
    const h = s ? s.querySelector('h2, h3') : null;
    return { cls: d.className, fold: d.getAttribute('data-fold'), open: d.open, head: h ? h.id : null,
      headTag: h ? h.tagName : null, inSub: !!(d.parentElement && d.parentElement.classList.contains('ordpar-settings-sub')),
      section: d.closest('section') ? d.closest('section').id : null };
  });
  const el = ${JSON.stringify(id || '')} ? document.getElementById(${JSON.stringify(id || '')}) : null;
  const r = el ? el.getBoundingClientRect() : null;
  return { url: location.pathname + location.hash, folds, open: folds.filter(f => f.open).map(f => f.fold),
    top: r ? Math.round(r.top) : null, bottom: r ? Math.round(r.bottom) : null, vh: innerHeight,
    scrollY: Math.round(scrollY), shown: el ? el.getClientRects().length > 0 && (el.checkVisibility ? el.checkVisibility() : true) : null };
})()`;

// LOAD's `stored`: what the page stored, but the one-time move's mark of site decisions 224/226
// (shell.js moveOldDefaults), which any page's first load writes, folds or none
const LOAD = `(() => {
  const secs = [...document.querySelectorAll('.ordpar-settings-page > section.ordpar-settings-section')].map(s => ({
    id: s.id, inFold: !!s.closest('details'), h2: !!s.querySelector(':scope > h2'),
    shown: s.getClientRects().length > 0 }));
  const subs = ['nbonly', 'language', 'inflection', 'xref', 'mini', 'audio'];
  const ids = Object.fromEntries(subs.map(k => [k, document.querySelectorAll('[id="article-' + k + '-title"]').length]));
  // what of ours would hide a closed fold's body: a computed display:none / visibility:hidden on a
  // field whose own setting does not hide it, or a body child with the hidden attribute besides
  const hiders = [];
  document.querySelectorAll('details.ordpar-settings-subfold').forEach(d => {
    [...d.children].filter(c => c.tagName !== 'SUMMARY' && !c.hidden).forEach(c => {
      const cs = getComputedStyle(c);
      if (cs.display === 'none' || cs.visibility === 'hidden' || cs.contentVisibility === 'hidden') {
        hiders.push(d.getAttribute('data-fold') + ': ' + (c.id || c.className || c.tagName));
      }
    });
  });
  const firstFold = document.querySelector('details.ordpar-settings-subfold');
  return { secs, ids, hiders, subFolds: document.querySelectorAll('details.ordpar-settings-subfold').length,
    summaryHtml: firstFold ? firstFold.querySelector(':scope > summary').innerHTML : null,
    fieldsInFolds: document.querySelectorAll('details.ordpar-settings-subfold fieldset[data-setting]').length,
    articleFieldsOutside: [...document.querySelectorAll('#article fieldset[data-setting]')].filter(f => !f.closest('details')).length,
    stored: Object.keys(localStorage).filter(k => k !== 'ordpar-moved-226').sort() };
})()`;

const shots = [];
async function shot(p, name) {
  if (!args.shots) return;
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  shots.push(file);
}

async function press(p, sel) {
  const c = await p.eval(`(() => { const b = document.querySelector(${JSON.stringify(sel)});
    if (!b) return null; b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    return { x: r.left + Math.min(r.width / 2, 40), y: r.top + r.height / 2 }; })()`);
  if (!c) return false;
  if (args.phone) await p.tap(c.x, c.y); else await p.click(c.x, c.y);
  await sleep(250);
  await p.frames();
  return true;
}

async function fresh(p, url, settle = 500) {
  await p.goto('about:blank', 50);
  await p.goto(url, settle);
  await until(p, DRAWN);
  await sleep(150);
  await p.frames();
}

const SUM = (name) => `details[data-fold="${name}"] > summary`;

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const cases = {};
  await p.goto(base + '/settings/', 300);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);

  await fresh(p, base + '/settings/');
  cases.load = Object.assign(await p.eval(LOAD), await p.eval(STATE('')));
  await shot(p, 'load');

  cases.toggle = { pressed: await press(p, SUM('article-language')) };
  cases.toggle.once = await p.eval(STATE('article-language-title'));
  cases.toggle.pressedAgain = await press(p, SUM('article-language'));
  cases.toggle.twice = await p.eval(STATE('article-language-title'));

  cases.address = {};
  for (const id of ['article-mini-title', 'ordpar-audiospeed-legend', 'article', 'data']) {
    await fresh(p, base + '/settings/#' + id);
    cases.address[id] = await p.eval(STATE(id));
    if (id === 'article-mini-title' || id === 'article') await shot(p, id);
  }

  await fresh(p, base + '/settings/');
  await p.eval(`location.hash = '#article-xref-title'; true`);
  await sleep(300);
  await p.frames();
  cases.hash = await p.eval(STATE('article-xref-title'));

  await fresh(p, base + '/settings/#article-mini-title');
  cases.same = { before: await p.eval(STATE('article-mini-title')) };
  await p.eval(`(() => { const h = document.getElementById('article-mini-title');
    const f = h && h.closest('details'); if (f) f.open = false;
    const a = document.createElement('a'); a.href = '#article-mini-title'; a.id = 'settingsfold199-test-link';
    a.textContent = 'to Small articles'; document.querySelector('.ordpar-settings-page').prepend(a);
    window.scrollTo(0, 0); return true; })()`);
  await sleep(100);
  cases.same.closedAgain = await p.eval(STATE('article-mini-title'));
  cases.same.pressed = await press(p, '#settingsfold199-test-link');
  await sleep(200);
  cases.same.after = await p.eval(STATE('article-mini-title'));

  // the presets: Concise sets settings inside closed groups; the folds stay as the reader left them
  await fresh(p, base + '/settings/');
  cases.preset = { opened: await press(p, SUM('article-inflection')) };
  cases.preset.before = await p.eval(STATE(''));
  cases.preset.pressed = await press(p, 'button[data-preset="concise"]');
  await sleep(300);
  cases.preset.after = await p.eval(STATE(''));
  cases.preset.values = await p.eval(`(() => {
    const want = ordparSettings.presetValues(ordparSettings.PRESETS.filter(x => x.id === 'concise')[0]);
    const out = { same: true, radiosInStep: true, inClosed: 0, matching: ordparSettings.matching(),
      pressed: [...document.querySelectorAll('button[data-preset][aria-pressed="true"]')].map(b => b.getAttribute('data-preset')) };
    for (const k in want) {
      if (ordparShell.getSetting(k) !== want[k]) out.same = false;
      const sel = document.querySelector('select[data-key="' + k + '"]');
      const r = sel || document.querySelector('input[data-key="' + k + '"][value="' + want[k] + '"]');
      if (!r) { out.radiosInStep = false; continue; }
      if (sel ? sel.value !== want[k] : !r.checked) out.radiosInStep = false;
      const d = r.closest('details'); if (d && !d.open) out.inClosed++;
    }
    out.stored = { defs: localStorage.getItem('defs'), exlimit: localStorage.getItem('exlimit'),
      minicontent: localStorage.getItem('minicontent') };
    return out;
  })()`);

  // a redraw of the whole page (setting the interface language, as its radio does, draws it anew)
  await p.eval(`window.__fold199 = document.querySelector('details[data-fold="article-inflection"]'); true`);
  await p.eval(`Promise.resolve(ordparShell.setSetting('lang', ordparShell.getSetting('lang'))).then(() => true)`);
  await sleep(400);
  await p.frames();
  cases.redraw = Object.assign(await p.eval(STATE('')), {
    newElement: await p.eval(`document.querySelector('details[data-fold="article-inflection"]') !== window.__fold199`) });

  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, phone: !!args.phone, cases, shots });
});
