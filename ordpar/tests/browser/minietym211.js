// Site decisions 211 (Robin, 2026-12-08): a senseless page's mini shows its etymology once, under
// its "Etymology" heading, the line the `ety` setting picks, as the article does.
//
// For each `ety` value in args.ety ('' for the default), in a fresh page: `localStorage` cleared and
// `ety` set, `rett` (48355) opened, its link to *fyllest* (18528, found only in set phrases)
// clicked, and once the mini's body holds the etymology, read: how many times each etymology line
// is in the body, how many of each are seen (a client rect), the headings in the body and which of
// them are seen, and whether the etymology's English stands under a seen "Etymology" heading.
//
// args: { ety: ['', 'en', 'no', 'both'], page, link, nb, en }
// Result: { base, runs: [{ ety, found, nbCount, enCount, nbSeen, enSeen, heads, headsSeen }] }
import { open, base, args, run, done, sleep } from './cdp.js';

const READ = (nb, en) => `(() => {
  const x = document.querySelector('.ordpar-mopen'); if (!x) return null;
  const b = x.querySelector('.ordpar-mbody'); if (!b) return null;
  const seen = e => !!e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  const spans = [...b.querySelectorAll('span[lang]')];
  const nbs = spans.filter(s => s.textContent.replace(/\\s+/g, ' ').trim() === ${JSON.stringify(nb)});
  const ens = spans.filter(s => s.textContent.replace(/\\s+/g, ' ').trim() === ${JSON.stringify(en)});
  const heads = [...b.querySelectorAll('h3')];
  // the heading's English word: its Norwegian twin (lang=nb, shown under some settings) left out
  const word = h => { const c = h.cloneNode(true); c.querySelectorAll('[lang=nb]').forEach(n => n.remove());
    return c.textContent.replace(/\\s+/g, ' ').trim(); };
  return { nbCount: nbs.length, enCount: ens.length,
    nbSeen: nbs.filter(seen).length, enSeen: ens.filter(seen).length,
    heads: heads.map(word), headsSeen: heads.filter(seen).map(word) };
})()`;

run(async () => {
  const runs = [];
  for (const ety of (args.ety || [''])) {
    const p = await open({ w: 1280, h: 900 });
    await p.goto(base + '/bm-en/' + args.page + '/', 300);
    await p.eval(`localStorage.clear(); localStorage.setItem('theme', 'light');
      ${ety ? `localStorage.setItem('ety', ${JSON.stringify(ety)});` : ''} true`);
    await p.goto(base + '/bm-en/' + args.page + '/', 800);
    const found = await p.eval(`(() => {
      const a = document.querySelector('a.ordbok-xword[href="/bm-en/${args.link}/"]');
      if (!a) return false;
      a.scrollIntoView({ block: 'center' });
      a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, button: 0 }));
      return true;
    })()`);
    let r = null;
    if (found) {
      for (let t = 0; t < 20000; t += 100) {
        r = await p.eval(READ(args.nb, args.en));
        if (r && (r.nbCount || r.enCount)) break;
        await sleep(100);
      }
      await sleep(300);                       // the box fitted; nothing more should arrive
      r = await p.eval(READ(args.nb, args.en));
    }
    runs.push(Object.assign({ ety, found }, r || {}));
    await p.close();
  }
  await done({ base, runs });
});
