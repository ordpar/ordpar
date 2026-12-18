// Site decisions 205: the Norwegian half of a definition line's or the etymology's pair (in an
// `ordpar-pair`) carries `data-nosnippet`, so that a search engine's preview built from the page
// quotes the English; an example's quote with its translation does not, since in a preview an
// example's English is of no use without its Norwegian. The reader sees no change.
//
// For one viewport (args.mobile: a phone, 390 px; else a computer, 1,280 px) and one theme
// (args.night), in a fresh context, on args.path (a translated article), for each of args.settings
// (an object of localStorage keys, {} the defaults):
//   marked    how many of the page's Norwegian definition-line members carry the attribute, and how
//             many do not; how many examples' quotes there are, how many carry the attribute or sit
//             inside an element that does (`exClosed`: text a preview may not quote)
//   icons     the speaker icons drawn inside the marked definition lines and the examples
//   same      the article's layout (every element's box, colour, display and visibility, in the
//             page's coordinates) and its innerText, and a screenshot of the article's part in the
//             viewport, taken with the attribute and again after the script removed it from every
//             element of the article: equal, the screenshot byte for byte. A second screenshot and
//             a second layout before the removal show the page was still (`steady`, `steadyBoxes`).
//
// args: { mobile, night, path, settings: [{...}] }   Result: { base, runs: [{ settings, ... }] }
import { open, base, args, run, done, sleep } from './cdp.js';

const MEMBERS = `[...document.querySelectorAll('.ordpar-article .ordpar-pair>span[lang=nb], .ordpar-article .ordbok-ex-list>li>span[lang=nb]')]
  .filter(e => e.tagName === 'SPAN' && (e.closest('.ordpar-pair') ? e.parentElement.querySelector(':scope>span[lang=en]')
    : e.parentElement.querySelector(':scope>.ordpar-en')))`;

const COUNT = `(() => {
  const all = ${MEMBERS};
  const m = all.filter(e => e.closest('.ordpar-pair'));
  const ex = all.filter(e => !e.closest('.ordpar-pair'));
  const marked = m.filter(e => e.hasAttribute('data-nosnippet'));
  const drawn = b => b.getClientRects().length > 0;
  const icons = list => list.reduce((n, e) => n + [...e.querySelectorAll('button.ordpar-play')].filter(drawn).length, 0);
  return { members: m.length, marked: marked.length, unmarked: m.length - marked.length,
           examples: ex.length, exMarked: ex.filter(e => e.hasAttribute('data-nosnippet')).length,
           exClosed: ex.filter(e => e.closest('[data-nosnippet]')).length,
           defIcons: icons(marked.filter(e => e.matches('.ordbok-def'))), exIcons: icons(ex) };
})()`;

const LAYOUT = `(() => {
  window.scrollTo(0, 0);
  const a = document.querySelector('.ordpar-article');
  const name = e => e.tagName + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\\s+/).join('.') : '');
  const boxes = [...a.querySelectorAll('*')].map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return [name(e), Math.round((r.left + scrollX) * 10), Math.round((r.top + scrollY) * 10), Math.round(r.width * 10),
            Math.round(r.height * 10), cs.color, cs.display, cs.visibility].join(','); });
  return { boxes, text: a.innerText, n: boxes.length };
})()`;

const STRIP = `(() => { let n = 0; for (const e of document.querySelectorAll('.ordpar-article [data-nosnippet]')) { e.removeAttribute('data-nosnippet'); n++; } return n; })()`;

async function shot(p) {
  const r = await p.eval(`(() => { const a = document.querySelector('.ordpar-article'); window.scrollTo(0, 0);
    const b = a.getBoundingClientRect(), top = Math.max(b.top, 0);
    return { x: b.left, y: top, w: b.width, h: Math.min(b.bottom, innerHeight) - top }; })()`);
  await p.frames();
  // the part of the article in the viewport, the page not resized (a capture beyond the viewport
  // resizes it, and the scroll bar's coming and going moved every box)
  const got = await p.send('Page.captureScreenshot', { format: 'png',
    clip: { x: r.x, y: r.y, width: r.w, height: r.h, scale: 1 } });
  return got.data;
}

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const runs = [];
  await p.goto(base + '/bm-en/', 500);
  for (const st of args.settings) {
    await p.eval(`localStorage.clear(); sessionStorage.clear();
      localStorage.setItem('theme', ${JSON.stringify(args.night ? 'dark' : 'light')});
      ${Object.entries(st).map(([k, v]) => `localStorage.setItem(${JSON.stringify(k)}, ${JSON.stringify(v)});`).join(' ')} true`);
    await p.goto(base + args.path, 800);
    for (let t = 0; t < 10000; t += 200) {
      if (await p.eval(`!!document.querySelector('.ordpar-article button.ordpar-play')`)) break;
      await sleep(200);
    }
    // the page's late work (icons, fonts) done
    await p.eval('document.fonts ? document.fonts.ready.then(() => true) : true');
    await sleep(800);
    await p.frames();
    const r = { settings: st };
    r.night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
    Object.assign(r, await p.eval(COUNT));
    const before = await p.eval(LAYOUT);
    const s1 = await shot(p);
    const s2 = await shot(p);
    const again = await p.eval(LAYOUT);
    r.steady = s1 === s2;
    r.steadyBoxes = before.boxes.length === again.boxes.length && before.boxes.every((b, i) => b === again.boxes[i]);
    const k0 = before.boxes.findIndex((b, i) => b !== again.boxes[i]);
    r.unsteady = r.steadyBoxes ? null : (k0 >= 0 ? before.boxes[k0] + ' -> ' + again.boxes[k0] : 'count');
    r.stripped = await p.eval(STRIP);
    await p.frames(); await sleep(200);
    const after = await p.eval(LAYOUT);
    const s3 = await shot(p);
    r.sameText = before.text === after.text;
    r.sameBoxes = before.boxes.length === after.boxes.length && before.boxes.every((b, i) => b === after.boxes[i]);
    const k = before.boxes.findIndex((b, i) => b !== after.boxes[i]);
    r.firstDiff = r.sameBoxes ? null : (k >= 0 ? before.boxes[k] + ' -> ' + after.boxes[k] : 'count ' + before.n + ' vs ' + after.n);
    r.samePixels = s1 === s3;
    r.shotBytes = s1.length;
    r.elements = before.n;
    runs.push(r);
  }
  await done({ base, runs });
});
