// Site decisions 219 (2026-12-15): the heading over a search's inflected-form section, as the
// browser draws it — "also" when an article is listed above, the searched word in italics
// (`<i class="ordpar-searched" lang="nb">`, the heading's own weight and colour, no quotation
// marks), two sections that differ only in capitals ordered and deduped, the count without repeats.
//
// For one viewport (args.mobile), with `listview` and `theme` stored first (args.listview,
// args.night), each case in a fresh context:
//   {name, q}        — typed in the search page's box and submitted (answered in place)
//   {name, page}     — the word or form page opened directly (`/bm-en/<page>/`, args.hash after it)
// After each: every inflected-form heading (its text, whether its word is the italic element, that
// element's text, lang, style against the heading's), the count, the miss heading's text.
// With args.shots = {dir, prefix} a screenshot of each case.
//
// args: { mobile, listview, night, cases: [...], shots? }
// Result: { base, got: { <name>: {path, heads: [...], count, miss, rows, full} } }
import { writeFileSync } from 'fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 20000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

const SETTLED = `document.readyState === 'complete'
  && !!document.querySelector('[data-ordpar-results] .ordpar-hits, [data-ordpar-results] .ordpar-inflected, [data-ordpar-results] .ordpar-miss')
  && !document.querySelector('[data-ordpar-results] > .ordpar-empty')
  && !document.querySelector('.ordpar-word-title')
  && !document.querySelector('.ordpar-result[aria-busy="true"]')`;

const READ = `(() => {
  const R = document.querySelector('[data-ordpar-results]') || document;
  const heads = Array.from(R.querySelectorAll('.ordpar-inflected > .ordpar-section-title')).map(h => {
    const i = h.querySelector('.ordpar-searched');
    const hs = getComputedStyle(h), is = i ? getComputedStyle(i) : null;
    return { text: h.textContent, html: h.innerHTML,
      word: i ? i.textContent : null, tag: i ? i.tagName : null, lang: i ? i.getAttribute('lang') : null,
      italic: is ? is.fontStyle : null, sameWeight: is ? is.fontWeight === hs.fontWeight : null,
      sameColour: is ? is.color === hs.color : null,
      rows: h.parentNode.querySelectorAll('.ordpar-hit').length };
  });
  const c = R.querySelector('.ordpar-hits .ordpar-count [aria-hidden]');
  const miss = R.querySelector('.ordpar-miss .ordpar-section-title');
  return { path: decodeURIComponent(location.pathname), heads, count: c ? Number(c.textContent) : null,
    miss: miss ? miss.textContent : null,
    rows: R.querySelectorAll('.ordpar-hits .ordpar-row').length,
    full: R.querySelectorAll('.ordpar-hits .ordpar-result').length,
    dark: document.documentElement.className };
})()`;

async function shot(p, name) {
  if (!args.shots) return null;
  await p.frames();
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  const file = args.shots.dir + '/' + args.shots.prefix + '-' + name + '.png';
  writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

async function fresh() {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1100, h: 900 });
  await p.goto(base + '/bm-en/', 500);
  await p.eval(`localStorage.clear(); sessionStorage.clear();
    ${args.listview ? `localStorage.setItem('listview', ${JSON.stringify(args.listview)});` : ''}
    localStorage.setItem('theme', ${JSON.stringify(args.night ? 'dark' : 'light')}); true`);
  return p;
}

run(async () => {
  const got = {}, shots = [];
  for (const [n, c] of args.cases.entries()) {
    const p = await fresh();
    try {
      if (c.page) {
        await p.goto(base + '/bm-en/' + encodeURIComponent(c.page) + '/' + (c.hash || ''), 600);
      } else {
        await p.goto(base + '/bm-en/', 600);
        await p.eval(`(() => { const b = document.getElementById('ordpar-q'); b.value = ${JSON.stringify(c.q)};
          b.form.requestSubmit(); return true; })()`);
      }
      const ok = await until(p, SETTLED);
      await sleep(500);
      const r = await p.eval(READ);
      r.settled = ok;
      const f = await shot(p, String(n).padStart(2, '0') + '-' + c.name);   // numbered: essen and Essen in one folder
      if (f) shots.push(f);
      got[c.name] = r;
    } catch (e) {
      got[c.name] = { error: String(e && e.message || e) };
    }
    await p.close();
  }
  await done({ base, got, shots });
});
