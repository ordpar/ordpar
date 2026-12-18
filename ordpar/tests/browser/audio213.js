// Site decisions 213: the browser never changes a clip's speed. Normal (`audiospeed` recorded) plays
// a text's 90% clip, else its 80% clip; Slower (`90`) the 80% clip, else the 90%; every clip at
// rate 1 under both.
//
// For one viewport (args.mobile: a phone, pressed by touch; else a computer, by the mouse), in a
// fresh context, for each place of args.places ({name, url, id, link?}) under each speed: the page at
// `url` opened, and with `link` the small article on article `link` opened on it (a click dispatched
// on its cross-reference, as audio159.js opens one); then among the icons of article `id` there
// (in the small article's box with `link`, else in the page's articles, outside any small article)
// the first of each kind, read from the button's own names (in order, site decisions 156, or by
// text) as a press reads them: `both` (`"<h90>,<h80>"`), `only90` (a plain hex), `only80`
// (`",<h80>"`). Each is pressed (the browser is muted):
//   value    the button's names-file value
//   which    `ordparAudio.which`: the clip a press would play and its rate
//   play     each `play()` the press made, caught on `HTMLMediaElement.prototype.play`: the
//            element's `src`, `playbackRate` and `defaultPlaybackRate` at that moment
//   last     `ordparAudio.last()`'s `src` and `playbackRate` after the press
//
// The audio Worker is never reached: every request to it is intercepted (the DevTools `Fetch`
// domain, as soundrest170.js does) and answered by a stand-in of a few bytes, which fails to
// decode; the rate is read as the press sets it, before the stand-in fails. So a run costs none of
// the Worker's daily requests. `requests` counts the intercepted ones.
//
// args: { mobile, places: [{name, url, id, link?}] }   Result: { base, cases: {...} }
import { open, base, args, run, done, sleep } from './cdp.js';

const WORKER = 'https://ordpar-audio.ordpar.workers.dev/';

async function until(p, expr, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await p.eval(expr)) return true; } catch (e) { /* a navigation in between */ }
    await sleep(100);
  }
  return false;
}

// every play() of a media element, with the rate it starts at
const HOOK = `(() => { window.__plays = []; const P = HTMLMediaElement.prototype, play = P.play;
  P.play = function () { window.__plays.push({ src: this.src, playbackRate: this.playbackRate,
    defaultPlaybackRate: this.defaultPlaybackRate }); return play.apply(this, arguments); }; })();`;

// the icons of article `id` in the scope: a small article's box, or the page outside any box
const BUTTONS = (id, mini) => `[...document.querySelectorAll(${JSON.stringify(mini
  ? '.ordbok-xmini .ordpar-fmini button.ordpar-play' : '.ordpar-article button.ordpar-play')}`
  + `)].filter(b => b._id === ${id} && ${mini ? 'true' : "!b.closest('.ordbok-xmini')"} && b.getClientRects().length)`;

// each button's value as a press reads it, its kind, and its place in the list
const KINDS = (id, mini) => `(async () => { const bs = ${BUTTONS(id, mini)}, out = [];
  for (let i = 0; i < bs.length; i++) { const b = bs[i];
    const e = await (b._pos ? ordparAudio.ordered(b._id) : ordparAudio.names(b._id));
    const v = e ? (e[b._keys[0]] || '') : '';
    const kind = !v ? null : v.charAt(0) === ',' ? 'only80' : v.indexOf(',') > 0 ? 'both' : 'only90';
    out.push({ i, v, kind, key: b._keys[0] }); }
  return out; })()`;

async function press(p, id, mini, i) {
  const ok = await p.eval(`(() => { const b = ${BUTTONS(id, mini)}[${i}]; if (!b) return false;
    b.scrollIntoView({ block: 'center' }); return true; })()`);
  if (!ok) return false;
  await p.frames();
  const at = await p.eval(`(() => { const r = ${BUTTONS(id, mini)}[${i}].getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (args.mobile) await p.tap(at.x, at.y); else await p.click(at.x, at.y);
  return true;
}

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const requests = [];
  const BODY = Buffer.from('ID3\x03\x00\x00\x00\x00\x00\x00').toString('base64');
  p.on(m => {
    if (m.method !== 'Fetch.requestPaused') return;
    const url = m.params.request.url;
    if (url.indexOf(WORKER) === 0) {
      requests.push(url);
      p.send('Fetch.fulfillRequest', { requestId: m.params.requestId, responseCode: 200, body: BODY,
        responseHeaders: [{ name: 'Content-Type', value: 'audio/mpeg' },
          { name: 'Access-Control-Allow-Origin', value: '*' }] }).catch(() => {});
      return;
    }
    p.send('Fetch.continueRequest', { requestId: m.params.requestId }).catch(() => {});
  });
  await p.send('Fetch.enable', { patterns: [{ urlPattern: WORKER + '*' }] });
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source: HOOK });

  const cases = {};
  for (const pl of args.places) {
    const out = {};
    for (const speed of ['recorded', '90']) {
      await p.goto(base + pl.url, 400);
      await p.eval(`localStorage.setItem('audiospeed', ${JSON.stringify(speed)}); true`);
      await p.reload(600);
      const mini = !!pl.link;
      if (mini) {
        const LINK = `main .ordpar-article a.ordbok-xword[href^="/bm-en/${pl.link}/"]`;
        await until(p, `!!document.querySelector(${JSON.stringify(LINK)})`);
        await p.eval(`(() => { const a = document.querySelector(${JSON.stringify(LINK)}); a.scrollIntoView({ block: 'center' });
          a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, button: 0 })); return true; })()`);
        await until(p, `!!document.querySelector('.ordbok-xmini .ordpar-fmini:not([aria-busy]) button.ordpar-play')`, 10000);
        await sleep(300);
      } else {
        await until(p, `${BUTTONS(pl.id, false)}.length > 0`, 10000);
      }
      const all = await p.eval(KINDS(pl.id, mini));
      const r = { icons: all.length, kinds: {} };
      for (const kind of ['both', 'only90', 'only80']) {
        const b = all.find(x => x.kind === kind);
        if (!b) { r.kinds[kind] = null; continue; }
        const k = { value: b.v, key: b.key };
        k.which = await p.eval(`(async () => { const b = ${BUTTONS(pl.id, mini)}[${b.i}];
          return b && ordparAudio.which ? await ordparAudio.which(b._id, b._keys[0], !!b._pos) : null; })()`);
        await p.eval(`window.__plays.length = 0; true`);
        if (await press(p, pl.id, mini, b.i)) {
          await until(p, `window.__plays.length > 0`, 8000);
          await sleep(150);
          k.play = await p.eval(`window.__plays.slice()`);
          k.last = await p.eval(`(() => { const l = window.ordparAudio && ordparAudio.last();
            return l ? { src: l.src, playbackRate: l.playbackRate } : null; })()`);
          await p.eval(`window.ordparAudio && ordparAudio.stop(), true`);
        }
        if (mini) k.stillOpen = await p.eval(`!!document.querySelector('.ordbok-xmini .ordpar-fmini')`);
        r.kinds[kind] = k;
      }
      out[speed] = r;
    }
    cases[pl.name] = out;
  }
  await p.eval(`localStorage.removeItem('audiospeed'); true`);
  cases.requests = requests.length;
  await done({ base, cases });
});
