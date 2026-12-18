<!-- The Anki deck's change list (decisions 177: a page for the Anki deck, the natural
extension of the change lists, and a change doc in the same style as theirs), beside the
site's (changes.md) and the dictionary's (library-changes.md); its public page is the site's to build
(asked of the site session 2026-11-07). One dated entry per release of the deck, newest first, in plain words
for readers, written by the deck session when the release is shared on AnkiWeb, from the build's own counts
(build.json), never typed from memory: what changed on the cards and in the word list, which deck it reached,
nothing internal, no decision numbers. Planned work is not listed here (the AnkiWeb pages' "Under development"
said what was coming until Robin dropped it from the descriptions, 2026-12-12). The entries up to 2026-10-25 are the AnkiWeb page's own "Updates", rewritten in this list's form with
nothing added.
Drafted 2026-11-07 by the deck-release session. -->

# Changes to the Ordpar Anki decks

What has changed in Ordpar's Anki decks, newest first. AnkiWeb doesn't tell you when a deck you downloaded is updated, so this list does. Each entry says which deck it reached:

- **Ordpar: Norwegian Core Vocabulary**, the words in one deck, sorted into levels ([on AnkiWeb](https://ankiweb.net/shared/info/1906319472)).
- **6000 Most Frequent Norwegian Words**, in two parts on AnkiWeb ([Part 1](https://ankiweb.net/shared/info/1989661164), [Part 2](https://ankiweb.net/shared/info/879167685)), with the same cards.

How to update is on each deck's AnkiWeb page. Changes to the dictionary itself have their own list: [Changes to the dictionary](https://ordpar.no/dictionary-changes/).

## 2026-12-14

**Both decks:**

- **Every Hint sentence read, and the poor ones left out.** All of the Hint's 20,484 sentences
  were read, and about 1,380 of them are no longer in the Hint: sentences where the
  word has a sense far from the card's, an idiom that says it another way in English, words
  well above the card's level, too little context to recall the word from, a blank on the
  wrong English word, or English that reads awkwardly (that English is being revised in the
  dictionary). Where a sentence was in doubt, it went: a missing hint is better than a
  misleading one.
- **Only the main meanings.** The Hint now takes its sentences only from the meanings of the
  first two equivalents in the summary at the top of the back, so a sentence that uses the same
  English word in another meaning stays out (*gå*'s "the days go by", *slå*'s "to beat a
  drum"): 312 more sentences. With the reading, the Hint now holds 18,798 sentences.
- **The word marked inside compounds.** A noun's Hint now also marks the word where it ends a
  compound (*spurvehauk*, *etternavn*), and no longer marks a stray copy of a set phrase's word
  elsewhere in the sentence.

## 2026-12-12

**Both decks:**

- **Shorter reverse fronts.** A reverse card now shows only as much of the English summary as no
  other card in the deck shows: often one word (*jeg* "I", *på* "on", *komme* "to come"), else
  the first group of words (*få* "to get, to receive"). About 2,000 fronts are shorter. A few keep their
  first group whole because one word would mislead: *seg*, *selv*, *kjempe-* and *noen*. The
  back still shows the whole article.
- **The reverse Hint matches the front.** It uses only sentences whose English has a word the
  front shows, and marks only that word. About 210 reverse cards have no Hint now, because none
  of their sentences uses the word on the front (*kanskje*'s front says "maybe", its sentence
  "perhaps").
- **Revised English from the dictionary.** The English summary at the top of the back was
  revised on 1,540 cards, most of them shorter (*spedbarn* "infant, baby" → "infant"). The
  article's own English changed on about 2,700 cards and the small articles the links open on
  about 4,100.
- **"Also on ordpar.no" names fewer rare words.** It no longer lists a C-level word with the
  same spelling unless that word has its own card.

## 2026-12-03

**Both decks:**

- **Slower audio.** The voice now reads at a slower pace by default, in new recordings made at
  that pace rather than the old ones slowed down. To hear its normal pace, set
  `audiospeed: "recorded"` in the settings at the top of the back template. The word's own
  recording comes with the deck and plays offline; every other line plays from ordpar.no when you
  press it, at the pace you have chosen.
- **The old recordings can go.** The words' recordings at the earlier pace are no longer used by
  the cards. Tools → Check Media lists them as unused and offers to delete them: about 5,900 files
  in the one-deck version.
- **Corrections to the English.** The examples of about 130 cards were revised, among them
  "their" in place of "his" where the Norwegian doesn't say whose, and so were the small articles
  that the links on about 500 cards open. The hints follow the revised examples on 51 cards.
  *vel*'s summary was rewritten.

**6000 Most Frequent Norwegian Words:**

- **Only the words' own recordings in the download.** The two parts now carry what the one-deck
  version carries, each word's recording, so they are much smaller downloads: Part 1 about 44 MB
  and Part 2 about 25 MB, where each was about 240 MB. The tables, examples and definitions that
  came with them before now play from ordpar.no when you press them, and need a connection. Check
  Media lists the recordings the parts no longer carry, about 56,000 files over the two parts.

## 2026-11-27

**Both decks:**

- **New English summaries.** On 4,361 cards the short English summary at the top of the back was
  rewritten: the English words are grouped by meaning, with " · " between meanings, and a word in
  parentheses where a meaning needs narrowing (*uttak*: "withdrawal (of money) · selection (of
  participants, a team)"). The reverse cards, which ask for these words, change with them.
  The words in parentheses are now in normal weight, so the English equivalents stand out, as on
  ordpar.no.
- **Levels judged again.** Each word's CEFR level was judged three times over, and each word now
  has the middle verdict. About 430 cards changed level after the re-judging. Your existing cards
  keep their level deck; their tags show the new level. To move them as well: in the Browse
  window, search `deck:"Ordpar: Norwegian Core Vocabulary" card:1 tag:CEFR::B1`, select all, then
  Cards → Change Deck → **Ordpar: Norwegian Core Vocabulary::Forward::B1**; the same search with
  `card:2` goes into **…::Reverse::B1**; and so for each level. In the
  two-part deck, the moving step on each part's AnkiWeb page does the same. On *stusse*, whose two
  words are at different levels, the lower one now comes first; *forholde*'s two words are now at
  the same level, so they are back in their earlier order.
- **Hints follow the new summaries.** The Hint button's sentences are chosen by the summary's
  words, so they changed on 1,615 cards. A sentence whose English only names Norwegian words, such
  as "for di eller fordi", is no longer used.
- **One tag for level C.** The level tags `CEFR::C1` and `CEFR::C2` are now one, `CEFR::C`, as
  the two already share one level deck.
- **A word used only in set phrases**, such as *fjor* in *i fjor*, now says "only in set phrases"
  in the preview of its link, as on ordpar.no.

**6000 Most Frequent Norwegian Words:**

- **Levels as decks.** Each part now has **Forward** and **Reverse**, each with a deck for each of
  its levels, as the one-deck version has: Part 1 A1, A2 and B1, Part 2 B2 and C. The cards you
  already have stay in the part's own deck until you move them; the steps are on each part's
  AnkiWeb page.

## 2026-11-16

**Both decks:**

- **Levels on the set phrases.** Each set phrase in an article now shows its CEFR level in a small box, as on
  ordpar.no, and an article's set phrases are listed by level, A1 first and C last, so the ones a learner needs
  first are at the top. Of the 6,794 set phrases on the deck's cards, 3,600 are at level C.
- **Levels on cards whose words are at different levels.** On such a card, each word shows its level, and the
  word at the lowest level now comes first: that is the level the card is sorted by. This is on 56 cards. On 9 of
  them the order changed (*klar*, *råd*, *feste*, *rot*, *forholde*, *hall*, *strømme*, *kile*, *stave*), and with
  it their reverse cards, which ask for the first word's English. A setting, `levels: "off"`, hides the boxes.
- **The eye can hide all the English.** By default the eye at the headword hides the examples' English, as
  before. With the setting `eye: "all"` it hides every English line of that word's article instead, its
  translation and definitions too, each with its own "Show English", so you can test yourself on the meanings
  as well.
- **Set-phrase cards name their words.** A card for a set phrase (*i gang*, *på vegne av* …) now has the line
  "see:", naming the words the phrase is built from, as ordpar.no does; each opens its small article on the card.
- **The read-me** now advises suspending a word that keeps frustrating you rather than deleting it: Suspend Note
  sets both its cards aside, and they stay suspended when you update the deck, while a deleted word comes back.

No word has left the decks this time, so there is nothing to delete after updating.

## 2026-11-11

**Both decks:**

- **A second hint.** When Hint has shown an example, a second button under it, "Show English", shows the
  sentence's translation with the word's English equivalent left blank, so you get the meaning of the sentence
  without the answer. On a reverse card the button is "Show Norwegian", and it shows the Norwegian sentence with
  the word itself left blank, for you to fill in. The idea came from a reader, Moomoo.
- **The front says when a spelling has more than one card.** *nå* is an adverb, a verb and an interjection, each
  with a card of its own; the verb's front now says "Also in this deck as: adverb, interjection", so you know
  which of them the card asks for. It is on 362 cards, for 178 spellings. A reader, Moomoo, told us these
  cards were hard to tell apart.
- **Three pairs of nouns share a card.** *følge*, *drikke* and *leie* each had two noun cards, one for each
  gender. Each pair is now one card showing both nouns, so the deck has 6,074 words, and three cards have left
  it. The cards that stay keep your progress. Each deck's AnkiWeb page says how to delete the three that left.
- **The hint's examples.** An example whose translation doesn't use one of the word's main English equivalents
  is now shown only for a word that has no other example, since it can't have a second hint.
- **Short formula lines in both languages.** Lines such as "used as an adverb:" now show in Norwegian and
  English, as on ordpar.no; a setting changes it back.
- **The read-me** says which version you have and links to this list, and "Suggestions on how to practise" has a
  new line: a word that keeps frustrating you can be suspended or deleted.
- **Corrections to the Norwegian** in 61 of the deck's articles, the same ones as in the dictionary.
- **The frequency index** of 1,080 words is one lower, since one of the cards that left had a rank of its own.

## 2026-11-07

**Ordpar: Norwegian Core Vocabulary**, new:

- **The two-part deck in one.** The same 6,077 words, sorted into a deck for each level: A1, A2, B1, B2, and C
  (C1 and C2 together, since C2 has only 19 words). The forward cards and the reverse cards have a branch each,
  Forward and Reverse, so you can study either direction level by level, or the whole of Forward in frequency
  order. It has everything listed below for the two parts. Of the audio, only each word's own recording comes in
  the download (about 50 MB in all); the rest plays online. If you study the two parts, you can switch to this
  deck and keep your progress: its AnkiWeb page says how.

**6000 Most Frequent Norwegian Words**, both parts:

- **Audio for every Norwegian line on the back:** the word, its definitions, its examples and its inflection
  tables, read by Ida, Amazon Polly's synthetic Norwegian voice. The word plays by itself when the back shows (a
  setting turns that off, and another slows the audio). Each word, its tables and an example for each meaning
  come with the download, so they play offline; Part 2 also carries the other examples, and the definitions of
  its first 1,133 words. The rest plays when you press it, with an internet connection; without one, the card
  says so.
- **A CEFR level on every word,** as a tag: 634 words at A1, 1,190 at A2, 2,057 at B1, 1,768 at B2, 409 at C1 and
  19 at C2. No graded word list exists for Norwegian in public (the Kelly project graded its Norwegian words, but
  never published the grades), so the levels were assigned by AI (Claude, by Anthropic). For every card, a
  judge read the whole article and placed each word at the level where a learner first needs it, judging it by
  its everyday meanings against the CEFR's descriptions of the levels; a card with several words takes the
  lowest level among them. Before the levels were used, they were checked against SVALex, a Swedish word list
  graded from CEFR-levelled coursebooks: 100 words the judges never saw, 20 from each level, each paired with
  its Norwegian equivalent. 87 of the 100 came within one level of the coursebooks' level. Take the levels as a
  guide, not an official grading.
- **The parts divided by level** for new downloads: Part 1 has A1–B1 (3,881 words), Part 2 B2–C2 (2,196). Before,
  they were divided by rank. If you update an older download, your cards stay in the part they were in.
- **Theme tags:** 3,863 words have a theme (`theme::food`, `theme::calendar::days` …) or an area of daily life
  (`life::shop`, `life::doctor` …), so you can study the words of one topic together. Many of the themes are the
  Kelly project's: the 24 everyday domains it drew from the CEFR's own themes (it published the domains, not
  which words went in each), combined with a few of our own. A second AI judge sorted each card into this list,
  which was settled after a trial run on a sample. Every card
  also has its word class as a tag (`word-class::noun` …), and set phrases are tagged `word-class::set-phrase`.
  The numbers, the days, the months and the seasons are in their natural order within
  their place in the deck.
- **A Hint button on the front:** a Norwegian example from the word's article, with the word marked, a different
  one each time, so you learn the word rather than the sentence. 5,642 forward cards and 5,544 reverse cards
  have one; the rest have none yet.
- **The words of the same spelling reordered, and fewer rare ones on the back.** 383 cards have two or more words
  of the same spelling on the back, such as *være* "to be" and *være* "to scent". For each of these cards, AI
  judges decided two things, without seeing our order: which word comes first, the most common one; and which
  words are not among the core vocabulary the deck is for (*være* "to scent" isn't), so they leave the back. I
  ruled on 78 of these cards myself, and left the other 305 to the judges. In all, 334 rarer words on 288 cards
  moved from the back to the foot of the card, "Also on ordpar.no", where they now come first; a press still
  opens them.
- **"Suggest a correction"** at the end of every card, one for each word on a card with several: it opens the
  article on ordpar.no with a short form. The fixes are listed on [ordpar.no/thanks](https://ordpar.no/thanks/).
- **The word list revised:** 323 words added and 281 retired. Every word added and every word
  retired was my own decision, word by word, made with AI help. Judges scored about 2,100 candidate words,
  the deck's weakest and the strongest words outside it, on how often an ordinary adult meets each one in
  everyday Norwegian, on a scale anchored by words I had graded myself. Both lists were ranked on that one
  scale, so I could see where a word outside the deck was commoner than one inside it.
- **Derived words and compounds moved to their base word's card.** About 200 of the retired words were derived
  forms or compounds of words that stay in the deck, such as *skaper* from *skape* and *samsvar* from
  *samsvare*: a learner who knows the base word can read them on sight. They aren't gone. Each is named in the
  foot of the card holding its base word, "Also on ordpar.no", and a press opens it. In all, the foot of a card
  now names 277 related words that aren't in the deck.
- **The order revised:** it blends the Kelly list's ranks with how often each word is used in film and TV
  subtitles, checked against the National Library of Norway's book counts.

## 2026-10-25

**6000 Most Frequent Norwegian Words**, both parts:

- **Every card rebuilt on Ordpar.** The back of each card is now the word's article from Ordpar, with every example
  in Norwegian and English, and a small article for each linked word.
- **A reverse card for every word,** English to Norwegian, after all the forward cards.
- **The AI-written explanations and sentences are gone,** and all the audio with them, and so are the fields that
  held them.
- **The word list corrected:** 205 words added, 109 retired, and the frequency ranks renumbered.

## 2026-07-25

**6000 Most Frequent Norwegian Words:**

- **Dictionary entries for the first 2,500 words.**

## 2026-06-20

**6000 Most Frequent Norwegian Words:**

- **Every dictionary entry updated.** The example sentences have a button that shows their English, so you can use
  them to practise.

## 2024-01-11

**6000 Most Frequent Norwegian Words:**

- **Dictionary entries for the first 1,500 words.**
