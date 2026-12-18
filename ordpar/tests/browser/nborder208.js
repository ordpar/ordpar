// Site decisions 208 in a browser: a Norwegian search's results by CEFR level, A1 first, under the
// setting that orders the set phrases (`phraseorder`, "Order of set phrases and search results"),
// only while the level boxes are on.
//
// For one screen and one theme (args.mobile, args.dark), in a fresh context with the storage cleared:
//   field     the settings page: the setting's title, its two choices and its "?" text, read with the
//             boxes on (the setting is drawn only then);
//   states    for each search of args.queries, opened at `/bm-en/#q=<q>` under four settings —
//             plain (nothing stored: by level since site decisions 226), level (boxes on, by level), boxesOff (by level stored, boxes
//             off), alpha (boxes on, ordbokene.no's order) — the results' rows (the list view, the
//             default for several articles) and each "is an inflected form of" group's rows, as
//             article ids in the order drawn;
//   full      args.queries[0] with the list view off and by level: the full articles in order;
//   redraw    args.queries[0] opened with the boxes on and ordbokene.no's order, then the setting
//             changed on the page (`ordparShell.setSetting`): by level, back, the boxes off, on;
//             each time the rows as drawn, with no reload.
// With args.shots ({dir, prefix}) the settings page at the setting and args.queries[0]'s results by
// level are photographed.
//
// args: { queries: [q], mobile: bool, dark: bool, shots?: {dir, prefix} }
// Result: { base, dark, field, states: {state: {q: {results, forms}}}, full, redraw, shots }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) { if (await p.eval(expr)) return true; await sleep(100); }
  return false;
}

// the search drawn by the script: on a word page (`/bm-en/<word>/`, where `#q=` leads) the script
// has taken the search from the address (so the rows are its own, not the page's built rows); a
// results section in place of the "Searching…" line; no full article loading
const SETTLED = `(() => { const R = document.querySelector('[data-ordpar-results]');
  if (!/\\/bm-en\\/$/.test(location.pathname) && /[#&]q=/.test(location.hash)) return false;
  if (!R || R.querySelector('.ordpar-result[aria-busy="true"]')) return false;
  const f = R.firstElementChild;
  if (!f || (f.matches('p.ordpar-empty'))) return false;
  return !!(R.querySelector('.ordpar-hits') || R.querySelector('.ordpar-inflected') || R.querySelector('.ordpar-miss')); })()`;

const ROWS = `(() => { const R = document.querySelector('[data-ordpar-results]');
  const id = a => { const m = /\\/bm-en\\/(\\d+)\\//.exec(a.getAttribute('href') || ''); return m ? Number(m[1]) : null; };
  return {
    results: Array.from(R.querySelectorAll('.ordpar-hits .ordpar-row[data-id], .ordpar-hits .ordpar-result[data-id]'))
      .map(r => Number(r.getAttribute('data-id'))),
    forms: Array.from(R.querySelectorAll('.ordpar-inflected')).map(s =>
      Array.from(s.querySelectorAll('a.ordpar-hit-link')).map(id)) }; })()`;

const STATES = {
  plain: {},
  level: { levels: 'on', phraseorder: 'level' },
  boxesOff: { levels: 'off', phraseorder: 'level' },
  alpha: { levels: 'on', phraseorder: 'alpha' },
};

const shots = [];
async function shot(p, name, sel) {
  if (!args.shots) return;
  await p.eval(`(() => { const e = ${sel ? `document.querySelector(${JSON.stringify(sel)})` : 'null'};
    if (e) e.scrollIntoView({ block: 'start' }); else scrollTo(0, 0); return true; })()`);
  await p.eval('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))');
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  shots.push(file);
}

async function press(p, sel) {
  const c = await p.eval(`(() => { const b = document.querySelector(${JSON.stringify(sel)});
    if (!b) return null; b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (!c) return false;
  if (args.mobile) await p.tap(c.x, c.y); else await p.click(c.x, c.y);
  await sleep(250);
  return true;
}

// Article's groups on /settings/ are folded and closed when the page opens: a control inside one
// is reached by opening its group first
async function openGroup(p, sel) {
  const fold = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)});
    const d = e && e.closest('details.ordpar-settings-subfold');
    return d && !d.open ? d.getAttribute('data-fold') : null; })()`);
  if (!fold) return false;
  await press(p, `details[data-fold="${fold}"] > summary`);
  await sleep(150);
  return true;
}

// the one-time move's mark (site decisions 224/226, `shell.js` `moveOldDefaults`) stored, so the
// values stored here are kept
async function reset(p, kv) {
  await p.eval(`(() => { localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')});
    localStorage.setItem('ordpar-moved-226', '1');
    const kv = ${JSON.stringify(kv)}; for (const k in kv) localStorage.setItem(k, kv[k]); return true; })()`);
}

async function search(p, q) {
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#q=' + encodeURIComponent(q), 700);
  await until(p, SETTLED);
  await sleep(300);
  return p.eval(ROWS);
}

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 400);
  await reset(p, { levels: 'on' });

  // the settings page, the boxes on
  await p.goto(base + '/settings/', 400);
  await until(p, `document.querySelectorAll('fieldset[data-setting]').length > 5`);
  const F = 'fieldset[data-setting="phraseorder"]';
  await openGroup(p, F);
  const field = await p.eval(`(() => { const f = document.querySelector(${JSON.stringify(F)});
    if (!f) return null; const radios = [...f.querySelectorAll('input[type=radio]')];
    return { title: f.querySelector('.ordpar-field-title').textContent.trim(), shown: f.getClientRects().length > 0,
      choices: radios.map(r => document.querySelector('label[for="' + r.id + '"]').textContent.trim()),
      checked: radios.filter(r => r.checked).map(r => r.value) }; })()`);
  await press(p, F + ' .ordpar-hint-button');
  if (field) {
    field.hint = await p.eval(`(() => { const b = document.querySelector(${JSON.stringify(F + ' .ordpar-hint-box')});
      return b ? b.textContent.trim() : null; })()`);
  }
  await shot(p, 'settings', 'fieldset[data-setting="levels"]');
  await p.eval(`document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); true`);

  // each search under each state
  const states = {};
  for (const [name, kv] of Object.entries(STATES)) {
    await reset(p, kv);
    states[name] = {};
    for (const q of args.queries) states[name][q] = await search(p, q);
  }
  const q0 = args.queries[0];
  await reset(p, STATES.level);
  states.level[q0] = await search(p, q0);
  await shot(p, q0, null);

  // the full view, by level
  await reset(p, Object.assign({ listview: 'off' }, STATES.level));
  await p.goto('about:blank', 50);
  await p.goto(base + '/bm-en/#q=' + encodeURIComponent(q0), 700);
  await until(p, SETTLED);
  await until(p, `document.querySelectorAll('[data-ordpar-results] .ordpar-result[data-id]').length > 1`, 8000);
  await sleep(300);
  const full = await p.eval(ROWS);

  // a change of the setting on the page redraws the open results
  await reset(p, STATES.alpha);
  const redraw = { start: await search(p, q0) };
  const change = async (k, v) => {
    await p.eval(`(() => { window.__lv = location.href; window.__mark = 1; ordparShell.setSetting(${JSON.stringify(k)}, ${JSON.stringify(v)}); return true; })()`);
    await sleep(400);
    await until(p, SETTLED);
    await sleep(300);
    const r = await p.eval(ROWS);
    r.reloaded = !(await p.eval('window.__mark === 1'));
    return r;
  };
  redraw.level = await change('phraseorder', 'level');
  redraw.back = await change('phraseorder', 'alpha');
  redraw.again = await change('phraseorder', 'level');
  redraw.boxesOff = await change('levels', 'off');
  redraw.boxesOn = await change('levels', 'on');

  const dark = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark, field, states, full, redraw, shots });
});
