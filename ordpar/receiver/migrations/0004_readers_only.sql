-- Daily readers only (site decisions 104, 2026-11-30). Applied with
--   wrangler d1 migrations apply ordpar-events --remote      (on Robin's go; --local for tests)
-- which applies this file alone on a database that has 0001 to 0003. What each table holds and how
-- long: ordpar/docs/receiver.md.
--
-- The counting no longer takes searches, suggestions chosen or page addresses, keeps no minute,
-- and counts page views only per UTC hour (`hourly_views`, below: a number with nothing about who
-- or which page). So the tables 0001 made for the rest are dropped: the page views (`views`), the
-- daily totals of views and readers with the pace rule's columns (`daily_views`), the counts per
-- page (`daily_paths`), the searches (`searches`) and the searches kept as counts
-- (`search_kept`). Their indexes go with them. All are empty on the live database: the counting
-- has been off since it was created. `installs`, the reports and the
-- survey are untouched.

DROP TABLE IF EXISTS views;
DROP TABLE IF EXISTS view_codes;          -- made only by an earlier draft of this file, never deployed
DROP TABLE IF EXISTS daily_views;
DROP TABLE IF EXISTS daily_paths;
DROP TABLE IF EXISTS searches;
DROP TABLE IF EXISTS search_kept;

-- One line per reader per day: the UTC day and the day's scrambled code, nothing else. Keyed by
-- the two, so a second visit with the same code that day stores nothing new, and WITHOUT ROWID, so
-- the rows sit in the key's order and keep no order of arrival. No minute, no page, no count of
-- visits. The daily run counts a finished day's lines and deletes them in the same batch.
CREATE TABLE IF NOT EXISTS reader_codes (
  day TEXT NOT NULL,
  code TEXT NOT NULL,
  PRIMARY KEY (day, code)
) WITHOUT ROWID;

-- The number of readers each day: the number of that day's lines, made by the daily run. Kept.
CREATE TABLE IF NOT EXISTS daily_readers (
  day TEXT PRIMARY KEY,
  readers INTEGER NOT NULL
) WITHOUT ROWID;

-- The number of page views in each UTC hour (site decisions 104, 2026-11-30): one row per hour,
-- keyed by the hour as text ("2026-12-05T14"), holding only the count, raised by one for every
-- visit the receiver accepts (a second visit by a code already seen that day included). No code,
-- no path, no minute; WITHOUT ROWID, so no order of arrival. Written in one batch with the reader
-- line. Kept with no end date; the daily run does not touch it. Nothing corrects it for robots.
CREATE TABLE IF NOT EXISTS hourly_views (
  hour TEXT PRIMARY KEY,
  views INTEGER NOT NULL
) WITHOUT ROWID;
