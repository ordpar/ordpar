// Site decisions 207 in a browser: the English search's result rows in the order of the entry
// number and the CEFR level, weighed equally, for every reader.
//
// For one theme and one screen (args.dark, args.phone), in a fresh context with the settings at
// their defaults (or, with args.levels true or false, the level boxes turned on or off: the order
// does not depend on them): each address `/bm-en/#en=<q>` for q in args.queries is opened and the result rows are read
// in the order drawn — each row's article id and its headword (its first spelling, without the
// homograph's numeral). With args.shots ({dir, prefix, q}) the results of q are photographed.
//
// args: { queries: [q], dark: bool, phone: bool, levels?: bool, shots?: {dir, prefix, q} }
// Result: { base, dark, levelsOn, results: {q: [{id, word}]}, shots: [paths] }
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

const ROWS = `Array.from(document.querySelectorAll('[data-ordpar-results] .ordpar-rows-en .ordpar-row')).map(r => {
  const w = r.querySelector('.ordpar-row-word');
  return { id: Number(r.getAttribute('data-id')),
    word: w ? w.textContent.replace(/\\s*homograph \\d+/g, '').split(', ')[0].trim().replace(/\\s+[IVX]+$/, '') : '' }; })`;

const shots = [];
async function shot(p, name) {
  if (!args.shots) return;
  await p.eval('scrollTo(0, 0); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))');
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  shots.push(file);
}

run(async () => {
  const p = await open(args.phone ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  // args.levels: true stores the boxes on, false off (with the one-time move's mark, so off stays
  // off: on is the default since site decisions 226); absent, nothing stored
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')});
    ${args.levels === true ? "localStorage.setItem('levels', 'on');" : ''}
    ${args.levels === false ? "localStorage.setItem('levels', 'off'); localStorage.setItem('ordpar-moved-226', '1');" : ''} true`);
  const results = {};
  for (const q of args.queries) {
    await p.goto('about:blank', 50);
    await p.goto(base + '/bm-en/#en=' + encodeURIComponent(q), 700);
    await until(p, SETTLED);
    await until(p, `document.querySelectorAll('[data-ordpar-results] .ordpar-rows-en .ordpar-row').length > 0`, 5000);
    await sleep(300);
    results[q] = await p.eval(ROWS);
    if (args.shots && args.shots.q === q) await shot(p, q);
  }
  const night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  const levelsOn = await p.eval(`document.documentElement.classList.contains('ordpar-levels-on')`);
  await done({ base, dark: night, levelsOn, results, shots });
});
