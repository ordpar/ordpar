// Site decisions 204: the player chooses a recording by speed. A text has a clip recorded at 90% of
// the voice's usual pace, one at 80%, or both; Normal (`audiospeed` recorded) plays the 90% clip,
// else the 80%; Slower (`90`) the 80% clip, else the 90%; every clip at 1 (site decisions 213).
//
// For one viewport (args.mobile: a phone, pressed by touch; else a computer, by the mouse), in a
// fresh context, for each text of args.texts ({id, key, kind}) under each speed:
//   icon     the article page has a button for the text (its `_keys[0]` the text)
//   which    `ordparAudio.which(id, key)`: the clip a press would play and its rate, read from the
//            script's own state without playing
//   press    the button pressed (the browser is muted, `--mute-audio`): the clip asked for and the
//            element's `playbackRate` and `preservesPitch` (`ordparAudio.last()`); then stopped
// and on /settings/: the speed's two radios and their words; For learners pressed, the speed it
// stores. With args.shot (a file path): a picture of the Audio group, opened.
//
// args: { mobile, texts: [{id, key, kind}], shot? }   Result: { base, cases: {...} }
import { writeFileSync } from 'fs';
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

// the button voicing `key`: its key the text, or (site decisions 156) a key in order (`#<n>`) on a
// text that reads `key` — a headword's spelling before it, an example's quote around it
const SPOKEN = `(b => { const k = (b._keys || [])[0] || ''; if (k.charAt(0) !== '#') return k;
  let l = b.previousElementSibling; while (l && !l.classList.contains('ordbok-lemma')) l = l.previousElementSibling;
  const el = b.closest('.ordpar-hw') ? l : b.parentNode; if (!el) return k;
  const c = el.cloneNode(true);
  c.querySelectorAll('.ordpar-play, .ordbok-exexpl, .sr-only, .ordpar-visually-hidden, .ordbok-xpeek, .ordpar-level').forEach(x => x.remove());
  return c.textContent.replace(/\\s+/g, ' ').trim(); })`;
const FIND = key => `[...document.querySelectorAll('.ordpar-article button.ordpar-play')]
  .filter(b => !b.closest('.ordbok-xmini') && b._keys && ${SPOKEN}(b) === ${JSON.stringify(key)} && b.getClientRects().length)[0]`;

async function press(p, key) {
  const c = await p.eval(`(() => { const b = ${FIND(key)}; if (!b) return null;
    b.scrollIntoView({ block: 'center' }); return true; })()`);
  if (!c) return false;
  await p.frames();
  const at = await p.eval(`(() => { const r = ${FIND(key)}.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
  return true;
}

async function tap(p, sel) {
  const at = await p.eval(`(() => { const b = document.querySelector(${JSON.stringify(sel)});
    if (!b) return null; b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (!at) return false;
  if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
  await sleep(250);
  await p.frames();
  return true;
}

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const cases = { texts: {} };
  for (const t of args.texts) {
    const out = {};
    for (const speed of ['recorded', '90']) {
      await p.goto(base + '/bm-en/' + t.id + '/', 400);
      await p.eval(`localStorage.setItem('audiospeed', ${JSON.stringify(speed)}); true`);
      await p.reload(600);
      await until(p, `!!(${FIND(t.key)})`, 10000);
      const r = { icon: await p.eval(`!!(${FIND(t.key)})`) };
      // the button's own names (in order for a page marked by structure, site decisions 156), as a press reads them
      r.value = await p.eval(`(async () => { const b = ${FIND(t.key)}; if (!b || !window.ordparAudio) return null; const e = await (b._pos ? ordparAudio.ordered(b._id) : ordparAudio.names(b._id)); return e ? (e[b._keys[0]] || null) : null; })()`);
      r.which = await p.eval(`(async () => { const b = ${FIND(t.key)}; return b && window.ordparAudio && ordparAudio.which ? await ordparAudio.which(b._id, b._keys[0], !!b._pos) : null; })()`);
      if (r.icon && await press(p, t.key)) {
        await until(p, `(() => { const l = window.ordparAudio && ordparAudio.last(); return !!l && l.readyState >= 1; })()`, 8000);
        const l = await p.eval(`(window.ordparAudio && ordparAudio.last()) || null`);
        r.press = l ? { src: l.src, playbackRate: l.playbackRate, preservesPitch: l.preservesPitch } : null;
        await p.eval(`window.ordparAudio && ordparAudio.stop(), true`);
      }
      out[speed] = r;
    }
    cases.texts[t.kind] = out;
  }
  await p.eval(`localStorage.removeItem('audiospeed'); true`);

  // ---------------------------------------------------------------- the settings page
  await p.goto(base + '/settings/', 600);
  await until(p, `!!document.querySelector('input[data-key="audiospeed"]')`, 8000);
  cases.radios = await p.eval(`[...document.querySelectorAll('input[data-key="audiospeed"]')].map(i => {
    const l = i.closest('label') || document.querySelector('label[for="' + i.id + '"]');
    return { value: i.value, checked: i.checked, words: l ? l.textContent.replace(/\\s+/g, ' ').trim() : null };
  })`);
  if (args.shot) {
    await p.eval(`(() => { const d = document.querySelector('input[data-key="audiospeed"]').closest('details'); if (d) d.open = true; return true; })()`);
    await sleep(200);
    const box = await p.eval(`(() => { const i = document.querySelector('input[data-key="audiospeed"]');
      const g = i.closest('details') || i.closest('fieldset'); g.scrollIntoView({ block: 'start' });
      const r = g.getBoundingClientRect(); return { x: r.left + scrollX - 8, y: r.top + scrollY - 8, w: r.width + 16, h: r.height + 16 }; })()`);
    await p.frames();
    const { data } = await p.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
      clip: { x: Math.max(0, box.x), y: Math.max(0, box.y), width: box.w, height: box.h, scale: 1 } });
    writeFileSync(args.shot, Buffer.from(data, 'base64'));
    cases.shot = args.shot;
  }
  await tap(p, 'button[data-preset="learners"]');
  cases.learners = await p.eval(`({ stored: localStorage.getItem('audiospeed'),
    effective: window.ordparShell ? ordparShell.getSetting('audiospeed') : null,
    checked: (document.querySelector('input[data-key="audiospeed"]:checked') || {}).value || null })`);
  await tap(p, 'button[data-preset="default"]');
  cases.dflt = await p.eval(`window.ordparShell ? ordparShell.getSetting('audiospeed') : null`);
  await done({ base, cases });
});
