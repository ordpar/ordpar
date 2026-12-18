# -*- coding: utf-8 -*-
"""Site decisions 26, 104 (2026-10-23; narrowed 2026-11-30 to daily readers only): the receiver, `ordpar/receiver/` — a Cloudflare Worker.
Brief: `docs/sessions/2026-09-19-ordpar-site-review/evidence/brief-receiver-26-62-104-2026-10-23.md`
§ 1, § 4. Its tests are `ordpar/receiver/test/receiver.test.js`, run here under `bun test` with no
network (they need bun itself, for `bun:sqlite`; skipped, with the reason printed, without it). They
need nothing installed: Wrangler (`ordpar/receiver/node_modules`) is not used.

What they pin (the file's own `describe` blocks):

* **validation** (`src/rules.js` `parseEvent`): two kinds, a visit (`view`) and an install, each
  its kind and nothing else, any other field dropped (site decisions 104, 2026-11-30: daily readers
  only); the search messages of the earlier design (`hit`, `miss`, `pick`) and anything else not an
  event, a 400; the origins (ordpar.no; 127.0.0.1 only with `ALLOW_LOCAL`); the UTC day, no minute;
* **the bot lists** (layers 2 and 5): ordinary browsers pass, crawlers, headless browsers and an
  empty browser name do not; the big clouds are data centres, Norwegian home and mobile networks
  and the privacy relays (Cloudflare, Akamai, Fastly) are not; each list names its source and
  commit; the crawler check stays well inside the 10 ms CPU budget;
* **the daily code** (104): one code per address and browser a day, another the next day; the
  HMAC-SHA-256 vector; the secret made once, expiring five minutes after its day, yesterday's
  deleted and tomorrow's made by the daily run;
* **the endpoint**: 204 with no body and CORS for ordpar.no; a visit stored as exactly one line, the
  day and the code, the address and browser name nowhere in the database; a second visit with the
  same code that day stores no new line but raises the UTC hour's count of page views
  (`hourly_views`: three visits in one hour, 3; two hours, two rows; nothing refused or dropped
  raises it; one batch with the reader line); a search message refused (400) and nothing stored; an
  install a count per day with no code (and no secret read); a request with `Sec-GPC: 1` answered
  204 and nothing stored (decisions 104); bots stored nowhere; anything else a 400 with no body; a
  body over 512 bytes refused in bytes, chunked included;
* **the stored shape** (`migrations/0004_readers_only.sql`): the counting's tables exactly
  `reader_codes` (day, code), `daily_readers` (day, readers), `hourly_views` (hour, views) and
  `installs` (day, n); no table of the counting with a column that could hold a path, a query, a
  word or a minute, and only `reader_codes` with a code (the reports and the survey apart); the reader lines in no order of arrival (`WITHOUT ROWID`, the key's order);
* **the daily run** (in SQL, as on D1): every finished day's readers are its lines, stored in
  `daily_readers`, and its lines deleted in the same batch; today left alone; nothing doubled by a
  second run; a line that arrives for a day already counted added to it; the secret rotated;
* **the configuration** (`wrangler.jsonc`): Workers Logs, traces and Logpush off; one daily Cron
  Trigger; local origins off; the two bindings; no `console` call in the Worker.

Since site decisions 166 (2026-11-05) the same run takes `test/report.test.js` too: `POST /report`
accepted and refused (origin, method, size, the trap, the rate), the stored fields with no address
or browser name, Robin's `GET /reports` and `POST /reports/<id>/done` with and without the token,
Done deleting the reply address; and the counting's own switch `COUNTING` ("0" as configured: `/e`
not served, nothing counted). `test/receiver.test.js` runs with the counting on.
"""
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECEIVER = os.path.join(ROOT, "ordpar", "receiver")


@unittest.skipUnless(shutil.which("bun"), "bun is not on PATH (the receiver's tests use bun:sqlite)")
class ReceiverTests(unittest.TestCase):

    def test_bun_test(self):
        res = subprocess.run([shutil.which("bun"), "test", "./test/"], cwd=RECEIVER,
                             capture_output=True, timeout=180)
        out = (res.stdout + res.stderr).decode("utf-8", "replace")
        self.assertEqual(res.returncode, 0, out)
        self.assertIn(" 0 fail", out)
        self.assertNotIn(" 0 pass", out)


if __name__ == "__main__":
    unittest.main()
