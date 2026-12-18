/*! Ordpar — the messages a page sends to our receiver (site decisions 26, 104).
 *
 *   window.ordparEvents = {
 *     view(),                    // started on load: one visit, sent once the page has been visible
 *                                // VISIBLE_MS, or at the first scroll, tap or key — whichever comes
 *                                // first (104, layer 4). It carries its kind and nothing else: no
 *                                // path, no query, no language.
 *     install(),                 // the offline app installed (install.js, `appinstalled`)
 *     quiet(), message(type), RECEIVER
 *   }
 *
 * TWO KINDS ONLY (site decisions 104, narrowed 2026-11-30: daily readers only): a visit and an
 * install. No search, no suggestion chosen and no page address is ever sent; the receiver refuses
 * any other kind (ordpar/receiver/src/rules.js `parseEvent`).
 *
 * SENDS NOTHING when the receiver's address is empty (the default: a build without it sends
 * nothing and works the same), when the browser is driven by automation (`navigator.webdriver`:
 * our own browser tests, 103 — layer 3), when it is offline (the installed app online sends as
 * the website does, and the privacy page says so), when the reader has turned off "Send usage
 * statistics" in Settings (the setting `stats` = off, decisions 104: one switch for all), or when
 * the reader asks not to be tracked — Global Privacy Control or Do Not Track (104's box, item 2).
 * No retry and no queue: a message that fails is lost.
 *
 * No identifier of any kind: nothing is written to storage here and one thing is read — the
 * reader's own choice, `stats` (`STATS_KEY`), read at every message so a change applies at once;
 * "Delete stored data" and "Reset settings" remove it, which is On again. The message holds only
 * its kind, it goes without cookies (`credentials: 'omit'`) and without the page's address
 * (`referrerPolicy: 'no-referrer'`). The receiver: ordpar/receiver/; what it keeps:
 * ordpar/docs/receiver.md; the words for readers: ordpar/privacy.md.
 */
(function (global) {
  'use strict';

  /* THE RECEIVER'S ADDRESS — the one place in the site's code. Empty: nothing is ever sent.
   * On go-live: the Worker's address and its endpoint, "https://ordpar-receiver.ordpar.workers.dev/e". */
  var RECEIVER = 'https://ordpar-receiver.ordpar.workers.dev/e';

  var VISIBLE_MS = 2000;   // 104, layer 4: "visible about 2 seconds"

  var nav = global.navigator || {};
  var doc = global.document;
  // the setting "Send usage statistics" (shell.js SETTINGS `stats`, on | off, default on)
  var STATS_KEY = 'stats';

  /** Whether the reader turned the sending off in Settings. */
  function optedOut() {
    // site decisions 146: an Off carried in a pop-up's address counts too (the head script's
    // `ordparRead`: the visit's value, else the saved one)
    if (typeof global.ordparRead === 'function') { return global.ordparRead(STATS_KEY) === 'off'; }
    try { return global.localStorage.getItem(STATS_KEY) === 'off'; } catch (e) { return false; }
  }

  /** Why nothing may be sent now, or '' when it may. */
  function quiet() {
    if (!api.RECEIVER) { return 'off'; }
    if (nav.webdriver) { return 'webdriver'; }
    if (optedOut()) { return 'optout'; }
    if (nav.onLine === false) { return 'offline'; }
    if (nav.globalPrivacyControl === true) { return 'gpc'; }
    var dnt = nav.doNotTrack || global.doNotTrack || nav.msDoNotTrack;
    if (dnt === '1' || dnt === 'yes') { return 'dnt'; }
    if (typeof global.fetch !== 'function') { return 'nofetch'; }
    return '';
  }

  /** The message for one kind: its kind and nothing else; null for any other kind. */
  function message(type) {
    return type === 'view' || type === 'install' ? { type: type } : null;
  }

  /** Send one message, or nothing. -> true when it was handed to the browser. */
  function send(type) {
    var m = message(type);
    if (!m || api.quiet()) { return false; }
    try {
      global.fetch(api.RECEIVER, {
        method: 'POST',
        body: JSON.stringify(m),                       // text/plain: no preflight
        keepalive: true,
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        cache: 'no-store'
      }).catch(function () { /* lost: no retry */ });
      return true;
    } catch (e) { return false; }
  }

  /* -------------------------------------------------------- the visit */

  var viewed = false;
  function view() {
    if (viewed || api.quiet() || !doc) { return; }
    var timer = null;
    var events = ['scroll', 'pointerdown', 'keydown'];
    function stop() {
      if (timer !== null) { global.clearTimeout(timer); timer = null; }
    }
    function fire() {
      if (viewed) { return; }
      if (doc.visibilityState && doc.visibilityState !== 'visible') { return; }
      viewed = true;
      stop();
      events.forEach(function (t) { global.removeEventListener(t, fire, true); });
      doc.removeEventListener('visibilitychange', watch);
      send('view');
    }
    function watch() {
      stop();
      if (!viewed && (!doc.visibilityState || doc.visibilityState === 'visible') && !doc.prerendering) {
        timer = global.setTimeout(fire, VISIBLE_MS);
      }
    }
    events.forEach(function (t) { global.addEventListener(t, fire, { capture: true, passive: true }); });
    doc.addEventListener('visibilitychange', watch);
    if (doc.addEventListener && 'onprerenderingchange' in doc) { doc.addEventListener('prerenderingchange', watch); }
    watch();
  }

  var api = {
    RECEIVER: RECEIVER,
    VISIBLE_MS: VISIBLE_MS,
    quiet: quiet,
    message: message,
    view: view,
    install: function () { return send('install'); }
  };

  global.ordparEvents = api;
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
  view();
}(typeof globalThis !== 'undefined' ? globalThis : this));
