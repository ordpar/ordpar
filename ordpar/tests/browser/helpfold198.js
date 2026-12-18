// Site decisions 198: the Help page's sections folded under their headings, closed on load, and an
// address naming a section opening its fold.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context:
//   closed    /help/ loaded: every fold, its id and whether it is open (none should be);
//   address   /help/#<id> loaded afresh, for each of the four ids: which folds are open, and where
//             the heading sits in the viewport;
//   hash      on /help/ with every fold closed, the address changed in place to #pronunciation
//             (a `hashchange`): which folds are open;
//   same      on /help/#settings with its fold closed again by the reader, a link to "#settings"
//             (the address already in the bar; a link the test adds, since the page has none of
//             its own) clicked: whether the fold opened;
//   toggle    a fold's summary pressed (a tap on a phone, a click on a computer) once and again:
//             open, then closed;
//   settings  from /settings/, the level setting's "?" pressed and the link in its box followed:
//             the page reached, its address, which folds are open, where the heading sits.
// With args.shots ({dir, prefix}) the viewport is photographed closed and after #cefr-levels.
// args: { dark: bool, phone: bool, shots?: {dir, prefix} }
// Result: { base, dark, cases }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

const IDS = ['reading-an-article', 'settings', 'pronunciation', 'cefr-levels'];

async function until(p, expr, ms = 10000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

// the folds and, for `id`, where its heading is
const STATE = (id) => `(() => {
  const folds = [...document.querySelectorAll('details.ordpar-help-fold')].map(d => {
    const h = d.querySelector(':scope > summary > h2');
    return { id: h ? h.id : null, open: d.open };
  });
  const h = ${JSON.stringify(id || '')} ? document.getElementById(${JSON.stringify(id || '')}) : null;
  const r = h ? h.getBoundingClientRect() : null;
  const fold = h ? h.closest('details') : null;
  let bodyShown = null;
  if (fold) {
    const first = fold.querySelector(':scope > :not(summary)');
    // a closed fold's body keeps its boxes in Chromium (it sits under content-visibility: hidden),
    // so the rects alone do not tell; checkVisibility() does, and the fold's height besides
    bodyShown = !!first && first.getClientRects().length > 0
      && (first.checkVisibility ? first.checkVisibility() : true)
      && fold.getBoundingClientRect().height > fold.querySelector(':scope > summary').getBoundingClientRect().height + 4;
  }
  return { url: location.pathname + location.hash, folds, h2s: document.querySelectorAll('main h2').length,
    top: r ? Math.round(r.top) : null, bottom: r ? Math.round(r.bottom) : null, vh: innerHeight,
    scrollY: Math.round(scrollY), bodyShown };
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
    return { x: r.left + Math.min(r.width / 2, 40), y: r.top + r.height / 2 }; })()`);
  if (!c) return false;
  if (args.phone) await p.tap(c.x, c.y); else await p.click(c.x, c.y);
  await sleep(250);
  return true;
}

// site decisions 199: Article's groups on /settings/ are folded and closed when the page opens, so a
// control inside one is reached as a reader reaches it: its group opened first by a press on the
// group's heading. Nothing happens on a build without the folds, or with the group already open.
async function openGroup(p, sel) {
  const fold = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)});
    const d = e && e.closest('details.ordpar-settings-subfold');
    return d && !d.open ? d.getAttribute('data-fold') : null; })()`);
  if (!fold) return false;
  await press(p, `details[data-fold="${fold}"] > summary`);
  await sleep(150);
  return true;
}

async function fresh(p, url, settle = 600) {
  await p.goto('about:blank', 50);
  await p.goto(url, settle);
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const cases = {};
  await p.goto(base + '/help/', 300);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);

  await fresh(p, base + '/help/');
  cases.closed = await p.eval(STATE(''));
  await shot(p, 'closed');

  cases.address = {};
  for (const id of IDS) {
    await fresh(p, base + '/help/#' + id);
    await p.frames();
    cases.address[id] = await p.eval(STATE(id));
    if (id === 'cefr-levels') await shot(p, 'cefr-levels');
  }

  await fresh(p, base + '/help/');
  await p.eval(`location.hash = '#pronunciation'; true`);
  await sleep(300);
  cases.hash = await p.eval(STATE('pronunciation'));

  await fresh(p, base + '/help/#settings');
  cases.same = { before: await p.eval(STATE('settings')) };
  await p.eval(`(() => { const d = document.getElementById('settings');
    const f = d && d.closest('details'); if (f) f.open = false;
    const a = document.createElement('a'); a.href = '#settings'; a.id = 'helpfold198-test-link';
    a.textContent = 'to Settings'; document.querySelector('main').prepend(a);
    window.scrollTo(0, 0); return true; })()`);
  await sleep(100);
  cases.same.closedAgain = await p.eval(STATE('settings'));
  await press(p, '#helpfold198-test-link');
  await sleep(200);
  cases.same.after = await p.eval(STATE('settings'));

  await fresh(p, base + '/help/');
  const sum = 'details.ordpar-help-fold:has(> summary > #settings) > summary';
  cases.toggle = { pressed: await press(p, sum) };
  cases.toggle.once = await p.eval(STATE('settings'));
  await press(p, sum);
  cases.toggle.twice = await p.eval(STATE('settings'));

  await fresh(p, base + '/settings/', 400);
  await until(p, `!!document.querySelector('fieldset[data-setting="levels"] .ordpar-hint-button')`);
  await openGroup(p, 'fieldset[data-setting="levels"]');
  cases.settings = { hint: await press(p, 'fieldset[data-setting="levels"] .ordpar-hint-button') };
  cases.settings.href = await p.eval(`(() => { const a = document.querySelector('fieldset[data-setting="levels"] .ordpar-hint-box a');
    return a ? a.getAttribute('href') : null; })()`);
  const loaded = p.waitEvent('Page.loadEventFired');
  cases.settings.followed = await press(p, 'fieldset[data-setting="levels"] .ordpar-hint-box a');
  await loaded;
  await sleep(600);
  await p.frames();
  cases.settings.after = await p.eval(STATE('cefr-levels'));

  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, dark: night, cases, shots });
});
