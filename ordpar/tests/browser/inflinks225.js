// Site decisions 225 (2026-12-18): the rows under "… is an inflected form of:" look clickable — the
// headword underlined always (solid, 1.5 px, 3 px below, the accent at 45%), the whole row the link,
// the row under the pointer (or with focus) in the list rows' hover colour, a focus ring on the row.
//
// For one view (args.w x args.h, args.mobile; args.dark the saved theme dark), in a fresh context, on
// each page of args.pages (a word page whose search finds an inflected form: `/bm-en/<form>/`, drawn
// by lookup.js, and the same search answered on the search page, `/bm-en/#q=<form>`):
//   rows      each inflected-form row: its link's href, the link's computed text-decoration (line,
//             style, colour, thickness, offset), the row's background, its position; the colour the
//             accent at 45% would be (a probe element styled `color-mix(...)` from the page's own
//             variable) and the list rows' hover colour (`--ordpar-pill`, a probe);
//   point     the element under a point in the row away from the link (the snippet's line, or the
//             row's right end): whether it is inside the row's link (the whole row the link);
//   hover     the pointer moved over the first row (CDP `Input.dispatchMouseEvent`): its background;
//             moved away: its background again;
//   focus     the first row's link focused from the keyboard (Tab pressed until it has the focus):
//             the row's outline, the row's background;
//   click     (the first page only) a real click on the row away from the link: the address after.
// With args.shots = {dir, prefix}: the section as drawn, and with the pointer on its first row.
//
// args: { w, h, mobile, dark, pages: [{name, url}], shots }
import { writeFileSync, mkdirSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(`!!(${expr})`)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

async function shot(p, name) {
  if (!args.shots) return null;
  await p.frames();
  const rect = await p.eval(`(() => { const e = document.querySelector('.ordpar-inflected'); if (!e) return null;
    const r = e.getBoundingClientRect(); return { x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }; })()`);
  if (!rect) return null;
  const scale = args.mobile ? 1 : 2, pad = 8;
  const clip = { x: Math.max(0, rect.x - pad), y: Math.max(0, rect.y - pad), width: rect.w + 2 * pad, height: rect.h + 2 * pad, scale };
  const { data } = await p.send('Page.captureScreenshot', { format: 'png', clip, captureBeyondViewport: true });
  mkdirSync(args.shots.dir, { recursive: true });
  const file = `${args.shots.dir}/${args.shots.prefix}-${name}.png`;
  writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

const ROWS = `(() => {
  const probe = (css) => { const d = document.createElement('span'); d.style.cssText = css; document.body.appendChild(d);
    const s = getComputedStyle(d); const v = { color: s.color, bg: s.backgroundColor }; d.remove(); return v; };
  const night = document.documentElement.classList.contains('nightMode');
  const line = night ? 'var(--ordpar-night-line, var(--ordpar-tint, #e3b7c9))' : 'var(--ordpar-maroon)';
  const want = probe('color: color-mix(in srgb, ' + line + ' 45%, transparent)').color;
  const pill = probe('background: var(--ordpar-pill)').bg;
  const rows = [...document.querySelectorAll('.ordpar-inflected .ordpar-hit')].map(li => {
    const a = li.querySelector('.ordpar-hit-link'), s = a ? getComputedStyle(a) : null, r = li.getBoundingClientRect();
    return { href: a ? a.getAttribute('href') : null, word: a ? a.textContent.trim() : null,
      line: s && s.textDecorationLine, style: s && s.textDecorationStyle, color: s && s.textDecorationColor,
      thickness: s && s.textDecorationThickness, offset: s && s.textUnderlineOffset,
      bg: getComputedStyle(li).backgroundColor, rect: { x: r.left, y: r.top, w: r.width, h: r.height },
      links: li.querySelectorAll('a').length };
  });
  return { night, want, pill, rows };
})()`;

// the element under a point in the first row away from its link: the snippet's middle if it has
// one, else the row's right end; -> whether that element is (in) the row's link
const POINT = `(() => {
  const li = document.querySelector('.ordpar-inflected .ordpar-hit'); if (!li) return null;
  li.scrollIntoView({ block: 'center' });
  const a = li.querySelector('.ordpar-hit-link'), sn = li.querySelector('.ordpar-hit-snippet');
  const r = li.getBoundingClientRect(), ar = a.getBoundingClientRect();
  let x, y, where;
  if (sn && sn.getBoundingClientRect().height > 0) { const q = sn.getBoundingClientRect(); x = q.left + q.width / 2; y = q.top + q.height / 2; where = 'snippet'; }
  else { x = r.right - 6; y = r.top + r.height / 2; where = 'end'; }
  const e = document.elementFromPoint(x, y);
  return { where, x, y, inLink: !!(e && e.closest && e.closest('.ordpar-hit-link') === a), tag: e ? e.tagName.toLowerCase() : null,
    outsideLinkBox: x > ar.right || y > ar.bottom || x < ar.left || y < ar.top };
})()`;

run(async () => {
  const res = { base, view: { w: args.w, mobile: !!args.mobile, dark: !!args.dark }, pages: {} };
  const p = await open({ w: args.w, h: args.h, mobile: !!args.mobile });
  await p.goto(base + '/about/', 300);
  await p.eval(`localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')}); true`);
  let first = true;
  for (const pg of args.pages) {
    await p.goto('about:blank', 50);
    await p.goto(base + pg.url, 900);
    await until(p, `document.querySelector('.ordpar-inflected .ordpar-hit-link') && !document.querySelector('.ordpar-inflected .is-pending')`);
    await sleep(400);
    const o = res.pages[pg.name] = {};
    o.path = await p.eval('location.pathname + location.hash');
    o.rows = await p.eval(ROWS);
    o.shot = await shot(p, pg.name);
    o.point = await p.eval(POINT);
    // hover: the pointer on the first row (away from its link), then off it
    if (o.point && !args.mobile) {
      await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: o.point.x, y: o.point.y });
      await sleep(150);
      o.hover = await p.eval(`getComputedStyle(document.querySelector('.ordpar-inflected .ordpar-hit')).backgroundColor`);
      o.hoverCursor = await p.eval(`getComputedStyle(document.elementFromPoint(${o.point.x}, ${o.point.y})).cursor`);
      o.shotHover = await shot(p, pg.name + '-hover');
      await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: 2, y: 2 });
      await sleep(150);
      o.unhover = await p.eval(`getComputedStyle(document.querySelector('.ordpar-inflected .ordpar-hit')).backgroundColor`);
    }
    // focus from the keyboard: Tab until the first row's link has it
    if (!args.mobile) {
      await p.eval(`document.activeElement && document.activeElement.blur && document.activeElement.blur(); true`);
      let got = false;
      for (let i = 0; i < 80 && !got; i++) {
        await p.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
        await p.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
        got = await p.eval(`document.activeElement === document.querySelector('.ordpar-inflected .ordpar-hit-link')`);
      }
      o.focus = got ? await p.eval(`(() => { const li = document.querySelector('.ordpar-inflected .ordpar-hit'), s = getComputedStyle(li),
        a = li.querySelector('.ordpar-hit-link'), sa = getComputedStyle(a);
        return { visible: a.matches(':focus-visible'), outline: s.outlineStyle + ' ' + s.outlineWidth, offset: s.outlineOffset,
          linkOutline: sa.outlineStyle, bg: s.backgroundColor }; })()`) : null;
      if (got) o.shotFocus = await shot(p, pg.name + '-focus');
    }
    // a real click away from the link: the row's link followed
    if (first && o.point) {
      first = false;
      const at = await p.eval(POINT);
      const href = o.rows.rows[0].href;
      if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
      await until(p, `location.pathname === ${JSON.stringify(href)}`, 8000);
      o.clicked = { want: href, path: await p.eval('location.pathname') };
    }
  }
  await p.close();
  await done(res);
});
