// Site decisions 104: our own browser tests are never counted. The harness's Edge must report that
// it is driven by automation (`navigator.webdriver` true), on a computer and on a phone, so that
// `events.js` stays quiet ('webdriver') whenever the counting is on.
//
// args: { path: '/' | '/bm-en/24627/' ... }
// Result: { cases: [{ device, webdriver, quiet }] } — `quiet` is `ordparEvents.quiet()` on the page
//   ('off' while the counting is off; 'webdriver' once it is on), or null where events.js is absent.
import { open, base, args, run, done } from './cdp.js';

run(async () => {
  const out = [];
  for (const mobile of [false, true]) {
    const p = await open(mobile ? { w: 390, h: 844, mobile: true } : {});
    await p.goto(base + (args.path || '/'), 600);
    const r = await p.eval(`({ webdriver: navigator.webdriver === true,
      quiet: window.ordparEvents && typeof window.ordparEvents.quiet === 'function' ? window.ordparEvents.quiet() : null })`);
    out.push({ device: mobile ? 'phone' : 'computer', webdriver: r.webdriver, quiet: r.quiet });
  }
  await done({ cases: out });
});
