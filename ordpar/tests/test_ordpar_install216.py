# -*- coding: utf-8 -*-
"""Site decisions 216: NO INSTALL OFFER IN THE POP-UP OR IN A FRAME. A page in the pop-up's compact
mode (site decisions 191: `ordpar-compact` on `<html>`, or the visit's flag `sessionStorage`
`ordpar-popup` = `on`, which a page of the visit drawn without the class, such as Settings, still
carries), or any page inside a frame (`self !== top`: an older pop-up setup, a page embedding an
article), never shows
the install offer's bar and never makes the footer's install hint; the install event is still
cancelled, so the browser's own install bar never shows either, and nothing is written to the
device's record, so the offer is still whole for a later visit outside the pop-up.

What it pins (`ordpar/site/install.js`, run under bun or node in `test_ordpar_install68.py`'s
stand-in page; skipped when neither is on PATH):

* **The rules**: `mayOffer`'s fourth argument, compact, refuses the bar; `hintWanted` refuses the
  hint with `compact` set; both as before without it.
* **Through the event**: with the class on `<html>`, the event fired: cancelled, no bar, no record;
  with the visit's flag alone: the same; inside a frame, not compact: the same, and no hint; with
  none of them: the bar, as decisions 68 has it.

`ORDPAR_INSTALL_JS` points it at another copy of the script (the script before 216 fails: the bar
shown in compact mode). There is no browser half: the browser tests' headless Edge fires no install
event (tried on the live site and the local build, 2026-12-14), so no offer can show there either way.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_ordpar_install68 import HARNESS, SITE, _runner  # noqa: E402

INSTALL = os.environ.get("ORDPAR_INSTALL_JS") or os.path.join(SITE, "install.js")


def _run_js(body):
    runner = _runner()
    if not runner:
        raise unittest.SkipTest("no bun/node on PATH")
    tmp = tempfile.mkdtemp()
    try:
        script = os.path.join(tmp, "run.js")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write("const INSTALL = %s;\n" % json.dumps(INSTALL) + HARNESS
                     + "\n(async () => {\n" + body + "\n})();\n")
        res = subprocess.run([runner, script], capture_output=True, timeout=60)
        if res.returncode != 0:
            raise AssertionError(res.stderr.decode("utf-8", "replace"))
        return json.loads(res.stdout.decode("utf-8").strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class TheRules(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.out = _run_js(r"""
console.log(JSON.stringify({
  offerCompact: I.mayOffer(null, false, false, true),
  offerPlain: I.mayOffer(null, false, false, false),
  hintCompact: I.hintWanted({ touch: true, chromium: true, compact: true }),
  hintPlain: I.hintWanted({ touch: true, chromium: true })
}));
""")

    def test_no_offer_in_compact_mode(self):
        self.assertFalse(self.out["offerCompact"])
        self.assertTrue(self.out["offerPlain"])

    def test_no_hint_in_compact_mode(self):
        self.assertFalse(self.out["hintCompact"])
        self.assertTrue(self.out["hintPlain"])


class ThroughTheEvent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.out = _run_js(r"""
const res = {};
// the class on <html>, as the head script sets it for a pop-up address
document.documentElement.className = 'ordpar-js ordpar-compact';
let f = fire();
res.cls = { prevented: f.prevented, bar: !!bar(), rec: rec(), env: I.state().env.compact };
// the visit's flag alone (a page of the visit drawn without the class, such as Settings)
newPage(); newSession(); document.documentElement.className = 'ordpar-js';
sessionStorage.setItem('ordpar-popup', 'on');
f = fire();
res.flag = { prevented: f.prevented, bar: !!bar(), rec: rec() };
// inside a frame, not compact (an older pop-up setup, a page embedding an article)
newPage(); newSession(); localStorage.clear(); document.documentElement.className = 'ordpar-js';
globalThis.self = {}; globalThis.top = {};
f = fire();
res.frame = { prevented: f.prevented, bar: !!bar(), rec: rec(), env: I.state().env.framed,
              hint: I.hintWanted(Object.assign({}, I.state().env, { touch: true, chromium: true })) };
globalThis.self = globalThis.top = globalThis;
// neither: the offer as decisions 68 has it
newPage(); newSession(); localStorage.clear(); document.documentElement.className = 'ordpar-js';
f = fire();
res.plain = { prevented: f.prevented, bar: !!bar() };
console.log(JSON.stringify(res));
""")

    def test_the_class(self):
        self.assertEqual(self.out["cls"], {"prevented": True, "bar": False, "rec": None, "env": True})

    def test_the_visits_flag(self):
        self.assertEqual(self.out["flag"], {"prevented": True, "bar": False, "rec": None})

    def test_inside_a_frame(self):
        self.assertEqual(self.out["frame"], {"prevented": True, "bar": False, "rec": None, "env": True,
                                             "hint": False})

    def test_outside_the_pop_up(self):
        self.assertEqual(self.out["plain"], {"prevented": True, "bar": True})


if __name__ == "__main__":
    unittest.main()
