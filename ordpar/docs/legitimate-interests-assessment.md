# Counting readers: the legitimate-interests assessment

**In force from 2 December 2026, when the counting it describes began.**

Ordpar's receiver can count how many people read the site each day
([104](../../docs/decisions.md#d104)). The legal basis the privacy page gives for this is
legitimate interest (GDPR Article 6(1)(f)). That basis needs a written assessment in three steps:
is there a legitimate interest, is the processing needed for it, and do the readers' interests
weigh more. This is that assessment. How the receiver works is in [`receiver.md`](receiver.md);
what readers are told is in `ordpar/privacy.md`, published as `/privacy/`.

It covers the counting only. Reports of mistakes and the survey are sent by the reader on purpose
and have their own passages on the privacy page.

It does not answer a second question, which is separate from the GDPR: whether the page's script
may send these messages without consent under the Norwegian Electronic Communications Act
(ekomloven) § 3-15. That question was put to the regulator, Nkom, in a letter of 24 October 2026
and a reminder of 8 November 2026. No answer had come by 30 November 2026.

## What is processed

The page sends two kinds of message: a visit, which says only that a page was opened, and an
install of the offline app. Neither says which page, and no search is sent.

| What | Stored | For how long |
|---|---|---|
| The reader's IP address and the line of text the browser sends about itself | Not stored. Used in memory to make the day's code and to recognise robots. | — |
| One line per code per day: the day and the code, with no time and no page | Yes | Until the day is counted, shortly after midnight (UTC) |
| The number of readers per day | Yes | No end date |
| The number of page views per hour, with nothing about who or which page | Yes | No end date |
| The number of installs per day | Yes | No end date |

The day's code is made from the IP address and the browser's line of text with a secret that is
replaced every day and deleted five minutes after its day ends. While a code's line exists it is
personal data. The three kinds of number are counts and say nothing about any one reader.

The controller is Robin Fauskanger, a private person. Cloudflare runs the receiver and stores the
data as processor, in a database created in its EU jurisdiction. The key store for the daily
secret is created there too when the counting is switched on.

## 1. The interest

Ordpar is a free dictionary with no advertising and no income. The interest is knowing how many
people read it each day, and how much they read. Applications for funding ask how many people a
project reaches and how much they use it, and a count cannot be made backwards. The numbers also
tell us whether a change to the site lost readers.

The interest is lawful, real and specific, and it is stated on the privacy page.

## 2. Is the processing needed

- **A reader count needs some way to tell two readers apart for a day.** Page views alone are not
  readers. The ways we know: a cookie or stored identifier on the device (rejected: Ordpar sets
  none); a date stored in the browser (rejected: it stores something on the device for
  statistics); a third-party analytics service (rejected: a third party, and it counts by the same
  kind of code); putting Cloudflare in front of the whole site to count from page requests
  (rejected: it would pass every page request through Cloudflare). The daily code is what is
  left. It lasts one day, so there is no weekly or monthly count of readers, only daily ones.
- **Only one line per code per day is kept**, with no time and no page, and it is deleted as soon
  as the day is counted. Nothing less would give the count.
- **The page views per hour** are a plain number. They answer how much readers read, and an hour
  with an unusual number shows that a robot was counted.
- **What was built first and taken out.** The receiver was first built to record which pages were
  viewed and what was searched for. Both were removed before the counting was ever switched on:
  anything stored about what a reader looked up could, with deliberate work, be tied to an IP
  address through records Cloudflare keeps (below), and the interest does not need it.

We have not found a way to reach the result with less than this.

## 3. The balance

**What speaks for the reader's interests weighing less:**

- A reader of a website can expect it to count its visits.
- Nothing about what a reader looks up is sent or stored: no page and no search.
- Nothing is stored on the reader's device for the counting, and nothing stored there is read.
- The code cannot follow a reader from one day to the next, or to any other site, and its line is
  deleted within about a day.
- No profile is made, no decision about a reader is made, nothing is sold or shared, and there is
  no advertising.
- A reader can turn the sending off with one setting ("Send usage statistics"), and nothing is
  sent from a browser that signals Global Privacy Control or Do Not Track. The site works the same
  either way.
- The privacy page describes all of it, including where the count is inexact.

**What speaks for the reader's interests. Each point ends with what we have done about it, or
says that nothing can be done:**

- **Cloudflare's own request records.** Cloudflare keeps a record of each request to the
  receiver, with the IP address and the time, which we can see in our account for 32 days. We
  cannot switch them off or shorten them as far as we know. *What we did:* the messages carry no
  page and no search, so a record shows only that an IP address had the site open at a time. The
  company that serves the site's pages receives that and more for every page. We do not copy or
  use the records.
- **The 7-day restore history.** Cloudflare's database keeps every past minute of the last 7 days
  restorable, and this cannot be turned off. Set beside the request records, it could tie a day's
  code to an IP address for those 7 days. *What we did:* nothing with a time or a page is stored,
  a code's line is deleted every night, and the daily secret is kept in a separate store, not in
  the database. So the most the two together could show is what the request records show
  already. We do not put them together.
- **A reader is not asked first.** A reader who never opens Settings or the privacy page is
  counted without having chosen it. *What we did:* one setting turns the sending off, a browser
  that signals Global Privacy Control or Do Not Track sends nothing, and the privacy page
  describes all of it. *What is left:* nothing short of asking first removes this point. Whether
  the law requires asking first is the question put to Nkom, which is not answered.
- **A pop-up dictionary does not see the setting** unless its address is copied again after the
  setting is turned off. *What we did:* the privacy page tells the reader how. That informs the
  reader; it does not fix it, and we know no fix, since the pop-up's frame cannot read the site's
  stored settings.

**The result.** The interest is modest and the intrusion is small: a number of readers per day
and a number of page views per hour, with no identity, nothing about what anyone read, and no
line kept past the day's count. On balance the reader's interests do not override ours, provided
the safeguards above stay in place.

## When this is read again

Before any change to what the receiver collects, how long it keeps it, or who handles it; when
Nkom or Datatilsynet says something that bears on it; and otherwise once a year. A reader may ask
for this assessment by writing to the address on the privacy page.
