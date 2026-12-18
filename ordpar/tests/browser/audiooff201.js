// Site decisions 201: the setting "Spoken words" (`audio`, Article › Audio): Off draws no sound
// icon anywhere and asks the audio server for nothing; On (and nothing stored) draws them as before.
//
// For one viewport (args.mobile: a phone, pressed by touch; else a computer, by the mouse) and one
// theme (args.night), in a fresh context:
//   off       `audio` = off stored: hus (24627) with its Inflection toggle opened and være (69211):
//             the marks (`data-a`) still in the page, no `button.ordpar-play` anywhere, the tables
//             drawn; a small article (hjem, 23742, opened from a link on hus): its marks, no icon;
//             a looked-up article from the search (`/bm-en/#q=hus`, its list's row for hus opened)
//             and the word page
//             `/bm-en/bru/`: no icon; on a computer the pointer RESTING where the headword's and
//             an example's icon would be (the Loading setting at its default); through all of it,
//             no request to the Worker or to `/audio/`, and no `preconnect` to the Worker
//   on        the control, with nothing stored and with `audio` = on: hus's icons by kind (the
//             table opened), the small article's, være's set phrase's, the search's
//   settings  /settings/: the Audio group's fieldsets in order, the new one's words (title, the
//             choices, the hint's string), the default checked; Off chosen by its radio, then the
//             presets Concise and Default pressed: what is stored and checked after each
// With args.shots ({dir, prefix}) hus is photographed with the setting off, and the Settings page's
// Audio group opened.
// args: { mobile, night, shots? }   Result: { base, night, cases, shots }
import { writeFileSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

const WORKER = 'https://ordpar-audio.ordpar.workers.dev/';
// the texts the build voices: a mark (`data-a`, a page built before), or (site decisions 156) a text
// the script finds by structure, numbered (`data-ai`) or of the voiced kinds
const VOICED = '[data-a], [data-ai], .ordpar-hw .ordbok-lemma, .ordbok-expr-term, .ordbok-def, .ordbok-ex-list li > span';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

const shots = [];
async function shot(p, name) {
  if (!args.shots) return;
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  shots.push(file);
}

// the icons and marks of the first article on the page (a small article's apart), by kind
const KINDS = `(() => {
  const a = document.querySelector('main .ordpar-article') || document.querySelector('.ordpar-article');
  if (!a) return null;
  const own = n => !n.closest('.ordbok-xmini');
  const bs = [...a.querySelectorAll('button.ordpar-play')].filter(own);
  const kind = b => b.closest('.ordpar-hw') ? 'head' : b.closest('.ordbok-expr-term') ? 'expr'
    : b.closest('.ordbok-def') ? 'def' : b.closest('.ordpar-inflection') ? 'cell'
    : b.closest('.ordbok-ex-list') ? 'ex' : 'other';
  const out = { head: 0, expr: 0, def: 0, ex: 0, cell: 0, other: 0 };
  bs.forEach(b => out[kind(b)]++);
  // the voiced texts the script finds (by structure since site decisions 156; data-a on a page
  // built before)
  out.marks = [...a.querySelectorAll(${JSON.stringify(VOICED)})].filter(own).length;
  out.cellsMark = a.querySelectorAll('script[data-a-cells]').length;
  out.tableCells = a.querySelectorAll('.ordpar-inflection td').length;
  out.exprMarks = a.querySelectorAll('.ordbok-expr-term').length;
  out.all = document.querySelectorAll('button.ordpar-play').length;
  out.preconnect = document.querySelectorAll('link[rel="preconnect"][href^="https://ordpar-audio."]').length;
  return out;
})()`;

const OPEN_TABLE = `(() => { const t = document.querySelector('details.ordpar-infl-toggle'); if (t) t.open = true; return !!t; })()`;

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const requests = [];
  await p.send('Network.enable');
  p.on(m => {
    if (m.method !== 'Network.requestWillBeSent') return;
    const u = m.params.request.url;
    if (u.startsWith(WORKER) || u.startsWith('https://ordpar-audio.') || /^https?:\/\/[^/]+\/audio\//.test(u)) requests.push(u);
  });
  const cases = {};
  const prepare = async (audio) => {
    await p.goto(base + '/settings/', 300);
    await p.eval(`localStorage.clear(); sessionStorage.clear();
      localStorage.setItem('theme', ${JSON.stringify(args.night ? 'dark' : 'light')});
      ${audio == null ? '' : `localStorage.setItem('audio', ${JSON.stringify(audio)});`} true`);
  };

  // the article page, hus: its icons (none when off), the table opened
  const hus = async () => {
    await p.goto('about:blank', 50);
    await p.goto(base + '/bm-en/24627/', 600);
    await until(p, `!!document.querySelector('.ordpar-article .ordbok-lemma')`);
    await until(p, `!!document.querySelector('.ordpar-article button.ordpar-play')`, 3000);
    await p.eval(OPEN_TABLE);
    await until(p, `!!document.querySelector('.ordpar-inflection button.ordpar-play')`, 3000);
    await sleep(300);
    return p.eval(KINDS);
  };
  // a small article opened from a link on hus (as audio159.js opens it)
  const mini = async () => {
    const LINK = 'main .ordpar-article a.ordbok-xword[href^="/bm-en/23742/"]';
    await until(p, `!!document.querySelector(${JSON.stringify(LINK)})`);
    await p.eval(`(() => { const a = document.querySelector(${JSON.stringify(LINK)}); if (!a) return false; a.scrollIntoView({ block: 'center' });
      a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, button: 0 })); return true; })()`);
    const opened = await until(p, `!!document.querySelector('.ordbok-xmini .ordpar-fmini:not([aria-busy]) :is(${VOICED})')`, 10000);
    await until(p, `!!document.querySelector('.ordbok-xmini button.ordpar-play')`, 2000);
    return { opened, marks: await p.eval(`document.querySelectorAll('.ordbok-xmini :is(${VOICED})').length`),
      icons: await p.eval(`document.querySelectorAll('.ordbok-xmini button.ordpar-play').length`) };
  };
  const vaere = async () => {
    await p.goto(base + '/bm-en/69211/', 600);
    await until(p, `!!document.querySelector('.ordbok-expr-term')`);
    await until(p, `!!document.querySelector('.ordbok-expr-term button.ordpar-play')`, 3000);
    await p.eval(OPEN_TABLE);
    await sleep(800);
    return p.eval(KINDS);
  };
  // a looked-up article: the search's (`#q=hus`) and the word page's (`/bm-en/bru/`)
  const looked = async (path, row) => {
    await p.goto('about:blank', 50);
    await p.goto(base + path, 800);
    // the search's list (several articles): the row opened, as a reader opens it
    let opened = null;
    if (row) {
      await until(p, `!!document.getElementById('${'r' + row + '-row'}')`, 12000);
      opened = await p.eval(`(() => { const b = document.getElementById('${'r' + row + '-row'}'); if (!b) return false; b.click(); return true; })()`);
    }
    const drawn = await until(p, `!!document.querySelector('.ordpar-article :is(${VOICED})')`, 12000);
    await until(p, `!!document.querySelector('.ordpar-article button.ordpar-play')`, 3000);
    await sleep(300);
    return { drawn, opened, path: await p.eval('location.pathname + location.hash'),
      articlePage: await p.eval(`document.documentElement.getAttribute('data-article-id')`),
      marks: await p.eval(`document.querySelectorAll('.ordpar-article :is(${VOICED})').length`),
      icons: await p.eval(`document.querySelectorAll('button.ordpar-play').length`) };
  };
  // the pointer resting where an icon would be: just after the text the mark names
  const rest = async (sel) => {
    const c = await p.eval(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return null;
      el.scrollIntoView({ block: 'center' }); const rs = el.getClientRects(); const r = rs[rs.length - 1];
      return { x: Math.min(innerWidth - 2, r.right + 10), y: r.top + r.height / 2 }; })()`);
    if (!c) return false;
    await p.frames();
    await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: c.x - 4, y: c.y });
    await sleep(60);
    await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: c.x, y: c.y });
    await sleep(1200);
    return true;
  };

  // ---------------------------------------------------------------- off
  await prepare('off');
  requests.length = 0;
  const off = { stored: await p.eval(`localStorage.getItem('audio')`) };
  off.hus = await hus();
  await shot(p, 'off-hus');
  if (!args.mobile) {
    const r0 = requests.length;
    off.restHead = await rest('.ordpar-article .ordpar-hw .ordbok-lemma');
    off.restEx = await rest('.ordpar-article .ordbok-ex-list li > span');
    off.restRequests = requests.length - r0;
  }
  off.mini = await mini();
  off.vaere = await vaere();
  off.search = await looked('/bm-en/#q=hus', 24627);
  off.word = await looked('/bm-en/bru/');
  await sleep(500);
  off.requests = requests.slice();
  cases.off = off;

  // ---------------------------------------------------------------- on: nothing stored, then on
  cases.on = {};
  for (const [name, v] of [['none', null], ['on', 'on']]) {
    await prepare(v);
    const c = { stored: await p.eval(`localStorage.getItem('audio')`) };
    c.hus = await hus();
    c.mini = await mini();
    c.vaere = await vaere();
    c.search = await looked('/bm-en/#q=hus', 24627);
    cases.on[name] = c;
  }

  // ---------------------------------------------------------------- the Settings page
  await prepare(null);
  await p.goto('about:blank', 50);
  await p.goto(base + '/settings/', 500);
  await until(p, `!!document.querySelector('.ordpar-settings-page > section#data')`);
  const S = {};
  S.group = await p.eval(`(() => {
    const h = document.getElementById('article-audio-title');
    const box = h && (h.closest('details') || h.closest('.ordpar-settings-sub'));
    if (!box) return null;
    if (box.tagName === 'DETAILS') box.open = true;
    const fs = [...box.querySelectorAll('fieldset[data-setting]')];
    const f = box.querySelector('fieldset[data-setting="audio"]');
    const radios = f ? [...f.querySelectorAll('input[type="radio"]')] : [];
    return { heading: h.textContent.trim(), order: fs.map(x => x.getAttribute('data-setting')),
      shown: fs.map(x => !x.hidden && x.getClientRects().length > 0),
      title: f ? f.querySelector('.ordpar-field-title').textContent : null,
      choices: radios.map(r => ({ value: r.value, label: (document.querySelector('label[for="' + r.id + '"]') || {}).textContent, checked: r.checked })),
      hasHint: !!(f && f.querySelector('.ordpar-hint-button')),
      hint: window.ordparShell ? ordparShell.t('settings.audio.hint') : null,
      // the Audio group's place among Article's groups
      groups: [...document.querySelectorAll('#article h3[id^="article-"]')].map(x => x.id) };
  })()`);
  if (S.group) {
    await p.eval(`document.getElementById('article-audio-title').scrollIntoView({ block: 'start' }); true`);
    await shot(p, 'settings-audio');
  }
  // Off by its radio (a real click or tap on its label)
  const at = await p.eval(`(() => { const l = document.querySelector('label[for="ordpar-audio-off"]'); if (!l) return null;
    l.scrollIntoView({ block: 'center' }); const r = l.getBoundingClientRect(); return { x: r.left + Math.min(10, r.width / 2), y: r.top + r.height / 2 }; })()`);
  if (at) { if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y); await sleep(300); }
  const now = () => p.eval(`({ stored: localStorage.getItem('audio'),
    checked: (document.querySelector('input[data-key="audio"]:checked') || {}).value || null,
    pressed: [...document.querySelectorAll('button[data-preset][aria-pressed="true"]')].map(b => b.getAttribute('data-preset')) })`);
  S.afterOff = await now();
  S.presets = {};
  for (const id of ['concise', 'learners', 'default']) {
    await p.eval(`(() => { const b = document.querySelector('button[data-preset="${id}"]'); if (!b) return false; b.click(); return true; })()`);
    await sleep(300);
    S.presets[id] = Object.assign(await now(), { defs: await p.eval(`localStorage.getItem('defs')`) });
  }
  // Off kept: no icon on hus afterwards
  await p.goto(base + '/bm-en/24627/', 600);
  await until(p, `!!document.querySelector('.ordpar-article .ordbok-lemma')`);
  await sleep(500);
  S.husAfter = await p.eval(`document.querySelectorAll('button.ordpar-play').length`);
  cases.settings = S;

  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  await done({ base, night, cases, shots });
});
