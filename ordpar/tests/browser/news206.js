// Site decisions 194, 206: the front page's announcement box, drawn by the build from
// `ordpar/news.md` (`sitegen/news.py`), its look `shell.css` `.ordpar-news`.
//
// For one viewport (args.w × args.h, args.mobile a phone: touch, a phone's user agent) and one
// theme (args.dark), in a fresh context:
//   layout   the box under the header's search box and above the line to "More ways to use
//            Ordpar", in the main before the results; its key, heading and paragraphs; its colours
//            (the tint differs from the page's ground); the header's search box, Random word and
//            the header itself in the same place with the box taken out, and the more-ways line
//            moved up by the box's height and margin, so nothing but what is below the box moves
//   close    a press on the × (a click, or a tap on a phone) removes the box and stores
//            `ordpar-news-<key>` = `closed`; after a reload the box is not in the page at all
//   other    with only another key's close stored, the box shows
//   delete   closed, then "Delete stored data" on /settings/: the box is back on the front page
//   search   a search drawn on the front page hides the box (display none)
//   keys     from the search box, Tab reaches the × (counting the presses), Enter removes the box
//            and leaves focus on the search box
//
// args: { w, h, mobile, dark, shot }   (shot: a file path for a PNG of the page's top, or null)
// Result: { layout, close, other, delete, search, keys }
import { writeFileSync } from 'fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (await p.eval(`!!(${expr})`)) return true;
    await sleep(100);
  }
  return false;
}

async function press(p, selector) {
  const r = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
    if (!e) return null; e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect();
    return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; })()`);
  if (!r) return false;
  await p.frames();
  if (args.mobile) await p.tap(r.x, r.y); else await p.click(r.x, r.y);
  return true;
}

async function key(p, k) {
  const ev = k === 'Enter' ? { key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r' }
    : { key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 };
  await p.send('Input.dispatchKeyEvent', { type: 'keyDown', ...ev });
  await p.send('Input.dispatchKeyEvent', { type: 'keyUp', key: ev.key, code: ev.code, windowsVirtualKeyCode: ev.windowsVirtualKeyCode });
  await sleep(120);
}

const BOX = `document.querySelector('.ordpar-news')`;
const SHOWN = `(() => { const b = ${BOX}; return !!b && getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0; })()`;
const READY = `document.querySelector('.ordpar-more-line') && document.readyState === 'complete'`;
const STORED = `(() => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i);
  if (k.indexOf('ordpar-news-') === 0) o[k] = localStorage.getItem(k); } return o; })()`;

async function front(p) {
  await p.goto(base + '/', 400);
  await until(p, READY);
  await p.eval('document.fonts ? document.fonts.ready.then(() => true) : true');
  await p.frames();
}

run(async () => {
  const p = await open({ w: args.w, h: args.h, mobile: !!args.mobile });
  await p.send('Emulation.setFocusEmulationEnabled', { enabled: true });
  const res = {};
  await p.goto(base + '/', 300);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  await front(p);

  res.layout = await p.eval(`(() => {
    const rect = e => { if (!e) return null; const r = e.getBoundingClientRect();
      return [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)]; };
    const b = ${BOX}, main = document.getElementById('ordpar-main');
    const res = main.querySelector('[data-ordpar-results]'), more = main.querySelector('.ordpar-more-line');
    const q = document.getElementById('ordpar-q'), rnd = document.querySelector('.ordpar-random');
    const hdr = document.querySelector('.ordpar-header');
    if (!b) return { box: false, night: document.documentElement.classList.contains('nightMode') };
    const kids = [...main.children];
    const cs = getComputedStyle(b), bodyBg = getComputedStyle(document.body).backgroundColor;
    const out = { box: true, shown: ${SHOWN}, night: document.documentElement.classList.contains('nightMode'),
      key: b.getAttribute('data-news'), tag: b.tagName, inMain: b.parentElement === main,
      beforeResults: kids.indexOf(b) < kids.indexOf(res), beforeMore: !!more && kids.indexOf(b) < kids.indexOf(more),
      heading: (b.querySelector('.ordpar-news-title') || {}).textContent || null,
      paragraphs: [...b.querySelectorAll('.ordpar-news-text')].map(e => e.textContent),
      links: [...b.querySelectorAll('a')].map(a => a.getAttribute('href')),
      italics: [...b.querySelectorAll('em')].map(e => e.textContent),
      closeName: (b.querySelector('.ordpar-news-close') || {}).getAttribute ? b.querySelector('.ordpar-news-close').getAttribute('aria-label') : null,
      bg: cs.backgroundColor, pageBg: bodyBg, border: cs.borderTopStyle + ' ' + cs.borderTopWidth, color: cs.color,
      text: getComputedStyle(document.documentElement).getPropertyValue('--ordpar-text').trim(),
      boxRect: rect(b), qRect: rect(q), randomRect: rect(rnd), headerRect: rect(hdr), moreRect: rect(more),
      underSearch: rect(b)[1] >= Math.max(rect(q)[1] + rect(q)[3], hdr.getBoundingClientRect().bottom + scrollY) - 1,
      aboveMore: more ? rect(b)[1] + rect(b)[3] <= rect(more)[1] : null,
      marginBottom: parseFloat(cs.marginBottom), viewport: innerWidth };
    // the same page with the box taken out: only what is below it may move
    const next = b.nextSibling, parent = b.parentNode; parent.removeChild(b);
    out.without = { qRect: rect(q), randomRect: rect(rnd), headerRect: rect(hdr), moreRect: rect(more) };
    parent.insertBefore(b, next);
    return out;
  })()`);
  if (args.shot) {
    const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(args.shot, Buffer.from(data, 'base64'));
  }

  // the close ×, and a reload
  const pressed = await press(p, '.ordpar-news-close');
  await sleep(200);
  res.close = { pressed, gone: !(await p.eval(BOX)), stored: await p.eval(STORED) };
  await front(p);
  res.close.afterReload = { inPage: !!(await p.eval(BOX)), stored: await p.eval(STORED) };

  // another key's close only: the box shows
  await p.eval(`(() => { for (const k of Object.keys(${STORED})) localStorage.removeItem(k);
    localStorage.setItem('ordpar-news-1999-01', 'closed'); return true; })()`);
  await front(p);
  res.other = { shown: await p.eval(SHOWN) };

  // closed, then "Delete stored data"
  await press(p, '.ordpar-news-close');
  await sleep(200);
  const closed = !(await p.eval(BOX));
  await p.goto(base + '/settings/', 400);
  const drawn = await until(p, `document.querySelector('.ordpar-settings-delete')`);
  const wiped = await p.eval(`(() => { const b = document.querySelector('.ordpar-settings-delete'); if (!b) return false; b.click(); return true; })()`);
  await sleep(200);
  const storedAfter = await p.eval(STORED);
  await p.eval(`localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  await front(p);
  res.delete = { closed, drawn, wiped, storedAfter, shown: await p.eval(SHOWN) };

  // a search drawn on the front page hides it
  await p.eval(`(() => { const b = document.getElementById('ordpar-q'); b.value = 'hus';
    b.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await press(p, '.ordpar-submit');
  const answered = await until(p, `document.querySelector('[data-ordpar-results]') && document.querySelector('[data-ordpar-results]').children.length`);
  await sleep(300);
  res.search = { answered, path: await p.eval('location.pathname'), inPage: !!(await p.eval(BOX)), shown: await p.eval(SHOWN) };

  // the keyboard: from the search box, Tab to the ×, Enter
  await front(p);
  await p.eval(`document.getElementById('ordpar-q').focus(); true`);
  let tabs = 0, onX = false;
  for (; tabs < 40; ) {
    await key(p, 'Tab'); tabs++;
    onX = await p.eval(`!!document.activeElement && document.activeElement.classList.contains('ordpar-news-close')`);
    if (onX) break;
  }
  const visibleFocus = onX ? await p.eval(`document.activeElement.matches(':focus-visible')`) : null;
  if (onX) await key(p, 'Enter');
  await sleep(200);
  res.keys = { tabs, onX, visibleFocus, gone: !(await p.eval(BOX)),
    focus: await p.eval(`document.activeElement ? document.activeElement.id || document.activeElement.tagName : null`),
    stored: await p.eval(STORED) };

  await done(res);
});
