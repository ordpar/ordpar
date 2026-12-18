// Site decisions 222 (2026-12-17): the header's three buttons (Random word, Favourites, Settings)
// in one font, weight and size, and every button-styled control in that same font (the one-style
// rule); site decisions 221: the settings page's colour list with the schemes' new names and note;
// the header's tagline, shown or hidden (222, the tagline off on a phone, 2026-12-18).
//
// For one view (args.w × args.h, args.mobile; args.dark: the saved theme dark; args.colour: the
// saved accent scheme, if any), in a fresh context:
//   article  — `/bm-en/24627/` (*hus*): the header's three, the foot's buttons, the Inflection
//              button, then the report form opened (Send, Cancel): each one's computed
//              font-family, weight, size and line-height, its box, and the face the browser drew
//              (CDP `CSS.getPlatformFontsForNode`); every visible control on the page
//              (`button`, `summary`, a link styled as a button) the same way, by its long class
//              names (`inventory`); the layout shifts recorded since the page began (buffered
//              `layout-shift` entries) with the nodes they moved, and the room the stylesheet
//              holds for Random word before the chrome comes (its stand-in's size, read by
//              taking `ordpar-chrome` off <html> for one frame);
//   settings — `/settings/`: the same for its controls, and the colour list (name, note, swatch
//              colours, the default's mark) as the page draws it.
// With args.shots = {dir, prefix}: the header close up, the foot row, the report form open, the
// Inflection button, the settings page's colour list and its buttons (2× on a computer).
//
// args: { w, h, mobile, dark, colour, shots }
import { writeFileSync, mkdirSync } from 'node:fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 20000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(`!!(${expr})`)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

// the computed font and box of one element, by its long class names (`ordparLongClassName`)
const DESCRIBE = `(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
  return { tag: e.tagName.toLowerCase(), cls: (e.ordparLongClassName !== undefined ? e.ordparLongClassName : e.className) || '',
    text: (e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40), family: s.fontFamily, weight: s.fontWeight,
    size: s.fontSize, lineHeight: s.lineHeight, padX: s.paddingLeft, w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10,
    x: Math.round(r.left * 10) / 10, y: Math.round(r.top * 10) / 10, visible: r.width > 0 && r.height > 0 && s.visibility !== 'hidden' }; })`;

// every visible control: buttons, summaries, and links styled as buttons
const INVENTORY = `(() => { const seen = new Set(), out = [];
  const els = document.querySelectorAll('button, summary, a.ordpar-settings-button, .ordpar-header-nav a, [role=button]');
  for (const e of els) { if (seen.has(e)) continue; seen.add(e); const d = (${DESCRIBE})(e); if (d.visible) out.push(d); }
  return out; })()`;

async function face(p, selector) {
  // the face Edge drew for the element's text (its first text node's platform fonts)
  try {
    const { root } = await p.send('DOM.getDocument', { depth: -1 });
    const { nodeId } = await p.send('DOM.querySelector', { nodeId: root.nodeId, selector });
    if (!nodeId) return null;
    const r = await p.send('CSS.getPlatformFontsForNode', { nodeId });
    return (r.fonts || []).map(f => f.familyName + (f.postScriptName ? ' (' + f.postScriptName + ')' : '')).join(', ');
  } catch (e) { return 'error: ' + e.message.slice(0, 80); }
}

async function describe(p, selector) {
  const d = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
    return e ? (${DESCRIBE})(e) : null; })()`);
  if (d) d.face = await face(p, selector);
  return d;
}

async function shot(p, name, selector, pad = 6) {
  if (!args.shots) return null;
  await p.frames();
  const rect = await p.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
    if (!e) return null; e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect();
    return { x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }; })()`);
  if (!rect) return null;
  await p.frames();
  const scale = args.mobile ? 1 : 2;
  const clip = { x: Math.max(0, rect.x - pad), y: Math.max(0, rect.y - pad), width: rect.w + 2 * pad, height: rect.h + 2 * pad, scale };
  const { data } = await p.send('Page.captureScreenshot', { format: 'png', clip, captureBeyondViewport: true });
  mkdirSync(args.shots.dir, { recursive: true });
  const file = `${args.shots.dir}/${args.shots.prefix}-${name}.png`;
  writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

async function prepare(p) {
  await p.send('CSS.enable');
  await p.goto(base + '/about/', 200);           // an origin to store the settings on
  await p.eval(`(() => { localStorage.clear(); localStorage.setItem('theme', ${JSON.stringify(args.dark ? 'dark' : 'light')});
    ${args.colour ? `localStorage.setItem('colour', ${JSON.stringify(args.colour)});` : ''} return true; })()`);
  // the layout shifts from the very start of each page
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source: `window.__shifts = [];
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__shifts.push({ value: e.value,
      hadInput: e.hadRecentInput, t: Math.round(e.startTime),
      sources: (e.sources || []).map(s => { const n = s.node; const el = n && (n.nodeType === 1 ? n : n.parentElement);
        return { node: el ? el.tagName.toLowerCase() + '.' + ((el.ordparLongClassName !== undefined ? el.ordparLongClassName : el.className) || '') : null,
          inHeader: !!(el && el.closest && el.closest('header, .ordpar-header')),
          from: s.previousRect && [Math.round(s.previousRect.x), Math.round(s.previousRect.y)],
          to: s.currentRect && [Math.round(s.currentRect.x), Math.round(s.currentRect.y)] }; }) }); })
      .observe({ type: 'layout-shift', buffered: true }); } catch (e) {}` });
}

async function header(p) {
  const out = {
    random: await describe(p, '.ordpar-random'),
    favourites: await describe(p, '.ordpar-header-nav a[href*="favourites"]'),
    settings: await describe(p, '.ordpar-header-nav a[href*="settings"]'),
  };
  // site decisions 222, the tagline off on a phone (2026-12-18): the tagline under the name, shown
  // or not, and the name's box
  out.tagline = await p.eval(`(() => { const t = document.querySelector('.ordpar-brand-tagline'); if (!t) return null;
    return { inPage: true, shown: t.getClientRects().length > 0 && getComputedStyle(t).display !== 'none', text: t.textContent.trim() }; })()`);
  out.brand = await describe(p, '.ordpar-brand');
  // site decisions 222 (2026-12-18): the English switch, and which of its two labels shows
  out.direction = await describe(p, '.ordpar-direction');
  out.switchLabel = await p.eval(`(() => { const s = [...document.querySelectorAll('.ordpar-switch-text')]
    .filter(e => e.getClientRects().length > 0); return s.map(e => e.textContent.trim()); })()`);
  // the room held for Random word before the chrome comes: the stand-in's box, read with
  // `ordpar-chrome` off <html> for one frame (the real button hidden meanwhile)
  out.standIn = await p.eval(`(async () => { const h = document.documentElement, b = document.querySelector('.ordpar-random');
    const inner = document.querySelector('.ordpar-header-inner'); if (!inner) return null;
    h.classList.remove('ordpar-chrome'); const s = getComputedStyle(inner, '::after');
    const r = { w: parseFloat(s.flexBasis) * (s.flexBasis.endsWith('rem') ? 16 : 1), h: parseFloat(s.height), content: s.content };
    h.classList.add('ordpar-chrome'); return r; })()`);
  return out;
}

run(async () => {
  const res = { base, view: { w: args.w, h: args.h, mobile: !!args.mobile, dark: !!args.dark, colour: args.colour || null } };
  const p = await open({ w: args.w, h: args.h, mobile: !!args.mobile });
  await prepare(p);

  // ---- the article page
  await p.goto(base + '/bm-en/24627/', 400);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome') && document.querySelector('.ordpar-random')
    && document.querySelector('.ordpar-report-btn')`);
  await sleep(600);
  const a = res.article = {};
  a.night = await p.eval(`document.documentElement.classList.contains('nightMode')`);
  a.accent = await p.eval(`getComputedStyle(document.documentElement).getPropertyValue('--ordpar-maroon').trim()`);
  a.tint = await p.eval(`getComputedStyle(document.documentElement).getPropertyValue('--ordpar-tint').trim()`);
  a.header = await header(p);
  a.foot = await p.eval(`[...document.querySelectorAll('.ordpar-card-foot .ordpar-result-btn')]
    .filter(e => e.getBoundingClientRect().width > 0).map(${DESCRIBE})`);
  a.footRow = await p.eval(`(() => { const r = document.querySelector('.ordpar-result-controls'); if (!r) return null;
    const kids = [...r.children].filter(e => e.getBoundingClientRect().width > 0);
    // a line starts where a control's top is below every earlier control's bottom
    const rs = kids.map(e => e.getBoundingClientRect()).sort((x, y) => x.top - y.top);
    let lines = 0, bottom = -Infinity;
    for (const r of rs) { if (r.top >= bottom - 1) lines++; bottom = Math.max(bottom, r.bottom); }
    return { lines, kids: kids.length, texts: kids.map(e => (e.textContent || '').trim().slice(0, 20) || e.tagName) }; })()`);
  a.inflection = await describe(p, '.ordpar-infl-toggle > summary');
  a.reportBtn = await describe(p, '.ordpar-report-btn');
  a.shifts = await p.eval('window.__shifts');
  res.shots = {};
  res.shots.header = await shot(p, 'header', 'header, .ordpar-header');
  res.shots.foot = await shot(p, 'foot', '.ordpar-result-controls');
  res.shots.inflection = await shot(p, 'inflection', '.ordpar-infl-toggle');
  if (args.colour) res.shots.article = await shot(p, 'article', '.ordpar-card, main', 0);
  // the report form
  await p.eval(`document.querySelector('.ordpar-report-btn').click(); true`);
  await until(p, `document.querySelector('.ordpar-report-send') && document.querySelector('.ordpar-report-send').getBoundingClientRect().width > 0`);
  await sleep(200);
  a.send = await describe(p, '.ordpar-report-send');
  a.cancel = await describe(p, '.ordpar-report-cancel');
  res.shots.report = await shot(p, 'report', '.ordpar-report-actions');
  a.inventory = await p.eval(INVENTORY);

  // ---- the settings page
  await p.goto(base + '/settings/', 400);
  await until(p, `document.documentElement.classList.contains('ordpar-chrome') && document.querySelector('.ordpar-random')
    && document.querySelectorAll('.ordpar-settings-actions .ordpar-button').length > 0`);
  await sleep(500);
  const s = res.settings = {};
  s.header = await header(p);
  s.inventory = await p.eval(INVENTORY);
  s.preset = await describe(p, '.ordpar-preset');
  s.action = await describe(p, '.ordpar-settings-actions .ordpar-button');
  // the colour list as drawn: each scheme's radio, its label's words and the line the radio is
  // described by (the choice's note, shown in the setting's "?" box)
  s.colours = await p.eval(`(() => { const C = window.ORDPAR_COLOURS || [];
    return { table: C, shown: C.map(c => { const i = document.querySelector('input[type=radio][value="' + c.id + '"]');
      const l = i && i.id && document.querySelector('label[for="' + i.id + '"]');
      const d = i && i.getAttribute('aria-describedby') && document.getElementById(i.getAttribute('aria-describedby'));
      return { id: c.id, label: l ? l.textContent.trim() : null, note: d ? d.textContent.trim() : null }; }) }; })()`);
  s.shifts = await p.eval('window.__shifts');
  // the colour list's box: the fieldset or group holding the colour choices
  const listSel = await p.eval(`(() => { const i = document.querySelector('input[name="colour"], input[value="burnt-orange"]');
    if (!i) return null; let e = i; while (e && !(e.tagName === 'FIELDSET' || (e.classList && e.classList.contains('ordpar-settings-group')))) e = e.parentElement;
    if (!e) return null; e.setAttribute('data-shot-colours', ''); return '[data-shot-colours]'; })()`);
  res.shots.colours = listSel ? await shot(p, 'settings-colours', listSel) : null;
  await p.eval(`(() => { const e = document.querySelector('.ordpar-preset'); if (e) e.parentElement.setAttribute('data-shot-presets', ''); return true; })()`);
  res.shots.presets = await shot(p, 'settings-presets', '[data-shot-presets]');
  await p.eval(`(() => { const e = document.querySelector('.ordpar-settings-actions'); if (e) e.setAttribute('data-shot-actions', ''); return true; })()`);
  res.shots.actions = await shot(p, 'settings-actions', '[data-shot-actions]');

  await p.close();
  await done(res);
});
