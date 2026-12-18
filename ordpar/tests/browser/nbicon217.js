// Site decisions 217: the header's Norwegian-only button (`shell.js` `nbIcon`) off by default, and
// never on a phone, whose header has no room for it.
//
// For one viewport (args.mobile: a phone, 390 x 844; else a computer, 1280 x 900), in a fresh context,
// on the article args.id:
//   none    — nothing stored: the buttons shown (`.ordpar-nbo-icon`), none
//   on      — `nbicon` stored "on": the buttons shown, with their wrappers' classes (a computer: the
//             one beside Favourites and Settings, `.ordpar-nbo-nav`; a phone: none)
//   noeq    — `nbicon` "on" and `nbonly` "on" (the English equivalents hidden, their default): the
//             switch's row (`.ordpar-direction`) shown or not, the buttons shown, and the room the
//             header holds for the row before the chrome comes (`.ordpar-header-inner::before`)
//   reset   — `nbicon` "on", then "Reset settings" pressed on /settings/: the article's buttons shown
//
// args: { mobile, id }
import { open, base, args, run, done, sleep } from './cdp.js';

const VISIBLE = sel => `[...document.querySelectorAll(${JSON.stringify(sel)})].filter(x => x.getClientRects().length && getComputedStyle(x).visibility !== 'hidden')`;
const STATE = `({ icons: ${VISIBLE('.ordpar-nbo-icon')}.map(x => x.className),
  row: ${VISIBLE('.ordpar-direction')}.length, cls: document.documentElement.className })`;
// the room held for the switch's row before the chrome comes: the stand-in's content with the chrome
// class taken off for a moment (the state of a page whose chrome has not come yet)
const ROOM = `(() => { const E = document.documentElement, had = E.classList.contains('ordpar-chrome');
  const inner = document.querySelector('.ordpar-header-inner');
  if (!inner) return '(no header)';
  E.classList.remove('ordpar-chrome');
  const c = getComputedStyle(inner, '::before').content;
  if (had) E.classList.add('ordpar-chrome');
  return c; })()`;

run(async () => {
  const p = await open(args.mobile ? { w: 390, h: 844, mobile: true } : { w: 1280, h: 900 });
  const page = base + '/bm-en/' + args.id + '/';
  const R = {};
  const at = async (store) => {
    await p.goto(page, 300);
    await p.eval(`localStorage.clear(); sessionStorage.clear(); ${store} true`);
    await p.goto(page, 900);
    return p.eval(STATE);
  };
  R.none = await at('');
  R.on = await at(`localStorage.setItem('nbicon', 'on');`);
  R.noeq = await at(`localStorage.setItem('nbicon', 'on'); localStorage.setItem('nbonly', 'on');`);
  R.noeq.room = await p.eval(ROOM);

  // "Reset settings" for a reader who had turned the button on: back to none
  await at(`localStorage.setItem('nbicon', 'on');`);
  await p.goto(base + '/settings/', 900);
  R.resetPressed = await p.eval(`(() => { const b = document.querySelector('.ordpar-settings-reset');
    if (!b) return false; b.click(); return true; })()`);
  await sleep(500);
  R.resetStored = await p.eval(`localStorage.getItem('nbicon')`);
  await p.goto(page, 900);
  R.reset = await p.eval(STATE);
  await done({ base, R });
});
