// Site decisions 229 (Robin, 2026-12-18): Robin's /reports page with three tabs — Reports, Survey
// answers, Statistics — in a browser, served by scripts/serve.py and reading the receiver's stand-in
// (args: none; ORDPAR_BASE is serve.py's address). The test seeds one open report, one open set of
// survey answers and a few days of counts.
//
// args.mode 'page' (default): the tabs as loaded (Reports chosen, the hash #reports, the counts in
// the labels, the other panels hidden, nothing of the statistics read yet); Statistics opened by a
// click (the hash #stats, its tables drawn, today's row marked so far, the installs' total, the note; no hourly table: page views per day only);
// a reload lands on Statistics; /reports#surveys lands on the survey's tab, with its answers there
// and not in the reports' tab; the arrow keys move between tabs.
// args.mode 'dead': the access file names a receiver that does not answer: the tab says so.
import { open, base, args, run, done, sleep } from './cdp.js';

async function until(p, expr, ms = 10000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    if (await p.eval(expr)) return true;
    await sleep(100);
  }
  return false;
}

const TABS = `[...document.querySelectorAll('[role=tab]')].map(b => ({ id: b.id, text: b.textContent,
  selected: b.getAttribute('aria-selected'), tabIndex: b.tabIndex }))`;
const PANELS = `Object.fromEntries([...document.querySelectorAll('[role=tabpanel]')].map(p => [p.id, !p.hidden]))`;

run(async () => {
  const p = await open();
  const R = {};
  if (args.mode === 'dead') {
    await p.goto(base + '/reports#stats');
    await until(p, `document.getElementById('ststate').textContent !== 'Loading …' && document.getElementById('ststate').textContent !== ''`);
    R.dead = await p.eval(`({ text: document.getElementById('ststate').textContent,
      cls: document.getElementById('ststate').className, tables: document.querySelectorAll('#stats table').length })`);
    return done(R);
  }
  await p.goto(base + '/reports');
  await until(p, `/\\(/.test(document.getElementById('tab-surveys').textContent)`);
  R.loaded = await p.eval(`({ hash: location.hash, tabs: ${TABS}, panels: ${PANELS},
    statsDrawn: document.getElementById('stats').childElementCount, ststate: document.getElementById('ststate').textContent,
    reportsInReports: document.querySelectorAll('#panel-reports li.report').length,
    surveysInReports: document.querySelectorAll('#panel-reports li.survey').length,
    surveysInSurveys: document.querySelectorAll('#panel-surveys li.survey').length })`);
  // Statistics by a click
  await p.eval(`document.getElementById('tab-stats').click()`);
  await until(p, `!!document.getElementById('stats-days')`);
  R.stats = await p.eval(`({ hash: location.hash, tabs: ${TABS}, panels: ${PANELS},
    ststate: document.getElementById('ststate').textContent,
    days: [...document.querySelectorAll('#stats-days tbody tr')].slice(0, 3).map(tr => ({
      sofar: tr.classList.contains('sofar'), cells: [...tr.children].slice(0, 4).map(td => td.textContent),
      bar: tr.querySelector('td.bar span') ? tr.querySelector('td.bar span').style.width : null })),
    dayRows: document.querySelectorAll('#stats-days tbody tr').length,
    months: [...document.querySelectorAll('#stats-months tbody tr')].map(tr => [...tr.children].slice(0, 5).map(td => td.textContent)),
    installs: document.getElementById('stats-installs').textContent,
    note: document.getElementById('stats-what').textContent,
    noteVisible: document.getElementById('stats-what').offsetParent !== null,
    hourly: document.querySelectorAll('#panel-stats details, #panel-stats table').length })`);
  // a reload lands on the tab in the hash
  await p.reload();
  await until(p, `!!document.getElementById('stats-days')`);
  R.reloaded = await p.eval(`({ hash: location.hash, panels: ${PANELS}, drawn: !!document.getElementById('stats-days') })`);
  // the survey's tab from the address, in a fresh load (not a hash change within the page)
  await p.goto('about:blank', 50);
  await p.goto(base + '/reports#surveys');
  await until(p, `document.querySelectorAll('#slist li').length > 0`);
  R.surveys = await p.eval(`({ hash: location.hash, panels: ${PANELS}, items: document.querySelectorAll('#slist li').length,
    statsRead: document.getElementById('ststate').textContent })`);
  // the arrow keys
  await p.eval(`document.getElementById('tab-surveys').focus()`);
  await p.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39 });
  await p.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39 });
  await sleep(200);
  R.keys = await p.eval(`({ hash: location.hash, focused: document.activeElement.id, panels: ${PANELS} })`);
  done(R);
});
