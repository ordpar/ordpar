// Site decisions 156 (P6, P7): the sound icons of a page marked by structure, named in order.
//
// For each article page in args.ids, in a fresh context: every sound icon of the article (not a
// small article's, not a table cell's) with its key (`#<n>`, its place in the names in order) and
// the text it voices, read from the page as the build reads it (a definition line's segment up to
// its ";", an example's quote without its explanation, the peeks and hidden readings left out);
// the article's count of values (`index`); and, for args.which, what `ordparAudio.which` names for
// the first icon. With args.mini (an id and a link's target): a small article opened, its icons'
// keys and texts. Python compares each text's clip in the text-keyed names with the value at that
// place in the names in order.
//
// With args.search ({path, row}): a page that looks articles up (a word page, the search with its
// list's row `row` opened), each article's icons as above. With args.guard
// (an id): its headword's icon pressed: whether a clip was asked for and the icon shows it failed.
//
// args: { ids: [..], which, mini: {page, target}, search: {path, row}, guard }
// Result: { pages: {id: {count, icons: [{k, t, kind, n, pos}], which}}, mini, search, guard }
import { open, base, args, run, done, sleep } from './cdp.js';

const READ = String.raw`(() => {
  const HIDE = '.ordbok-xpeek, .sr-only, .ordpar-visually-hidden, .ordpar-play, .ordpar-level';
  const norm = t => String(t || '').replace(/\s+/g, ' ').trim();
  const textOf = (nodes, drop) => {
    const box = document.createElement('div');
    nodes.forEach(n => box.appendChild(n.cloneNode(true)));
    box.querySelectorAll(HIDE + (drop ? ', ' + drop : '')).forEach(q => q.remove());
    return norm(box.textContent);
  };
  const icons = (root) => [...root.querySelectorAll('button.ordpar-play')]
    .filter(b => !b.closest('.ordpar-inflection') && b.closest('.ordbok-xmini') === root.closest('.ordbok-xmini'))
    .map(b => {
      const def = b.parentNode.classList && b.parentNode.classList.contains('ordbok-def');
      let t, kind;
      if (def) {
        const nodes = [];
        for (let n = b.previousSibling; n && n.nodeName !== 'BR'; n = n.previousSibling) nodes.unshift(n);
        t = norm(textOf(nodes).replace(/;\s*$/, '')); kind = 'def';
      } else if (b.closest('.ordpar-hw')) {
        let l = b.previousElementSibling;
        while (l && !l.classList.contains('ordbok-lemma')) l = l.previousElementSibling;
        t = l ? textOf([l]) : null; kind = 'head';
      } else if (b.parentNode.classList.contains('ordbok-expr-term')) {
        t = textOf([b.parentNode]); kind = 'term';
      } else if (b.closest('.mini-head')) {
        t = null; kind = 'minihead';
      } else {
        t = textOf([b.parentNode], '.ordbok-exexpl'); kind = 'ex';
      }
      return { k: (b._keys || [])[0], t, kind, n: b._n == null ? null : b._n, pos: !!b._pos };
    });
  window.__icons = icons;
  return true;
})()`;

const out = { pages: {}, mini: null };
await run(async () => {
  const p = await open({ w: 1280, h: 900 });
  for (const id of args.ids || []) {
    await p.goto(base + '/bm-en/' + id + '/', 600);
    await p.eval(READ);
    out.pages[id] = await p.eval(`(() => {
      const a = document.querySelector('.ordpar-article');
      return { count: a._an == null ? null : a._an, icons: __icons(a) };
    })()`);
    if (args.which) {
      out.pages[id].which = await p.eval(`(async () => {
        const b = document.querySelector('.ordpar-article button.ordpar-play');
        return b ? await ordparAudio.which(${id}, b._keys[0]) : null;
      })()`, { awaitPromise: true });
    }
  }
  if (args.mini) {
    await p.goto(base + '/bm-en/' + args.mini.page + '/', 600);
    await p.eval(READ);
    const ok = await p.eval(`(() => {
      const a = [...document.querySelectorAll('.ordpar-article a[href^="/bm-en/${args.mini.target}/"]')].filter(e => e.getClientRects().length)[0];
      if (!a) return false; a.scrollIntoView({ block: 'center' }); a.click(); return true; })()`);
    let got = null;
    for (let t = 0; ok && t < 100 && !got; t++) {
      await sleep(100);
      got = await p.eval(`(() => { const m = document.querySelector('.ordbok-xmini .ordpar-mbody');
        if (!m || !m.querySelector('button.ordpar-play')) return null;
        return __icons(m.closest('.ordbok-xmini').querySelector('.ordpar-mbody') ? m : m); })()`);
    }
    out.mini = { clicked: ok, icons: got };
  }
  if (args.search) {
    await p.goto(base + args.search.path, 800);
    if (args.search.row) {          // a search's list: the row opened, as a reader opens it
      for (let t = 0; t < 120; t++) {
        if (await p.eval(`!!document.getElementById('r${args.search.row}-row')`)) break;
        await sleep(100);
      }
      await p.eval(`(() => { const b = document.getElementById('r${args.search.row}-row'); if (b) b.click(); return true; })()`);
    }
    for (let t = 0; t < 100; t++) {
      if (await p.eval(`document.querySelectorAll('.ordpar-article button.ordpar-play').length > 0`)) break;
      await sleep(100);
    }
    await sleep(500);
    await p.eval(READ);
    out.search = await p.eval(`(() => {
      const r = {};
      document.querySelectorAll('.ordpar-article').forEach(a => {
        if (a.closest('.ordbok-xmini')) return;
        const h = a.querySelector('.ordpar-hw[id]'), m = h && /^r(\\d+)-hw$/.exec(h.id);
        if (m) r[m[1]] = { count: a._an == null ? null : a._an, icons: __icons(a) };
      });
      return r; })()`);
  }
  if (args.guard) {
    await p.goto(base + '/bm-en/' + args.guard + '/', 600);
    const ok = await p.eval(`(() => { const b = document.querySelector('.ordpar-article .ordpar-hw button.ordpar-play');
      if (!b) return false; b.click(); return true; })()`);
    // the names file fetched, then the icon faded for 1.5 s (`FAIL_MS`): looked at within it
    for (let t = 0; t < 40; t++) {
      if (await p.eval(`document.querySelector('.ordpar-article .ordpar-hw button.ordpar-play').classList.contains('ordpar-play-failed')`)) break;
      await sleep(50);
    }
    out.guard = { pressed: ok, last: await p.eval(`ordparAudio.last()`),
      failed: await p.eval(`document.querySelector('.ordpar-article .ordpar-hw button.ordpar-play').classList.contains('ordpar-play-failed')`) };
  }
  done(out);
});
