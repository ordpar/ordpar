// Every statement the receiver runs against D1 (SQLite). The daily work is done in SQL, on D1's
// side: a Cron Trigger has 10 ms of CPU on the Free plan, and time spent waiting on D1 does not
// count (Cloudflare, Workers limits § CPU time). The same strings run under bun:sqlite in the tests.

// Daily readers only (site decisions 104, 2026-11-30; migrations/0004_readers_only.sql): a visit
// stores one line per reader per day, the day and the day's code and nothing else, keyed by the
// two (WITHOUT ROWID: no order of arrival). A second visit with the same code that day stores
// nothing new. No minute, no page, no count of visits.
/** ?1 day, ?2 the day's code. */
export const INSERT_READER =
  'INSERT INTO reader_codes (day, code) VALUES (?1, ?2) ON CONFLICT (day, code) DO NOTHING';
/** ?1 the UTC hour ("2026-12-05T14", reports.js `hourOf`): that hour's count of page views, one
 *  more. Every accepted visit raises it, whether or not its code was already seen that day; it holds
 *  no code, no path and no minute (site decisions 104, 2026-11-30). */
export const COUNT_HOUR_VIEW =
  'INSERT INTO hourly_views (hour, views) VALUES (?1, 1) ON CONFLICT (hour) DO UPDATE SET views = views + 1';
export const INSERT_INSTALL =
  'INSERT INTO installs (day, n) VALUES (?1, 1) ON CONFLICT (day) DO UPDATE SET n = n + 1';

/** The finished days before ?1 (today) that still have reader lines: yesterday, normally, and any
 *  day a failed run left behind. */
export const DAYS_TO_COUNT = 'SELECT DISTINCT day FROM reader_codes WHERE day < ?1 ORDER BY day';
/** Every finished day before ?1: its number of readers is its number of lines. Added to any number
 *  already stored for the day, so a line that arrived after its day was counted is not lost. Run in
 *  one batch with DELETE_COUNTED, so a day is counted and its lines deleted together, or neither. */
export const COUNT_READERS = `INSERT INTO daily_readers (day, readers)
SELECT day, count(*) FROM reader_codes WHERE day < ?1 GROUP BY day
ON CONFLICT (day) DO UPDATE SET readers = readers + excluded.readers`;
/** The lines of every finished day before ?1, once counted: nothing needs them again. */
export const DELETE_COUNTED = 'DELETE FROM reader_codes WHERE day < ?1';

// "Report a mistake" (site decisions 166): migrations/0002_reports.sql.
/** ?1 day, ?2 article, ?3 build, ?4 category, ?5 text, ?6 reply, ?7 credit (the name to credit). */
export const INSERT_REPORT =
  'INSERT INTO reports (day, article, build, category, text, reply, credit) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)';
/** The open reports, newest first, at most ?1. */
export const OPEN_REPORTS =
  'SELECT id, day, article, build, category, text, reply, credit FROM reports WHERE done IS NULL ORDER BY id DESC LIMIT ?1';
/** Report ?1 closed on day ?2 (Done or Fixed, scripts/reports_page.py): its reply address and the
 *  name to credit deleted, the rest kept. */
export const REPORT_DONE =
  'UPDATE reports SET done = ?2, reply = NULL, credit = NULL WHERE id = ?1 AND done IS NULL RETURNING id';
/** The total cap's counts of an hour before ?1 deleted. */
export const CLEAR_HOURS = 'DELETE FROM report_hours WHERE hour < ?1';
/** One more report in hour ?1, from anyone; the hour's count so far. */
export const COUNT_HOUR = `INSERT INTO report_hours (hour, n) VALUES (?1, 1)
ON CONFLICT (hour) DO UPDATE SET n = n + 1 RETURNING n`;

// The readers' survey (site decisions 173): migrations/0003_surveys.sql. Its cap is the reports'
// (COUNT_HOUR above): one count per hour for reports and answers together.
/** ?1 day, ?2 the answers (JSON text), ?3 the follow-up address or name. */
export const INSERT_SURVEY = 'INSERT INTO surveys (day, answers, follow) VALUES (?1, ?2, ?3)';
/** The open sets of answers, newest first, at most ?1. */
export const OPEN_SURVEYS =
  'SELECT id, day, answers, follow FROM surveys WHERE done IS NULL ORDER BY id DESC LIMIT ?1';
/** Answers ?1 marked done on day ?2 (Robin's page): the follow-up address or name deleted, the
 *  answers kept. */
export const SURVEY_DONE =
  'UPDATE surveys SET done = ?2, follow = NULL WHERE id = ?1 AND done IS NULL RETURNING id';

// Robin's numbers (site decisions 229, 2026-12-18): GET /stats, for the Statistics tab of his
// /reports page, behind the reports' token. Every statement here only reads, and returns counts
// only: no code leaves the receiver, only `count(*)` of a day's lines. The same numbers as the
// Wrangler queries in ordpar/docs/receiver.md § Reading the numbers.
/** The first day the counting has anything for: the list of days starts no earlier. */
export const STATS_FIRST_DAY = `SELECT min(d) AS first FROM (
  SELECT min(day) AS d FROM daily_readers
  UNION ALL SELECT min(day) FROM reader_codes
  UNION ALL SELECT min(substr(hour, 1, 10)) FROM hourly_views)`;
/** The counted days from ?1 on: readers per day as the daily run stored them. */
export const STATS_DAY_READERS = 'SELECT day, readers FROM daily_readers WHERE day >= ?1';
/** The days from ?1 on that still have lines (today, and a day the daily run has not reached):
 *  the number of distinct codes, as the daily run would count them. */
export const STATS_DAY_LINES = 'SELECT day, count(*) AS readers FROM reader_codes WHERE day >= ?1 GROUP BY day';
/** Page views per day from ?1 on: the sum of the day's UTC hours. */
export const STATS_DAY_VIEWS = `SELECT substr(hour, 1, 10) AS day, sum(views) AS views FROM hourly_views
WHERE hour >= ?1 GROUP BY day`;
/** Per month: the average of the counted days' readers (rounded, as receiver.md's query) and how
 *  many days that is. */
export const STATS_MONTH_READERS = `SELECT substr(day, 1, 7) AS month, round(avg(readers)) AS avg_daily_readers,
count(*) AS days_counted FROM daily_readers GROUP BY month`;
/** Page views per month. */
export const STATS_MONTH_VIEWS = 'SELECT substr(hour, 1, 7) AS month, sum(views) AS views FROM hourly_views GROUP BY month';
/** Installs per month. */
export const STATS_MONTH_INSTALLS = 'SELECT substr(day, 1, 7) AS month, sum(n) AS installs FROM installs GROUP BY month';
// No hourly list: the tab gives page views per day only (Robin, 2026-12-18, site decisions 229).
