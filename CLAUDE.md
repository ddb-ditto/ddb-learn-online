# Working on this repository

Three things, published as one static Astro site through GitHub Pages: a
two-year Edexcel GCSE Italian (1IN0) course taught at home, a Year 7 French
revision section for school tests, and a Year 7 science section covering a
topic. `README.md` says how to run and publish it; `DECISIONS.md` says why it
is the way it is and is worth reading before arguing with it. This file is the
part that is easy to get wrong.

**Most of this file is about the Italian course.** Where a rule is about one
subject and not the others it says so — the examined-vocabulary rule and the
specification rules below are Italian's, and the undated rule is Italian's and
science's but not French's. The French and science sections have their own
sections further down, and the shortest way to tell them apart is who is
reading: the Italian course is written for the teaching parent, the other two
for the child revising.

## The shape of the work

Adding to the course is adding files. A session is
`src/content/sessions/<uu>-<n>.mdx` and its deck is
`src/data/decks/<uu>-<n>.json` — the same name, and a session is not finished
until its deck exists. A unit adds `src/content/units/unit-<uu>.mdx`. Nothing
central needs editing: the unit page, session page, deck page, record sheet and
navigation are all generated.

**The template owns the shape of a page.** A unit file's body is its
introduction and nothing else — the can-do list, the `insist` note and the
`contingency` list are frontmatter, and `src/pages/units/[unit]/index.astro`
decides where they go. Do not write a can-do list, a "Can-do check" heading, a
session list or a contingency section into a unit's body: the template already
renders all four, and doing both is how Unit 1 ended up printing its can-dos
twice.

## Building a unit

The brief for every unit already exists: the Stage 1 units page gives its
grammar, language field, can-do and task, and the grammar checklist gives the
points in teaching order. Neither says how to teach it — that is the writing.

**Always check the examined vocabulary list.** Every Italian word a unit teaches
is either on Appendix 3 of the specification or a deliberate exception with a
reason. Not "mostly", and not by eye: fluent, plausible Italian is exactly what
gets written when nobody checks, and a child drilling a word that is not on the
list is spending their time on something the exam will not ask for.

The list is Pearson's copyright and is not in this repository. Produce it once,
per machine, from the specification PDF:

```
python3 tools/check_vocab.py path/to/specification-....pdf
python3 tools/vocab.py --selftest    # the parser still reads it correctly
```

Point it at the PDF and it extracts the text itself, caching it as
`tools/spec.txt` so later runs are instant. It needs `pdftotext` on PATH
(poppler) and says how to get one if it is missing.

`tools/spec.txt` is gitignored. Without it the check exits non-zero and says so
rather than passing quietly — a vocabulary check with no vocabulary list looks
exactly like one that found nothing.

It reports four things. Words on the list; inflected forms of listed words
(*chiamo* → *chiamare / chiamarsi*), shown so you can see they were understood;
words named in Appendix 2, the grammar list, which is where the articles,
pronouns and prepositions live — Unit 2 teaches *il* and *lo*, and neither is
vocabulary; and words on none of those footings, which fail the run.

It also checks that any card teaching an article with its noun agrees with the
list: gender, and the *lo/uno* rule, and *l\'* before a vowel. A unit about
gender that shipped *la libro* would be teaching the mistake it exists to
prevent, and re-reading does not catch that reliably.

`tools/vocab.py` does the parsing and has a `--selftest` that asserts known
genders and refuses parsing debris. Run it whenever the specification is
re-extracted. It is not decoration: the first version of it read the gender in
*camera da letto (f)* as belonging to *letto*, and separately truncated every
noun beginning with an article — *lavagna* became *vagna* — so that a unit about
gender would have been built on a table that was quietly wrong.
An off-list word is not automatically wrong — Unit 1 teaches *gnocchi* and
*spaghetti* for their sound in a unit that says not to teach their meaning — but
it has to be a decision, so each one goes in `src/data/off-syllabus.json` with a
reason. Prefer fixing to declaring: the check found the stress deck teaching
*medico*, which is not on the list, where *musica* makes the identical point and
is.

## Working practice

These predate the website and were nearly lost with the folder it replaced.
They are the project's rules, not the site's.

- **The course is paused. Do not offer to build a unit, and do not ask
  whether the last one has been taught.** Units 1 and 2 exist and no more are
  wanted for now. The rule below is why this needs saying: it makes asking
  look like diligence, so it was asked over and over. When the next unit is
  wanted, somebody will say so. Everything else in the repository — the French
  section, the site, the tools — carries on as normal.
- **One unit at a time**, when they resume. Build the next unit only after the
  previous one has been taught, or at least started, so it can be calibrated to
  how it landed. Do not batch-produce units nobody has tried. This is the rule
  most likely to be broken by enthusiasm, and it was broken once already — Unit
  2 was built without anyone asking whether Unit 1 had been taught.
- **Ask before assuming prior knowledge.** If it is unclear whether something
  has been covered, ask rather than guess.
- **Say when something cannot be done.** Access limits, blocked deletions,
  format constraints — say so plainly rather than working around them quietly.
- **Push back where the plan looks wrong.** Sitting this qualification this
  young is ambitious. If evidence starts to suggest it is not working, say so
  rather than producing the next unit on schedule.
- **No progress inflation.** If work is weak, say it is weak and say what to do.
- **Write decisions down as they are made.** A convention that lives only in a
  conversation is lost when the session ends.

## What the specification requires

Check these against the specification, a past paper or a mark scheme, never
from memory. For anything about *marks* the mark scheme outranks the other two:
the specification says what is on the course, the paper shows what is asked, and
only the grid says what is rewarded.

- **Mark the tier of every grammar point** — F, H, or receptive-only (R). The
  Foundation-to-Higher receptive/productive shift is the most important
  distinction in the grammar appendix; preserve it. It is also the top band:
  the writing mark scheme defines Higher "complex language" as, first on its
  list, the grammar specific to Higher tier.
- **Two Foundation limits that catch people out.** The imperfect is productive
  only for *avere*, *essere*, *stare* and *fare*. The conditional at Foundation
  means *vorrei* and *mi piacerebbe* and nothing else.
- **Register is examined.** Build it into every session involving speaking to
  someone. The formal writing question is 28 of 60 marks on Higher and 16 of 60
  on Foundation. Register is a bullet in the communication and content grid — it
  holds down the larger of the two grids, it does not cap the paper, and saying
  it caps the paper is the kind of overstatement this list exists to prevent.
- **Justified opinion.** The grids define *straightforward* language partly as
  opinions stated without justification, and straightforward is the band below
  the top ones. From Unit 8 onwards, no opinion without a reason.
- **Past, present and future are all required** in the picture task, at both
  tiers, and handling all three accurately is what the accuracy grid uses to
  describe its top bands.
- **Know which errors are cheap.** The writing mark schemes rank errors in three
  named bands, identically at both tiers, and the ranking is not the intuitive
  one:
  1. *Do not hinder clarity* — gender, adjective agreement, and the definite and
     indefinite articles, named explicitly. The top band is reachable with them.
  2. *Hinder clarity* — tense and time-frame confusion, a possessive mismatched
     to its subject, and any error frequent enough to distract.
  3. *Prevent meaning* — the wrong message, the wrong person of the verb,
     Anglicisms and mother-tongue interference.

  So never write that an article or an agreement is "worth a mark" — Unit 2 said
  exactly that and it was wrong. Teach gender with the noun because it is cheap
  early and expensive to retrofit, and because plurals and agreement need it, and
  say that rather than inventing a mark for it. Where teaching time is scarce it
  comes off agreement and goes to verb person, tense, and translation into
  Italian.
- **Do not reproduce the vocabulary appendix.** Reference it, structure work
  around it, quote only what a task needs. It is Pearson's material. The mark
  grid descriptors are too: paraphrase them, never paste them.

## Read the unit before it ships

**A unit is not finished when the checks pass. It is finished when it has been
read end to end, against this list, and the reading is done before it ships and
not after.**

That is not a general exhortation to be careful. Units 1 and 2 passed every
check and were shipped, and reading them afterwards found nine problems, of
which the tools had caught none — including the stress deck's first card
teaching the opposite of its own rule. These are the classes that only reading
finds, each one written here because it actually happened:

1. **Check every claim against the rest of the course, not the page.** Session 1
   said there are no silent letters in Italian; Session 2 teaches two of them.
2. **Check every promise the introduction makes against the sessions.** The unit
   intro said a dozen rules let you pronounce any word on sight; Session 4
   spends half an hour showing that unmarked stress does not work that way.
3. **Trace every fact about the exam to a source, and prefer a real paper to
   the specification.** "Handwriting is examined in two of the four papers" was
   asserted twice, weakened because the specification never says what language
   Paper 3's answers are in, and then restored because the June 2025 paper
   shows Section B answered in Italian — and then corrected a third time, and
   this is the settled version: Paper 4 is the only paper that requires
   *producing* written Italian. The specification says outright that Paper 1
   needs none. Paper 3 Section B is set and answered in Italian, but at
   Foundation that is a word-box gap-fill — the June 2025 paper's question 7
   supplies the words and the candidate copies one into each gap — and only
   Higher has a short open response there. Say "Paper 4 is written in Italian
   throughout" and stop.

   The specification describes the qualification; the papers show what it does;
   the mark schemes show what it pays for. Unit 2 shipped saying the *un'amica*
   apostrophe "is one mark on paper". There is no such mark, and the same mark
   scheme names article errors as the kind that do not affect meaning — a claim
   about marks that had never been near a mark scheme.
4. **Every rule must cover every word the unit teaches.** Session 1's gender
   rule handled -o, -a and -e; Session 3 drilled *lo sport* and *lo yogurt*,
   which are none of those.
5. **Every word taught in prose or in the notebook needs a card.** *il cane*,
   *la classe* and *un amico* were each taught and never drilled — the last is
   half of the trap its session turns on. `check_vocab.py` lists the candidates
   under "on no card in that unit"; it does not decide, because some are meant
   to be uncarded.
6. **Read every pronunciation guide as an English speaker would read it.**
   *STAI* reads as "stay", *e TOO* wants to be "eh TOO".
7. **Measure every number.** "Six nouns in ten" was really seven, which made the
   rule sound weaker than it is. `tools/vocab.py` can count.

## The Year 7 French section

Revision for two school tests, which is a different job from a designed course
and so a different shape: ten packs, two test pages, and no units or sessions.
`src/data/french/` holds all of it and `tools/check_french.py` checks it.

- **There is no specification to check against.** The Italian course has
  Pearson's published vocabulary list, so `check_vocab.py` can say whether a
  card teaches something real. Here the source is the class's own work, and once
  it has been typed in nothing outside the repository can confirm it. So
  `check_french.py` checks the files against *each other* — that a test lists
  the packs that claim it and no others, that every answer he is marked against
  is spelled the way some pack spells it, that known accents and hyphens are
  present. That catches drift between files, which is how most of it would go
  wrong. **It does not catch a word that was typed in wrongly from the start.**
  Say so rather than implying the checks mean more than they do.
- **Dates belong here and only here.** `src/pages/french` and
  `Countdown.astro` are exempt from the no-calendar-years rule; everything else
  in `src/` still is. Keep the dates in the test data, not in a template. The
  science section has no dates at all and so needs no exemption — see its
  own section below.

  **Both tests are now behind, and the section has gone quiet exactly as it
  was designed to.** That is not a defect, but it did break a check: the
  front door's next-test flag was one of the subjects the accent-contrast
  test measured, and it stops existing the day after the last test, so the
  entry would have failed every run from here on. It is two assertions now,
  one per case, the way the voice checks are — with a test ahead the flag
  has to be there and is measured, with none it has to be absent — and six
  other subjects carry the contrast check either way. Both branches proved.

  What happens to the section now is not a code decision. The packs are
  still a usable word bank and nothing about them has expired; if a third
  test is ever set, adding its date to `src/data/french/tests/` brings the
  countdown and the flag back by itself.
- **No progress is stored.** Exercises mark in memory and forget: there is no
  account and no score that outlives the tab. Four things are kept in
  `localStorage`, each a setting rather than a judgement, each a deliberate
  exception written down here — the colour theme, which Leitner box a French
  card is in, which voice reads the French aloud (`fr7:voice`) and how fast it
  reads (`fr7:rate`). Nothing that describes how he did is stored, and nothing
  stored leaves the device. Anything new in there needs a line in this list or
  it is a mistake.

  There were five. `fr7:plain` remembered the reading switch, which has gone
  — see the folded-notes rule below.
- **Flashcards are derived, never written.** `src/lib/packcards.ts` builds them
  from the pack's word list. Add a word to a pack and its card appears.
- **A pack's practice is derived too, and invents no French.**
  `src/lib/packexercises.ts` builds *What does it mean?*, *Spell it* and
  *Spot the mistake* from the pack's own vocabulary, countries, numbers or
  misspellings. Before that, *Spell it* was one file of 59 items shared by
  seven packs and *What does it mean?* one of 15 shared by six, so a pack
  asked about every word in the course and asked the identical questions each
  time — pack 3's practice was pack 2's practice.

  **The source is the class's notebook and this may rearrange it, not add to
  it.** Every prompt and every answer has to be findable in that pack's own
  data, verbatim; `check_site.py` reads each built page and checks exactly
  that, and that no two packs set an identical set. A drill needing a word the
  pack does not hold is a drill that must not be generated — which is why
  *Spot the mistake* exists only where there are real misspellings to use.
  Making some up would be inventing French that is wrong on purpose, which is
  further from the notebook than inventing French that is right.

  Six are derived: *What does it mean?*, *Spell it*, *Translate into French*,
  *Put the words in order*, *Put the punctuation back* and *Spot the mistake*.
  A string qualifies as the pack's own in exactly three ways, and the check
  knows all three: as it stands; **stripped** of its accents, apostrophes,
  hyphens, capitals and end marks, which is what the punctuation drill prompts
  with; or as one **word** of one of its sentences, which is what the ordering
  tiles are. Anything else was invented.

  A pack's words and its sentences are drilled separately and never both —
  under three tiles it is a word to spell, three or more and it is a sentence
  to translate and to put in order — so nothing on a page is asked twice under
  two headings. *Spot the mistake* is the one that cannot be derived: it needs
  misspellings, and only the tricky-spellings pack has any. That pack also
  feeds its correct spellings to the punctuation drill, because otherwise its
  single accented words — *très*, *ça va*, *j'habite* — would have nothing to
  drill against.

  **Testing across all ten packs at once is on *Mix it up*, and that is where
  the shared files live now.** They are on no pack page. A pack asks about its
  own page; mixing is a thing you choose.
- **One at a time is a run, not a page of exercises.** `/french/year-7/run/`
  is linked from the bottom of *Mix it up* and from nowhere else for now. It
  draws on all ten packs like that page does, but asks the other way: one card
  on screen, marked the moment he answers, and the bar moves only when he is
  **right**. A question he gets wrong goes to the back of the queue and comes
  round again, so the run ends when it has been cleared rather than when it
  has been read through.

  `runqueue.ts` builds the pool at build time and `run.ts` composes the
  questions in the browser, so no two runs ask the same set in the same way.
  **The no-invention rule applies here exactly as it does to a pack's own
  practice**, and is checked the same three ways — as it stands, stripped, or
  as one word of a sentence. The multiple-choice wrong answers are *other
  real items' real glosses*, drawn from the same group as the right one:
  other numbers for a number, other countries for a country. Writing three
  plausible wrong meanings would be inventing English about French he was
  never taught, and mixing the groups makes the question answerable without
  any French at all.

  **It stores nothing.** No streak, no best score, no history — the tally
  lives in a closure and dies with the tab. A Duolingo-style streak is the
  obvious thing to add and would be the first thing in this section to keep a
  judgement about him, so it needs the argument made and a line in the
  `localStorage` list above, not a quiet commit.

  **Listening is drilled here and nowhere else, and the audio is the
  question.** Two shapes: type what you hear, and pick which of four written
  phrases was spoken. That **inverts the rule above it** — *audio never
  reaches an answer before he has committed to one* — and the inversion is
  the point rather than an oversight: on this card the sound is the prompt
  and what he writes is the answer. So the typed shape shows no French at
  all until it is marked, and no English either, because a gloss on screen
  would turn it into a translation drill he could finish with the sound off.
  `check_site.py` asserts that emptiness, because a card that leaked the
  French would look entirely normal.

  **One listening shape per item, not two.** `waysToAsk` returns the ways an
  item can be asked and the caller picks one of them, so listing both
  listening shapes gave listening twice the share of every other kind —
  measured at twelve cards in a run of twenty-nine, a third of a revision
  session spent on the one skill neither test examines. The two shapes are
  chosen between first and the winner is offered as the item's single
  listening entry.

  **Whether a listening card can be asked is decided when it is drawn, not
  when the run is built.** A device with no French voice has nothing to hear,
  and a card he cannot answer never leaves the queue — a wrong answer goes to
  the back and comes round again, so one impossible card makes the run
  unfinishable. `showHear` therefore asks for a voice at the moment of
  drawing and, finding none, asks that same item the ordinary way instead.
  Deciding it at build time would also have dropped listening from every
  first run on a laptop, where the voice list arrives after the page has
  loaded. The check plays a whole run **twice**, on a device with a French
  voice and on one without, and fails if a listening card appears on the
  second or never appears on the first: either half passes for free on its
  own.

  Two smaller things, both from looking at it. A pack entry that is a stem
  ending in an ellipsis — *Nous habitons…*, *Il s'appelle…* — can be picked
  between but never transcribed, because an ellipsis makes no sound and
  typing one back means guessing three dots are there. And the play button
  stays live after marking: hearing it again with the spelling in front of
  him is the moment the sound and the written form join up, which is the
  whole reason for the card.

  **Speaking is the one thing it cannot mark, and says so.** Two cards a run
  ask for an answer out loud and then state plainly that a teacher or a parent
  has to listen and judge it; they are not scored either way. A browser can
  read French out where the device has a voice, but nothing in it can hear him
  back, and a card that asked *did you get that right?* would be a mark he
  awarded himself sitting in the tally as though it were not. If a listening
  drill is ever wanted, the synthesiser can set the question — but a device
  with no French voice is silent, so it cannot be the only way a thing is
  asked.

  Two things it borrows rather than repeats. The cards sit inside an element
  carrying `.exercise`, so every control on them is `exercises.ts`'s own —
  `.exbtn`, `.exinput`, `.extile`, `.exline`, `.right`, `.wrong`. A parallel
  set of `.run*` rules would have drifted by the second change. And the
  ordering card compares with commas and full stops stripped off **both**
  sides, exactly as the pack pages' drill does, because `runqueue.ts` splits a
  sentence on its spaces and drops them: without that, a sentence ending in a
  full stop can never be rebuilt from its own tiles, so it comes round for
  ever and the run cannot be finished. The first version here did exactly
  that, and nothing about the card looked wrong — it rendered, it marked, it
  said what the answer was. What found it was the check playing a whole run
  and never reaching the end, which is why `check_site.py` **plays one
  through** rather than inspecting a card.

  **Every card takes an empty answer, and the button says so.** Pressing
  Check with nothing written shows what the answer was and moves on; the
  ordering card is checkable with no tiles down at all. That is not
  politeness, it follows from the shape of the page: there is a Next and no
  Back, and Next appears only once a card has been answered, so a card he
  cannot submit is a card he cannot get past and the run is over for him.
  The pack pages are right to disable Check until an answer exists — there he
  can step past a question and come back to it — and this one is right not
  to, for the same reason.

  A blank is **not** painted red. Not knowing is not the same as getting it
  wrong, and a red box round an empty field tells him something untrue about
  himself. It still counts as not-right, so the card comes round again later
  in the run, by which time he has read the answer.

  The button reads **Show me** while the box is empty and **Check** once
  something is in it. A way out that nobody can see is no use, and a line of
  instruction under every input would be noise on fourteen cards; the label
  is the honest name for what the press will do either way. `check_site.py`
  plays a run pressing the button and writing nothing, on every card, and
  fails if any card offers no way on, says the wrong thing before he writes,
  or moves on without showing the answer.

  **It has a Next and no Back, and that is the one place it departs from the
  rule above.** Every other one-at-a-time exercise in this section steps both
  ways, and all four of them shipped without a Back, so the absence of one is
  exactly the bug that rule exists to catch. Here it is the design: a run is
  cleared, not worked through, and the thing a Back would be for — having
  another go at one you got wrong — is what the queue already does by bringing
  it round again. A Back would also have to decide what an answered card looks
  like on the way past, and the honest answer is read-only, which is a button
  that does nothing twice. If this ever grows one, it needs `stepper()` and the
  read-only rule, not a hand-rolled pair of arrows.

  **Five hues, one per kind, and they are the colour of this page.** A run is
  fourteen cards in a row and in one colour it reads as fourteen identical
  white boxes; a colour per kind — meaning, spelling, word order, listening,
  out loud — makes it a sequence of different things and says what is coming
  before he reads a word. They are themed tokens declared in all three blocks
  the way `--pen` is, and they are in `check_site.py`'s token list, because a
  blue that carries on cream disappears on near-black. Each is used as text
  and as a rule on the page's own paper and **never as a block behind
  words**, so there is no contrast pairing to get wrong and no `--on-*` token
  to invent. The check also asserts the five are five different colours that
  actually reached the page: an undefined token resolves to nothing, the rule
  is dropped, and the label quietly falls back to the body colour.

  The progress bar runs through all five, and its gradient is sized to the
  **track** from JavaScript rather than left to CSS. Sized to the filled part,
  which is what CSS does on its own, the whole gradient is squeezed into
  however much is done, so one card in reads as a smudge of all five instead
  of the first of them. Only JavaScript knows how wide the track is.

  **The answer block is never green here.** Green in this section means "this
  is the right one" and belongs to the reveals that mark nothing. Every card
  in the run marks, and the same block carries a correct answer as often as a
  failed one, so it stays neutral and the marking lives on the input and the
  options, where it already is.
- **The French pages carry nothing written for the parent, and no page
  explains itself.** Two different cuts, made together, and the second is the
  bigger one.

  *Written for the parent*: the section is read by the person it was written
  for, so an aside addressed over his shoulder is somebody else's post-it
  left on his revision. Both that existed — *why the alphabet is here*, *why
  it stops at 31* — were explanations of why the material is the way it is,
  which is a thing for this file to record and not for his page to carry. The
  `audience` field and the switch that hid it are both gone too: with no note
  of that kind left, the switch had nothing to hide and the field nothing to
  distinguish, and a flag that no data sets and no code acts on is worse than
  no flag. If prose for a parent is ever wanted here again it needs both put
  back, and the argument made in this file first.

  *Explaining itself*: the run page had **190 words of its 248** telling him
  that wrong answers come round again — which the bar, the button and the
  cards demonstrate in about ten seconds of use. The mixed page had sixty
  more making an argument its own standfirst already made in one line, and
  the hub made the same argument a third time. All of it went. What is left
  on the run page is the one thing use does *not* teach: that an empty answer
  is allowed.

  The test to apply: **would he find this out by using the page?** If yes it
  is padding, however well written. Notes from the teacher stay — *the
  teacher named la bise specifically*, *a couple of tasks check reading on
  language you have not been taught* — because those are not discoverable,
  they are intelligence from the room. So do the rules, the words and the
  drills. Prose about why the thing is built the way it is belongs here.

  **The Italian course is the opposite case and this rule does not reach it.**
  Its reader *is* the teaching parent, so *Insist the final vowel is as strong
  as the first*, *Do not teach the meaning of any word in this unit* and *Ask
  "why?" on at least three of them* are not commentary around the course —
  they are the course. Stripping notes there on the grounds that they address
  a parent would delete the teaching and leave the drills.
- **A wrong answer is highlighted only when the highlight points at
  something.** The character diff is for a missing accent or a dropped hyphen.
  Given an answer nowhere near the right one it finds whatever letters happen
  to coincide and marks up everything else, so the correct version comes back
  in fragments with holes in it — which reads as a bug, and was reported as
  one. `similarity()` in `marking.ts` gates it: under a half, print the answer
  plain. Measured on the real pack data, genuine near misses score 0.71 and
  above and nonsense scores under 0.15.
- **Notes are folded shut, and there is no switch.** Every note on a French
  page is a `<details>` that starts closed: the heading says what is inside
  and the body is one tap away. There was a switch — *Just what I need* — that
  folded them all at once and hid the ones written for a parent. It has gone,
  and both halves of the reason matter. Nothing here is addressed to a parent
  any more, so half its job had already disappeared; and folding by default
  does the other half without asking him to find a control first. A setting
  that nearly everybody wants nearly always is not a setting, it is a default.

  **The fold takes prose and nothing else.** Never a word table, a rule, an
  exercise or an exercise's instructions — those are what he came for, and an
  exercise intro is how to play it, not commentary. `check_site.py` asserts
  that by visibility, not by counting elements: `display: none` leaves them in
  the DOM.

  **A closed `<details>` prints as its heading alone**, so without help a
  printed pack would lose every note it has. The print stylesheet forces them
  open and the check drives it under `emulate_media("print")` rather than
  trusting the rule to be there. That mattered less when they were open by
  default; it is load-bearing now.
- **A pack never says what the learner got wrong.** It is read by the person
  it was written for, so a page saying "twelve things he has actually got
  wrong" tells him that about himself every time he opens it — and the words
  are worth drilling whoever first misspelled them. Say what is hard about the
  French. `check_french.py` fails on `he`, `him` or `his` in any learner-facing
  pack text, with the honest uses (French gendered pronouns, Louis Pasteur)
  exempted. The same goes for comments: this repository is public and the
  child is real.
- **Every proper noun is declared** in `src/data/french/names.json`, with a
  reason. The check fails on any that is not. It is an allowlist on purpose:
  a list of forbidden names would have to contain the real one.
- **Every one-at-a-time exercise steps both ways.** `stepper()` in
  `exercises.ts` builds the bar, so the four kinds agree. The unmarked kind
  (speaking practice) wraps at both ends like the flashcards; the marked ones
  do not, and an item already answered comes back read-only — re-answering it
  would double-count the score underneath. All four shipped with a Next and no
  Back.
- **The French cards have a Leitner box; the Italian ones do not.** Three
  boxes, in `leitner.ts`, turned on per page with `practise` on `Flashcards`.
  It stores **only which box each card is in** — never a score, a count, a
  date or anything that leaves the device — keyed on the pack's slug rather
  than the URL so moving the site does not lose it, and written to be lost
  safely: an empty box is just a deck starting at the beginning. The Italian
  decks stay as they were, because the teacher is in the room there.
- **Marking is strict on accents, capitals and hyphens**, and forgiving of a
  curly apostrophe and the space before `?` and `!`. Those two are keyboards,
  not French. `src/scripts/marking.ts` is the only place that decides this, and
  `check_site.py` drives it both ways in a browser.
- **How fast it reads is a control, not a number chosen here.** It was a
  constant at 0.9, with a comment claiming that below about 0.75 the
  synthesiser distorts its vowels. That comment was written from general
  knowledge and never tested, and could not be: this machine has no speech
  voices at all. The right speed depends on the device's voice and on how much
  French the listener already knows, neither of which is knowable from here,
  so there are three steps — Normal, Slower, Slowest — and the default is
  Slower. Three rather than a slider, because the difference between 0.70 and
  0.72 is not a difference anybody can hear.
- **The audio controls sit with the reading switch, not inside an exercise.**
  Speed and voice govern every speaker in the section, so a control buried in
  *Say it out loud* — one exercise, on one pack — set the pace for pages it
  was not on. They are on every French page that has French on it, and on no
  others: the section hub lists the packs and carries none, so a speed control
  there would set the pace of audio that cannot play.
- **The voice is the device's, and silence beats an English accent.** The
  audio is the browser's own synthesiser, so the only voices available are the
  ones already installed — a static site cannot ship one. `speech.ts` is the
  only place that decides which: French voices only, a named Apple, Google or
  Microsoft voice preferred over the device default, `rate` 0.9 because the
  default pace is too quick to copy, and a picker rendered only where the
  device has more than one.

  **`utterance.lang` is a hint, not a guarantee.** It does not make a device
  find a French voice, and the old code asked only whether the browser had a
  speech API at all — true everywhere — so the ♪ Hear it button appeared on
  machines that read the French in an English accent and on machines with no
  voices at all, where pressing it did nothing. Both were invisible to
  reading: the DOM is identical either way. `check_site.py` now replaces the
  voice list before the page's scripts run and drives the button against nine
  shapes of device, including a list that arrives late, which is what Chrome
  really does — `getVoices()` is empty on the first call and announced by
  `voiceschanged`.

  **Ask the voice list again, and keep asking.** This was reported as "the
  icons show on my phone but not on my laptop", and that is exactly what it
  was. iOS has `getVoices()` populated by the time the first script runs;
  Chrome and Firefox on a desktop fill it after the page has loaded, announce
  it with `voiceschanged` — sometimes twice, once for the installed voices and
  again for the network ones — and sometimes fill it without announcing
  anything. The gate answered once, on the first announcement or a 1.5s
  timeout, and held that answer for the life of the page, so a laptop with
  French voices all along showed none of the 35 speakers on a pack.

  Nothing threw and nothing looked wrong, because a page with no speakers is
  precisely what a device with no French voice is supposed to look like. So
  `onVoicesReady` now tells its callers the current state straight away, again
  on every announcement, and again at five points over the first six seconds.
  Its callers are told a state, not handed an event, so each one must be safe
  to run repeatedly — the audio controls needed a guard, or a second
  announcement appended a second set of options to both menus.

  If pre-recorded audio is ever added, this becomes the fallback rather than
  the main event, and a missing clip is what it falls back to.
- **`lang="fr"` is what makes something speakable, and that is the whole
  rule.** A speaker appears beside every element the markup declares as
  French — `sayfrench.ts` walks `[lang="fr"]` — so there is no list of
  selectors to keep in step with the templates, and the Italian course is
  excluded for free because nothing in it carries that attribute. Marking
  something `lang="fr"` that is not French will make it speak, which is the
  trade for not keeping a list: `check_site.py` counts the speakers per page
  so a jump shows up. The pronunciation column, the alphabet's respellings and
  the English glosses are deliberately unmarked — "ko-koo" and "bay" are
  English spelling describing a French sound, and a French voice reading them
  teaches the error the column exists to prevent.
- **Audio never reads French that is wrong on purpose.** *Spot the mistake*
  prompts with a misspelling and *Put the punctuation back* prompts with the
  punctuation stripped out. Spoken, both are **identical to the correct
  sentence** — the final *-s* of *appelles* is silent — so the audio teaches
  nothing and implies the spoken form is what is being marked. Exercises name
  their French fields in `speak`; it is a declaration because "is this
  French?" is not a question the code can answer. Same reasoning as
  `packcards.ts` not making flashcards out of misspellings.
- **Audio never reaches an answer before he has committed to one.** The
  covered-answer rule is the spine of the exercises, and a speaker on a
  hidden answer would undo it by sound instead of sight. The gap-fill will
  not read the passage until Check has been pressed, because the filled
  passage *is* the answers; `type` and `order` attach their speaker when the
  answer is marked, not when it is built.
- **A revealed answer is green only where nothing is being marked.** The
  three unmarked reveals print their answer in the green block, like the
  model answer in the speaking practice: one colour, one meaning, "this is
  the right one". They used to print it in `var(--accent)`, which is this
  section's colour for *wrong*. Everything that marks — `type`, `order`,
  `gapfill`, `truefalse`, the quiz — shows its answer **because he got it
  wrong**, so green there would put the "you were right" colour on a failed
  attempt beside a red input in the same exercise. Those stay neutral.

## The Year 7 science section

A third section, at `/science/year-7/`, and a third shape again: the topic
itself, in two parts. `src/data/science/` holds it.

- **No dates, deliberately.** It was built with a due date and a countdown
  per sheet, copied from the French hub, and they were taken straight out
  again. French is revision for two named tests and goes quiet the day after
  the second; this is the content, and states of matter is as true in March
  as in December. A page counting down to a date in the past is worse than
  one that never mentioned a date. That also means the section needs no
  exemption from the no-calendar-years rule, and the two parts are named for
  what they cover — *States of matter*, *Chemical changes* — rather than
  *Homework 1* and *Homework 2*, which named the errand rather than the
  subject and left two pages with near-identical titles.

- **Its own collection, not a reuse of `frenchPacks`.** That schema carries
  accents, speech and a speaking/reading/writing part, none of which mean
  anything here. What is shared is the *components* — `Flashcards`,
  `Countdown`, `CardGrid`, the `.exbtn`/`.exinput` controls, `marking.ts` —
  not the shape of the data. Marking goes through `marking.ts` so science is
  marked the way French is: strict on spelling, which is the point when the
  words are *effervescence* and *irreversible*.

- **It invents no science, for the reason the French packs invent no French.**
  The source is his class's sheets and nothing outside this repository can
  confirm them. Questions and answers are the sheet's, verbatim.

  Where that is not true, it is recorded **here and not on the page**. The
  first sheet sets no recall questions at all — it gives two facts and the
  states diagram and says to learn them — so the eight questions on *States
  of matter* were written here from that diagram. The answers are the
  sheet's words; the questions are not.

  **That disclosure used to be a note on his page and it has been taken
  off**, along with the `derived` field that carried it. The risk the note
  guarded against is that he learns a guess as though it were the teacher's,
  and that risk is about the *content*: here the content — melting,
  freezing, evaporating, condensing — is the sheet's, and only the phrasing
  of the questions is this site's, which costs him nothing. What the note
  actually did on the page was tell a twelve-year-old revising that his
  revision might not be the real thing. Provenance is a maintainer's
  concern, so it lives in this file.

  **That note was also wrong for a while, and the way it went wrong is worth
  keeping.** The sheet arrived as two phone screenshots of a wide page, each
  cut off on the *right*. Read as one picture rather than as two halves, the
  second looks like a duplicate and the blank paper below the diagram looks
  like a photograph that stopped early — so the note claimed a recall table
  was missing and asked for a re-photograph that would have shown nothing
  new. The halves cover the whole sheet. **Lay the shots side by side before
  concluding anything is absent**, because a wide sheet on a phone is cut
  off across, not down.

- **The science pages explain neither themselves nor where they came from**,
  which is the French section's rule and reaches here for the same reason:
  the reader is the child revising, not the adult who built it. Two section
  kickers said *Off the sheet* and *The bit a diagram cannot show* — the
  first is provenance and the second is an argument for why the animation
  exists. Both were notes-to-self about what needed including, sitting on
  his page as though they were material.

  The kickers now read **Know these · Try it · Learn them · Then**, which is
  a route through the page rather than a commentary on it. The test is the
  French one: *would he find this out by using the page?* If yes it is
  padding, however well written. The Italian course remains the opposite
  case, because there the reader genuinely is the teaching parent.

- **The revision list is the teacher's, word for word, and it is the one
  thing here that is not derivable.** The end-of-topic sheet sets no content
  at all — no facts, no questions — just seven lines saying what the test
  will ask. That makes it the science equivalent of *the teacher named la
  bise specifically*: intelligence from the room, which the no-padding rule
  explicitly keeps. `src/data/science/revision.json`, rendered on the hub.

  An item with a page on this site links to it and an item without one is
  plain text. **No note says which is which**, because tapping tells him in
  a second and a note would be a status report for the person who built the
  site. All seven link now.

  They did not to begin with: four had no material here and none could be
  written from this repository — diffusion, dissolving, conservation of mass
  and the science skills. Saying so plainly, each time, is what got the
  photographs sent. **The list is the shopping list**, and an unlinked row
  is a request, not a gap to paper over by inventing the topic.

  `check_site.py` asserts every item in the file reaches the page, verbatim
  and in order, and that the links resolve — a revision list that silently
  dropped its fifth item is one he would trust with a topic missing. Proved
  by deleting an item from the built page.

- **Where the sheet is wrong, the site is right — and that is a decision
  somebody made, not a liberty.** The equations sheet prints one rule,
  *compounds with two elements end with "-ide"*, and the rule only covers a
  metal joined to a non-metal. Followed blindly it gives *sulphur oxide*,
  *hydrogen oxide* and *carbon oxide*, which are respectively not a compound
  name, a name nobody uses for water, and a name the sheet's own next
  question contradicts — Q2's word box has *carbon dioxide* for that exact
  reaction. The three were left blank at first, under the rule that a
  disagreement in the source is the teacher's to settle. Asked, the answer
  was: **actual chemistry; if his book is wrong we should not follow it.**

  So the drill teaches *sulphur dioxide*, *water* and *carbon dioxide*, and
  a line on the page says where the "-ide" rule stops — which is content
  this site wrote, the second time that has happened after the hub's
  *Physical or chemical?* explainer. That is the limit of the exception: it
  licenses being **right** where the source is wrong, not rewriting a source
  that is merely worded oddly. The questions are still the sheet's, verbatim.

  The cost is real and was weighed. He is marked by a teacher, not by
  chemistry, so if that workbook's answer key says *sulphur oxide* he loses
  a mark for the better answer. *Water* and *carbon dioxide* carry no such
  risk — no mark scheme refuses either.

- **A reaction says what is being done to it.** *Lead carbonate → lead
  oxide + carbon dioxide* was his book's, correctly copied, and still
  confusing: one substance on the left, two on the right, and nothing on the
  card to say why it fell apart. The answer is that you heat it. Reported as
  "is this phrased correctly?", which is what a card looks like when the
  chemistry is right and a condition is missing.

  **The first version of this rule was too narrow and was overruled, which
  is why it reads as it does now.** It applied the condition only where the
  equation could not account for itself — decomposition, where one reactant
  breaks into two, and photosynthesis, where light is the energy. Thirteen
  element-plus-element cards were deliberately left, on the argument that
  both reactants are named so the equation explains itself, and that
  thirteen cards each opening "when heated" would turn a naming drill into a
  conditions drill. That argument was put and the answer was to include the
  context anyway: *heat, stirring etc.* Twenty-two equations carry one now.

  **One shape, and it is the chemist's: in brackets immediately after the
  arrow.** *Iron + sulfur → (heated)*, *Magnesium + oxygen → (burned)*,
  *Eggs + milk + flour → (cooked)*. The sheet's own *(rusting)* was already
  in that shape and is the precedent. Two shapes shipped first — one card
  read *When heated:* at the front — and `check_site.py` now fails anything
  that puts a bracket anywhere else, because two shapes become five.

  *Burned* and *heated* are not the same word carelessly: burning is the
  reaction with oxygen, so the oxygen ones burn and the rest are heated.
  Lead is the exception among them — it oxidises on heating rather than
  burning. And *Iron + oxygen* appears twice on purpose, once *(burned)* and
  once *(in damp air — rusting)*: same reactants, same product, two
  conditions, which is the clearest thing on the page about why conditions
  matter at all.

  No condition is written where none is applied — the acid reactions, the
  displacements, respiration. The absence is not an omission.

  **Dissolving has no stirring or heating content on his sheet**, so none
  was added. Stirring, warming and smaller pieces all speed it up and all
  of it would be this site inventing material, which is the one thing this
  section does not do. It is also a physical change, not a chemical one.

  The check cannot catch a *missing* condition — a bare equation is valid
  JSON that renders and marks correctly. It asserts the shape, and that the
  count has not fallen below what the audit found.

- **Nothing identifying goes in.** The sheets carry a teacher's name, a class
  code and a school crest. None of those are in the repository and none
  should be: it is public, and they identify a real child's real school as
  surely as his name would. Same rule as `names.json`, and it covers the
  photographs themselves — the sheets are read and typed in, never committed.

  **His exercise book is the harder case and it has already come up.** The
  diffusion write-up records a class experiment by name: his own, in full,
  and three classmates', with their results beside them. The science on
  that page is good and went in; not one of the names did, nor the initials
  the diagram is labelled with. The same goes for the invented pupils the
  *Reactants and Products* worksheet hangs its questions on — *Sam mixed
  eggs, milk and flour* — which are dropped not because they identify
  anybody but because the chemistry is the question and a name is not part
  of it, so there is no reason to carry one.

  Dates in the book (**tachwedd**, **Rhagfyr**, *30 November*) stay out too,
  under the section's own no-dates rule.

- **His own notes contain mistakes, and the site does not copy them.** The
  class recap in his book has *Iron + oxygen → Iron dioxide*, which is not
  a compound, and leaves *calcium carbonate + hydrochloric acid* at one
  product when there are three. The standing instruction — actual chemistry,
  and if his book is wrong we do not follow it — covers his handwriting as
  much as the printed sheet, and this is the case it was really written for.
  Prefer a printed source where one exists; where only the book has it, the
  chemistry decides.

  One thing in the book settled an earlier open question rather than
  creating one. The class recap's first line is *Sulfur + oxygen → sulfur
  dioxide*, ticked, which is exactly what the drill was changed to when the
  CGP sheet's "-ide" rule would have given *sulphur oxide*.

- **Sulfur, not sulphur — and the drill accepts both.** Asked outright which
  it is, the answer turned out to be settled and findable rather than a
  matter of taste. IUPAC adopted *sulfur* in 1990, the Royal Society of
  Chemistry followed in 1992 and the British Standards Institution in 1993,
  the then Qualifications and Curriculum Authority recommended it for
  England and Wales in 2000, and — the signal that actually matters here —
  **WJEC's own GCSE Chemistry papers print "sulfur"**, which is his board.
  So the cards teach *sulfur*, *sulfide*, *sulfate*, *sulfuric*.

  **The first attempt at this was a hybrid and that was the real mistake.**
  Matching each source word by word gave *sulfur* and *sulfide* but kept
  *sulphate* and *sulphuric*, on the grounds that every source of his wrote
  those two with the "ph". That is not a spelling anybody uses: the two sets
  go together, and picking across them produces something more wrong than
  either. Match the system, not the word.

  Both spellings are nonetheless correct and both are accepted by the
  boards, and his own materials use both — the CGP book one way, the
  worksheet and his exercise book the other, sometimes on facing pages. So
  `also` on a recall item lists other answers that are marked **right**.
  Marking him down for the traditional spelling would be marking him on a
  style guide rather than on chemistry, and it is the kind of wrong mark
  that teaches him to distrust the drill.

  That is one attribute and one `.some()` away from silently doing nothing —
  an answer still renders, still marks, and simply calls the alternative
  wrong — so `check_site.py` types each declared alternative into its own
  card in a browser and asserts it is marked right. Proved by patching the
  built bundle to mark on the main answer alone.

  **It earns its keep well beyond the spelling it was built for.** Science
  skills is twenty-one cards of which fifteen carry alternatives, because
  almost every answer there has more than one honest form: *x* and *x axis*,
  *2/3* and *two thirds*, *Independent* and *Independent variable*, *A
  pencil and ruler* and *Pencil and ruler*. The question being asked is
  whether he knows where the independent variable goes, and an article or a
  trailing noun is not part of that. Where a card would be marking phrasing
  rather than knowledge, list the forms instead of picking one.

- **The science skills page is three printed grids and one list of his
  own.** The method checklist is his handwriting — *diagram or list of
  equipment, simple numbered steps in order, impersonal, imperative (bossy)
  verbs, exact measurements* — and the results-table criteria and the graph
  scoring grid are printed sheets stuck into the book, so both go in
  verbatim.

  **His own results table breaks one of the criteria it is stuck next to**,
  which is worth knowing and is not the page's business to say. The sheet
  requires all data including averages at the same level of precision, one
  decimal place; the last average in his table is written to four. That was
  raised with the parent and left off the page, which is the rule: a pack
  never tells the learner what he got wrong, and the criterion is drilled
  without any example attached to him.

  **The key-words sheet closed the fair-test gap, and it arrived last.**
  For a while this was recorded here as the one thin part of that revision
  line: independent and dependent variables were drilled, and a control
  variable — and the phrase *fair test* itself — appeared nowhere in the
  photographs. Asked whether it had been covered before, the answer from
  this repository and from every transcript on the machine was no, and that
  was said plainly rather than papered over. The sheet then turned up.

  It gives ten key words with a definition each — hazard, risk, independent,
  dependent, anomaly, continuous, categoric, **valid**, precision, accurate
  — and *valid* is the fair test: "answers the posed question while
  controlling variables except independent". Those ten definitions are the
  source and the cards are built on them.

  **The link from *valid* to *fair test* is this site's and not the
  sheet's.** The sheet never uses the phrase; the teacher's revision list
  uses nothing else. Joining them is necessary for him to revise the line he
  was actually given, and it is standard rather than invented, but it is a
  judgement and so it is written down here. *Fair test* is an accepted
  answer on the card, not the printed one.

  **The document it came in is not all source.** Each word arrived as a
  quoted "the sheet says" definition wrapped in a plain-English gloss, a
  bouncing-ball worked example and a quiz. Only the quoted definitions are
  the teacher's; the rest is somebody's explanation of them, and whether the
  bouncing-ball experiment is the class's own or an illustration written to
  carry the examples is not known here. So the cards use the quoted
  definitions and nothing else. The *say it* respellings are the document's
  rather than the sheet's, which is why they sit on `syllables`, where being
  slightly differently divided costs nothing — unlike an answer.

- **An answer that is a symbol is drilled by card, not typed.** One recall
  answer is the reaction arrow. Asking a twelve-year-old to type `→` is
  asking about his keyboard, so `symbol: true` keeps it on the flashcards and
  out of the typing drill, and the drill has nine of the ten.

- **So is a criterion for presenting work.** `cardonly: true`, the same
  mechanism for a different reason, and it came from the parent reporting
  that he was struggling with word equations and science skills — asking
  whether too much had gone in that he would not be tested on, and naming
  *what column a certain thing goes in* as the example. He was right.

  Set the 33 science-skills cards against the teacher's own line — *method,
  fair test, presenting results and graph **reading*** — and the key words
  and the method are squarely on it, while six of the eight graph cards were
  drilling graph **drawing**. They come from a scoring grid stuck in his
  book, which marks a graph he produces: *fill two-thirds of the space*,
  *title underlined*, *plot to within one small square*. The axes, the
  linear scales and the line of best fit are reading, and stay. Same with
  the table: *what do you draw it with — a pencil and ruler* is an
  instruction for producing a page, not knowledge.

  Seven cards carry the flag, and the typing drill went from 33 to 26.
  **Nothing was deleted**, which was the decision: they are his teacher's
  printed marking grid and they matter when he writes up a practical, so
  they stay on the flashcards he can flick through. A cut that removed them
  altogether would have looked like a tidier page and been a loss.

  There is a deliberate asymmetry worth not tidying away. *Which variable
  goes in the left-hand column* stays in the drill and *which goes in the
  right-hand columns* does not, although they are a pair. The left-hand one
  is what his own facts state and it reinforces *independent = what we
  change*; its mirror adds nothing the key words have not already drilled
  three times.

- **Nothing is drilled twice, and the count is how that was found.**
  Asked whether "31 to learn" was wrong, and the arithmetic was right — 31
  cards, 31 questions — but one of the 31 was a repeat. *Carbon + oxygen →
  (burned)* in **Name the compound** and *Carbon + Oxygen → (burned)
  \_\_\_\_* in **Fill the gap** are the same reactants, the same condition
  and the same answer, differing only in a capital letter and a blank.

  Neither was wrong where it sat. Both are verbatim from a sheet — the CGP
  "-ide" list and the worksheet's word box each happen to contain carbon
  and oxygen — and before the grouping they were twenty-two cards apart in
  one undifferentiated run. **The grouping is what exposed it**, by putting
  them on the same page under two headings.

  The one in *Name the compound* went, not the gap-fill: the fact above the
  drill lists the eight words for the eight gaps verbatim, so removing a
  gap would leave a sheet's own list with one word too many, while that
  group had thirteen instances of a single rule and loses nothing by having
  twelve. *Sulfur + oxygen → sulfur dioxide* still makes the "di-" point.
  Thirty now.

  **The condition is part of what counts as the same question.** *Iron +
  oxygen → (burned)* and *Iron + oxygen → (in damp air — rusting)* are the
  same reactants and the same product on purpose and must not be collapsed
  — they are the clearest thing on the page about why conditions matter at
  all. So the check keys on reactants **and** condition **and** answer, and
  that pair passes while the carbon pair fails.

- **The hub counts what the page asks, not rows in the data file.**
  Reported from use: parts 3 and 7 showed the wrong number of items to
  learn. The tile printed `recall.length`, and two topics hold rows that
  are deliberately not in the drill — science skills' seven presentation
  criteria and chemical changes' reaction arrow — so the hub advertised 33
  and 10 where those pages ask 26 and 9.

  Neither page was wrong on its own, which is why it survived: the hub's
  arithmetic was right about its own data and the topic pages were right
  about theirs. It is a disagreement *between* two pages, so the check has
  to read both — it parses each tile and then counts the inputs on the page
  it links to. Proved against the old count, which it names part by part.

  Part 3's number was never wrong; 31 cards, 31 questions. What was wrong
  there is that the tile still advertised the figure that had twice been
  the complaint, with nothing to say the page is now four short sets. So a
  grouped topic says so — *31 to learn, in 4 sets* — and that is the
  honest thing to read before deciding whether to open it.

- **A long topic is grouped, and the group is a deck as well as a
  heading.** The size problem under the cut above: science skills and word
  equations are 33 and 31 cards where the other five topics are 5 to 12,
  and both were one undifferentiated run of text boxes. Reported twice from
  use, the second time as *still way too much content*.

  Nothing is removed — all 31 are genuinely *read and write word
  equations*, so there is nothing honest to cut there. `group` splits them
  instead: *Name the compound* 13, *Fill the gap* 8, *Which side of the
  arrow?* 2, *Read the equation* 8; and *Key words* 12, *Writing a method*
  5, *Results tables*, *Graphs*. Consecutive cards sharing a group are one
  block, so the order in the file is the order on the page, and a topic
  declaring no groups renders exactly as before.

  **The deck is the half that earns it.** `flashcards.ts` takes the deck
  name from each card's `d` and *switches* decks rather than filtering, so
  passing the group there gives a chip per group and he can practise
  thirteen cards instead of thirty-one. That is the part that can vanish in
  silence: a template that kept passing the topic title renders perfectly —
  one chip, every card behind it — and nothing looks wrong. Proved against
  exactly that.

  The `<ol>` restarts at 1 in each block, which is the point. Four lists of
  eight read as four short jobs; thirty-one numbered in one run reads as
  one long one.

  `check_site.py` asserts both halves, because the obvious bug breaks only
  one: the card has to be **present** on the flashcards and **absent** from
  the drill. Proved against both — a filter that ignores the flag, and one
  that drops the card from the cards as well.

- **One of the sheet's own cells disagrees with itself.** Question 7 asks what
  a solid product from clear liquid reactants is called; the answer column
  says *Precipitate* and the syllable column beside it spells out
  *pre-cip-i-ta-tion*, which is a different word — the process, not the
  solid. The answer column is what he is marked against, so that is what the
  page teaches, and the syllables for that one are simply omitted rather than
  altered or invented. It was raised rather than silently fixed: a
  disagreement in the source is the teacher's to settle.

### The particle model

`StatesOfMatter.astro` and `states.ts`. The sheet gives three boxes and four
arrows; what a diagram cannot show is the thing it is *about*, which is that
the state is a consequence of how much the particles are moving. So it is one
box and one control, and the state label follows rather than leads.

- **The thermometer stops while the state changes, and that is the whole
  point.** Energy going in during melting breaks the lattice instead of
  adding speed, so the reading sits at 0 °C across the melt and 100 °C across
  the boil. The first version mapped energy to temperature linearly and
  climbed straight through both — which teaches the single thing students get
  wrong about this topic. A pretty animation that is wrong about the physics
  is worse than the static diagram it replaces.

- **The liquid took three goes, and each wrong one looked fine in motion.**
  First attempt: no repulsion and no weight, so the "liquid" was two clumps
  floating in mid-air. Second: weight added, but the random heat kick was
  bigger than the weight, so it filled the box top to bottom and was
  indistinguishable from the gas — the one distinction the picture exists to
  make. Third: a small kick, real weight and the damping of something
  viscous, and it pools with a free surface.

  None of that was visible by reading the code. It was found by scanning the
  canvas pixels and asking where the particles actually are: a solid in the
  bottom half in rows, a liquid pooled lower and flatter, a gas everywhere.

- **The probe was wrong before the physics was.** The first scan reported that
  even the *solid* filled the container, which cannot be true. It was counting
  the container's own outline, which paints pixels at the top and bottom edge
  whatever the particles do. Inset past the border, and require several lit
  pixels in a row so the two vertical sides do not register either. A
  measurement that disagrees with something you can see is the measurement's
  fault until proved otherwise.

- **Thirty big particles, not forty-four small ones.** The count and the size
  are one decision. Forty-four at r=8 filled five per cent of a text-width
  box, so the liquid was a puddle two deep across the floor — right for a
  wide tray, useless beside the solid it came from. Thirty at r≈18 in a
  26rem box fill about a third, so melting reads as the same stuff in a
  different arrangement. The canvas is capped narrow for the same reason: a
  beaker, not a tray.

- **The label names the change, and which change depends on which way you
  are going.** Rounding to whichever state is winning would have read SOLID
  at the moment the prose underneath said melting, so the plateaus are named
  for the change. But naming them for *heating* alone is only half right:
  the same plateau is melting on the way up and freezing on the way down,
  and the upper one is boiling and condensing. Drag back from gas and the
  page read BOILING while the particles were pulling together into a liquid
  — the one outright false thing on it, and it survived because the heating
  direction, the one anybody tries first, was right. All four of the words
  the sheet assesses now appear. `cooling` latches on a move rather than
  being read per frame, because standing still is a change of exactly zero
  and the label must not flip back when the slider comes to rest.

- **Five stops, not three jumps — and not six.** The row under the slider is
  Solid · Melting · Liquid · Boiling · Gas, in order, so it reads as the
  sequence the sheet draws and the plateaus sit *between* the states rather
  than beside them. The one marking where you are is filled, not merely
  outlined: in a row of five, a difference of border weight is not a
  difference anybody notices.

- **The two plateau stops say a temperature, not a process, and that was a
  reported bug rather than a preference.** Named *Melting* and *Boiling*
  they were right going up and wrong coming down: arrive at the lower
  plateau from the gas end and the heading read FREEZING with a filled
  button directly under it reading *Melting* — a control contradicting the
  heading in the same glance, with the explanation three lines away in the
  prose. The direction-aware heading above is what created it, by making
  the button the only part of the figure that still had one name.

  Every other way out is worse, and each was weighed. Both words on one
  button is twice the width, which makes the two plateaus the **widest**
  stops and inverts the scale the row has just become. A button that
  renames itself with the direction is wrong exactly when it is needed:
  standing at Gas and wanting to cool, you look for *Freezing* and read
  *Melting*. Dropping the highlight hides the symptom and keeps the
  contradiction. Making the heading stop following direction puts the false
  statement back.

  A temperature is true in both directions — water freezes at its melting
  point — it is two or three characters so the proportional row survives,
  and the thermometer already reads 0 and 100 at exactly these stops, so
  the row and the gauge now corroborate each other instead of arguing. The
  two words are still in the heading, in the prose, on the cards and in the
  typing drill, which is where he is assessed on them.

  The accessible name carries both processes, because `0 °C` alone tells a
  screen reader nothing about what the button does; `check_site.py` asserts
  it, proved by stripping it. The check also drives the stops by
  `data-stop` rather than by label now, so renaming one is not the same
  event as removing one.

- **The row is the scale: each stop is as wide as its stage is long.** Solid
  30% of the energy axis, melting 8, liquid 28, boiling 8, gas 26 — two thin
  slivers between three wide bands, which is the shape of the whole topic
  before he reads a word. `--share` is set per button in `states.ts` from
  the same `melt`, `boil` and `PLATEAU` the simulation uses, so the picture
  cannot drift from the physics.

  **Positioning them as points was tried first and shows nothing**, which is
  worth knowing before trying it again. The stops are the midpoints of their
  own stretches, so they land at 15, 34, 52, 70 and 87 per cent — 19, 18, 18
  and 17 apart, which is the even spacing they already had. The information
  is in the stretches, not the points.

  `min-width: max-content` is the floor and it is load-bearing: eight per
  cent of a phone's 358px is 29px, and a word does not fit in it. Every
  stop keeps its label and only the slack is shared out, so at 1280 the
  measured widths are 178/56/167/56/156 — all but exact — and at 390 they
  are 74/31/69/44/65. The phone case improved when the plateaus became
  temperatures: two characters need less floor than *Melting* did, so the
  compression that was the compromise is largely gone. Weak where it has to
  be is still the compromise; the failure would be the proportions going
  away, and `check_site.py` measures both: a plateau under 60% of the states
  either side at 1280, and nothing clipped or overlapping at 390. Proved
  against both defects — `flex: 1`, and the floor removed, which clips the
  plateaus to 27px.

  Six was the proposal — adding *evaporating* beside *boiling* — and it is
  one stage too many. The sheet labels the liquid-to-gas arrow *Evaporate*
  and the temperature it happens at the *boiling point*: one event under two
  words, not two stages. Two adjacent stops would have invented a stage that
  is on neither the sheet nor the simulation, and the rule above about
  inventing no science covers inventing structure as much as inventing
  facts.

- **A change of state happens to one particle at a time.** Each particle has
  a shuffled place in a queue and is wholly solid, wholly liquid or wholly
  gas; the figure-wide blend only decides how far down the queue the change
  has got. Without that, half way through boiling *every* particle was half
  liquid and half gas — and because the weight term scales with how much
  liquid is left, half a weight still beat half a kick and the whole box sat
  in a pool. Measured on the canvas, the Boiling stop filled 0.39 of the
  container with its top at 0.61, which are the liquid's numbers to two
  decimal places, and it held them for twenty-four seconds. **Boiling looked
  exactly like not boiling**, and the only reason it was ever noticed is
  that the new stop made it somewhere you deliberately stop.

  Queueing is also the better picture: particles leave the lattice one by
  one and fly off the surface one by one, which is what a particle model is
  for. At either end of a plateau it changes nothing, so the three states
  the sheet names are untouched.

- **Each particle is drawn in its own state's colour**, so a plateau is
  visibly a mixture — a teal pool with gold particles rising out of it — and
  not thirty identical balls with a different caption. The three hues are
  the run page's `--k-*` tokens, which is a borrowing rather than a
  separate palette; if the run's colours are ever re-cut, these move too.

- **The model now has checks, which it went its whole life without.** Three
  wrong liquids and one wrong boiling, every one found by scanning the
  canvas by hand and none by reading the code, and then the probe thrown
  away each time. `check_site.py` drives all five stops and asserts where
  the particles actually are, that both plateaus are flat and at 0 °C and
  100 °C, that each plateau draws two particle colours and each state one,
  and that the four words appear in both directions. Each assertion was
  proved against its own defect: the pre-queue physics, a linear
  thermometer, heating-only naming, and a stop row that never updates.

  **It takes the median of five frames, not one.** Particles bounce, so a
  single frame catches the flying ones wherever they happen to be: boiling
  measured 0.93 of the container on one run and 0.63 on the next, which left
  three points of margin on the threshold and a check that would have failed
  for no reason one morning. Five frames over a second and a half holds
  0.75–0.82 against a liquid's steady 0.27.

### The perfume experiment

`Diffusion.astro` and `diffusion.ts`. His book records the experiment and
what it showed — the further the smell travelled, the weaker it became — and
separately that the hot beaker spread faster than the cold one. Both are
findings about something invisible, written down after the fact, and neither
says why. The why is the topic.

- **Nothing pushes the particles, and this is the whole of it.** Give every
  particle a small rightward drift and the picture looks *entirely correct*:
  a cloud leaves the bottle and crosses the room. What it teaches is the
  misconception the topic turns on — that particles travel towards empty
  space, as though they knew it was there. They do not. Each one wanders at
  random and the cloud spreads only because a crowded place has more
  particles able to leave it than an empty place has to send back. The
  spreading is a consequence of counting, and `step()` has no term that
  knows which way is right.

  So the check opens the bottle in the **middle** of the room, where an
  unbiased walk has to grow both ways equally. A drift term passes every
  other assertion on the figure and fails that one.

- **The statistic was chosen by measurement, twice.** Comparing the left and
  right band counts was the obvious test and is too coarse: five clean runs
  gave skews of 2, 0, 0, 2 and 14 out of eighty, which leaves no gap between
  noise and a bug. The centroid of the lit pixels averages all eighty, and
  six clean runs of the shipped statistic peaked at 0.050 while the
  *weakest* planted drift — a sixteenth of one that is obvious by eye — sat
  at 0.181 or more. The threshold is 0.10, with the margins written in the
  check. Eighty particles is what sets that floor, so a tighter threshold
  needs more particles, not a smaller number.

- **The check was passing by luck before it was passing.** It inherited a
  390px viewport from the stop-row check, and at 390 the room is a third as
  wide: the cloud fills it almost at once and the centroid sits near the
  middle whatever is pushing the particles. Run there, the drift check
  passed against a planted drift it had been written to catch. It pins the
  viewport to 1280 now, and every number in it was measured there. A check
  that inherits its conditions from the check before it is a check whose
  conditions nobody chose.

- **The speeds were wrong twice, in opposite directions.** The first set was
  far slower and the physics was already right: at hot, after twenty-four
  seconds, exactly one particle in eighty had reached the far third. Real
  diffusion across a room is that slow, so nothing was wrong except that
  nobody would watch it. The correction overshot — hot then evened out in
  five seconds and the one thing the figure is for, the far side being
  weakest while it spreads, was on screen for four. They are timed against
  that **window** rather than against how fast the cloud moves: about 10 s
  to even out on hot, 22 on warm, 49 on cold, going as roughly 70/v².

- **Eighty particles, where the states model has thirty.** The two count
  different things. There, each particle is an object you follow through a
  change of state. Here nothing happens to any individual particle at all —
  the subject is the distribution, and a distribution of thirty is mostly
  noise: in thirds, one particle crossing a line moves the reading ten per
  cent.

- **It borrows the states model's furniture** — card, head, caption, a row
  of stops — rather than growing a parallel set that would drift by the
  second change. The canvas is the one real difference and it is deliberate:
  the states model is capped at 26rem because a liquid needs depth to read
  as a liquid, and this runs the full column because the subject is a
  distance being crossed. Same decision, opposite answer.

- **The release button shipped as the browser's default grey one**, and that
  is this file's `.exbtn` lesson happening a second time. It carries
  `.exbtn` in the markup, but every rule for `.exbtn` in `house.css` is
  written under `.exercise` or `.recall`, and this figure is neither — so it
  matched nothing and fell through. The DOM was perfect, nothing threw, and
  the light theme nearly hides it. **It was found by looking at a
  screenshot**, which is the third time that has been the thing that found
  it. The check now asserts the computed background against `--accent`,
  proved against the bug; "is anything painted?" would not have fired,
  because a browser default is something painted.

- **It holds still until the bottle is opened.** That is the honest way to
  meet `prefers-reduced-motion` for a figure whose entire subject is
  movement: nothing moves until a reader asks it to.

- **The phase latches, and both halves of it are one-way.** Reported from
  use: the label flickered between *Spread evenly* and *Reached the far
  side*. The phase was read fresh every frame off `evened`, which is a
  threshold on max minus min — and at equilibrium the spread sits *on* that
  threshold, so one particle wandering across a third line flips the label
  sixty times a second and takes the whole paragraph of prose underneath
  with it. The same shape as the `cooling` latch in `states.ts`, where
  standing still is a change of exactly zero.

  Hysteresis was the other candidate and is the wrong model: it still says a
  mixed room can come apart again and only makes it rarer. Latching says
  what is true — the far side, once reached, has been reached, and a closed
  room, once mixed, does not spontaneously un-mix. A dwell of forty frames
  before latching *even* stops one lucky frame sticking the label on while
  the cloud is still visibly bunched, which would be worse than flickering.

  **The instrument is the point of this one.** Polling the label at 160 ms
  caught one reversal in twenty-four seconds; a `MutationObserver` on the
  same run caught **twenty-three**, and a second flicker nobody had noticed
  — *Reached the far side* going back to *Spreading*, from the other
  threshold. A sampler can always miss a flicker between two samples. The
  check records every change and asserts the sequence never goes backwards,
  on two runs that were already happening, so it costs no extra time.

- **Assert the claim the source makes, not the tidier one next to it.** The
  first version of his conclusion as a check was the full chain, near >=
  middle >= far. It failed a correct build at 10 samples in 15 — a flaky
  check, which this file warns about twice already and which had now been
  written a third time. Measured over four runs, the chain held 59 times in
  61 and **near >= far held 61 in 61**: the middle band crosses the near one
  as the cloud passes through it, and nothing is wrong when it does.

  His book says the further the smell travelled the weaker it became, which
  is a statement about the two ends. That is what fails the run now; the
  chain is still counted and reported, because a drop in it is worth seeing.

  Samples are also only taken while the figure says it is still spreading.
  Once the counts have evened out there is no high and no low left, so the
  ordering is noise and counting it there measures nothing and fails at
  random.

## House rules for content

- **Nobody real appears.** Where a lesson needs a name it is invented and
  Italian, or a role. The Unit 1 dialogue runs between *You* and *Child*, and
  the slot where a name belongs is written `[name]`. Never a real name.

  **This covers pictures, not just names.** A version of the front-door mark
  arrived with a photorealistic child worked into the artwork and was not
  used. The banner now on the front door was asked about under the
  same rule and allowed: its figure is a black silhouette with no features,
  which is a pictogram rather than a likeness of anybody. The asking is the
  rule, not the answer — a permanent public history is why it happens before
  the commit. The rule was written about names and reads that way, but a likeness
  says more than a name does, and the site is public and its git history
  permanent — an image taken down later is still in the repository for good.
  Artwork of a person gets asked about before it is committed, not after.
- **Nothing is dated.** Timelines are `Year 1 · autumn` … `Year 2 · May/June`.
  No calendar years — the course does not start in a particular September. If
  an external deadline must be described, say what it *has* been and tell the
  reader to check their own year.
- **Do not assume how many children.** "A child", "them", "each learner". Where
  it genuinely matters, "if you are teaching more than one".
- **No pointing outside the site.** No local folders, no "see the tracker", no
  "in this folder". A reader has a browser and nothing else.
- **Check a claim against the rest of the page.** "Nothing but a recorder and
  these pages" sat directly above a box demanding a notebook for every session.

## The logo

There are four marks, and each belongs to one page — the front page of what
it names, and nothing below it.

`public/logo-site.png` is the DDB wordmark. It is the site's, so it goes on the
front door. `public/logo.png` is the Italian GCSE wordmark, which says so on
its face, so it stays on `/italian/`. `public/logo-french.png` is the Year 7 French
wordmark and stays on `/french/year-7/`. `public/logo-science.png` is the Year 7
Science wordmark and stays on `/science/year-7/`. None of them goes above a
lesson, a pack, a test, a topic or a deck, where it would compete with the
material rather than introduce it. `Base.astro` takes `logo="site"`,
`"italian"`, `"french"` or `"science"`; anything else gets none.

**The front door has a banner, not a mark, and it is a different animal.**
`brand/banner.png` is artwork with a ground of its own — graffiti lettering on
a green backdrop — spanning the window above the two doors. It is not a fourth
entry in `MARKS` and every rule below about the marks is false of it: it is
never keyed, because the ground is the picture; never quantised, because a
hundred colours of halftone is exactly the case a palette makes worse; and
never on `.on-dark`.

That last one was the request and it is the interesting half. `--mark-bg` is
the same navy in both themes *on purpose*, so a masthead wearing it is the one
strip of the site that ignores the colour switch. The marks need it — they are
lettering cut out of a card, with nothing of their own to sit on. The banner
does not, so the header goes back to `--paper` and follows the theme like
everything else. `check_site.py` loads the front door on a light device and a
dark one and fails if the header is the same colour twice; proved against the
bug, which reads `rgb(2, 18, 41)` both times.

**WebP, and the size was measured rather than assumed.** At 1024px this
artwork is 638 KB as PNG, 116 as JPEG and 78 as WebP. PNG is for the flat
lettering the marks are cut from and is the wrong tool for a picture; this is
the first image anybody loads. Two widths, a phone's and a desktop's, through
`srcset`.

**It is cropped at every width, not shown whole.** Left to its natural 1.83:1
it is 787px tall on a 1440 window — the entire screen, with both doors below
the fold — and on a phone, where nothing is cropped, the backdrop green shows
above and below the artwork. One `height: clamp(170px, 26vw, 380px)` with
`object-fit: cover` crops the same way everywhere: top and bottom, which is
backdrop, never the sides, where the lettering runs to both edges.

`public/logo-site.png` is still generated and is now on no page. Kept, because
the banner is a trial: putting `logo="site"` back on the front door restores
the old masthead whole.

**All four front pages are a dark band and the mark, and nothing else.**
The marks are drawn for a dark ground, and on the light theme's white card
they sat on nothing. `.masthead.on-dark` is the band — the brand's navy, the
same value as the manifest's `theme_color` and the drawn favicons' background,
so the band, the browser tab and the app icon agree. It is `--mark-bg`, defined
once on `:root` rather than twice, because unlike the themed tokens it is the
same colour in both themes; that is the whole point of it.

Only a page with a mark gets the band, so a lesson's masthead is still a
heading on the page's own paper. Turning every masthead dark is the easy way
to get this wrong, and `check_site.py` visits five unmarked pages to say so.

**The band is full width and is measured wide.** An inset band reads as a box
round the mark rather than as a header. The content column is 60rem, so on a
phone an inset band is exactly as wide as the window and the check cannot tell
the two apart — the first version of it ran at 390px and passed against a band
deliberately given a `max-width`. It runs at 1280 now.

**The front door has no heading, so its mark carries the h1.** The eyebrow,
the heading and the standfirst were taken off that page: the mark says the
site's name better than a line of type, and the two doors say the rest. Two
things had to change with them. The masthead rendered only when there was a
heading, so removing the words would have removed the mark too — a front page
with no branding at all, and nothing in the build to say so. And a page needs
an h1, so when there is no heading the mark goes *inside* one and its alt text
becomes the page's accessible name. A front page with no h1 looks perfectly
fine in the markup and gives anybody arriving by search or by screen reader a
page with no name.

**No marked page has a heading any more.** There was a rule here that a
heading under a mark had to say something the mark did not — "Which one?"
under the site wordmark, "Italian at home" under the Italian one — enforced by
a check that failed when a heading matched its mark's alt text. All three
mastheads are now the mark alone, so that check could never fire again and was
replaced by the live version of the same intent: a marked masthead has no
words in it at all. The h1 comes from the mark, as above.

What the words said has not gone: each page's `description`, which is what a
search engine and a shared link show, still carries it.

**A supplied cut-out is not a cut-out until it has been looked at.** The DDB
wordmark arrived as a PNG with an alpha channel already set, and the alpha was
wrong: strictly binary, 0 or 255 with nothing between, and whole patches of
the green card left opaque — a circle bottom left, another bottom right, a
patch above the second D. They read as olive smudges on cream and holes on
navy. Corner alpha would never have found them, because the corners were
already clear. `dechroma()` keys the card out on two tests, because neither
catches the other's case: any pixel where green beats both other channels,
and any pixel within 100 in RGB of the card's own colour, which finds the
blended edge pixels whose green no longer dominates. Then it clamps green to
the larger of the other two channels, which removes the keyed-image rim and
touches nothing else — in red, blue, yellow, black and white, green is always
the middle channel or the smallest.

**"Is it green?" is not the test; "is it *that* green?" is.** The first
version of the check failed a correct file 424 times. Yellow blended with
blue makes green, this artwork has yellow shapes against blue ones, and every
downscale averages the boundary. The check measures distance from the card's
sampled colour instead.

**Quantise the alpha with the colour, not beside it.** `quantise()` used to
split the alpha off and put a full eight-bit channel back afterwards. On flat
artwork that costs nothing; on comic halftone, where every dot is its own
island of alpha, it cost five times the file — 256 KB against 49 KB for
output that differs by a mean of three parts in 255 over either theme. On the
page everybody loads first.

**Pillow's `resize` already handles alpha.** The usual advice is that it
averages the colour behind transparent pixels into the ones beside them and
that you must premultiply by hand. A hand-rolled premultiply was written,
measured against a plain `thumbnail` and found byte-for-byte identical, so it
was taken back out. A guard that prevents nothing, with a comment saying it
prevents something, is worse than no guard.

**Keyed, not flooded.** The French mark arrived on white to begin with and
was flooded out from the border; every replacement since has arrived on the
green card, so `dechroma` is the path and `transparent()` is not. All four
sources are PNG, because all four carry an alpha channel that cannot simply
be thrown away — though how much it can be trusted now varies: the site
wordmark's is binary with patches of card left opaque, and the three later
ones arrive with a real 256-level channel and clear corners. The keying is
still what cuts the card out of the three that have one to cut.

**The three section marks are now one set**, all 600x328 and all built the
same way, and each says what it is on its face — DDB Learn Italian, Learn
French, Learn Science — so each page's `h1` is the mark's alt text and reads
the same way. `logo-site.png` is the odd one left: the old comic wordmark,
600x355, on no page since the banner took the front door.

**A check written for one mark has to be written for all of them.** This has
now been got wrong twice, the same way both times: a check written in the
block of one mark, naming one file, that quietly waves the next mark through.
First the reserved-size check, which lived inside the site logo's block, so
replacing the French artwork with one of a different shape sailed past it —
`mark_reserves_right_space()` now, and every mark goes through it. Then the
corner-alpha check, which named `logo-french.png` by hand and would have
passed a science mark still sitting on its green card.

So there is one `MARKS` list in `check_site.py` and every check reads it.
**Add a mark there and nowhere else.** The French block that duplicated half
the loop is gone; adding to the list is now the whole job, and anything that
cannot be written against the list is a check that will be missed.

**A wordmark drawn on white has to have the white cut away**, or it is a
glaring rectangle on the dark theme — and that is invisible while you work in
the light one. `make_icons.transparent()` floods inward from the border and
stops at the artwork, so enclosed white survives: the French mark's own white
lettering, the word YEAR, is ringed by a dark outline and comes through the
cut intact. `check_site.py` reads the served PNG's corner alpha in the browser.
It also reads `naturalWidth`, because an `<img>` that failed to load still
lays out at its `width` and `height` attributes — the box measures right and
the page is empty where the mark should be.

A third place carries the mark: the breadcrumb bar, as the drawn D at 20px.
It is the only branding on a lesson or a pack, where the wordmark would
compete with the material. It goes *inside* the centred `.crumbrow`, not
before it — the row is narrower than the body and has its own centring, so a
mark outside it pins itself to the window's edge and drags the crumbs out of
line. `check_site.py` measures the row's centring and the mark's position at
two widths.

The artwork both are cut from lives in `brand/`, outside `public/` because it
is a source rather than something the site serves. `tools/make_icons.py`
regenerates everything from it and needs Pillow.

Neither mark survives being shrunk to a favicon, so 32px and 16px are a drawn
D in the brand's yellow on its navy — one shape, the right first letter, and no
dependency on a font. Build it from masks: the first attempt painted the bowl
over the stem and squared the left edge off afterwards, which erased the stem
and produced something that read as a C.

**The comic wordmark is not an icon, and was tried.** `brand/wordmark.png`
was offered as a favicon, squared off to 512px. At 32px it is coloured mush
beside the drawn D — four colours, a halftone texture, an outline and a
tagline inside 32 pixels — and at 16px there is nothing at all. As a
home-screen icon it is no better: its content is 432x255, a wide mark on a
square canvas, so it leaves empty bands top and bottom and its letters come
out about half the size of `brand/appicon.jpg`'s, which is composed for a
square. Rendered side by side at 180, 96, 64, 32 and 16 and decided by
looking. The icons stay as they are.

**The app icons are upscaled and should not be.** `brand/appicon.jpg` is
272x271, so `icon-512.png` is a 1.88x enlargement of it. 192 and 180 are
downscales and fine. If a square-composed mark ever arrives at 512px or more
— letters filling the frame, no tagline — it fixes that and can take every
size above 64px. The two smallest stay drawn whatever arrives.

**The manifest is generated**, at `src/pages/manifest.webmanifest.ts`. As a
static file in `public/` it hard-coded the old repository name in `start_url`,
`scope` and every icon path, so the rename broke the installed app and nothing
said a word — no build error, no console message. Anything carrying the base
path has to be generated.
`tools/make_icons.py` derives every icon from it and needs Pillow.

**All four marks are generated. Three go through `dechroma` and the Italian
one must not.** It used to be a circular roundel committed straight to
`public/` with no source in `brand/` at all, so nothing regenerated it and
nothing checked it; it is `brand/italian.png` now and `make_icons.py` builds
it like the others — except for the key.

**Keying is safe only on artwork with no green of its own**, which the
`dechroma` docstring has always said and which was true of three files:
red, blue, yellow, black and white, where green is the middle channel or the
smallest, so "green on top" is only ever the card. The Italian mark is not
one of those. Lime drips, the outline round DDB, the swoosh under the
lettering, the olive branch and both Italian flags are green, and keying it
deleted every one of them — including, on a mark for an Italian course, the
green of the flag. **The result still looked like a finished piece of
artwork**, which is why this needs a guard and not care.

Its own greens cluster 30 and 51 away in RGB from the card's, so no radius
separates them. Two obvious guards were tried and both fail, for the same
reason: "does it contain green" and "does it contain green far from the
card's" each count the card itself, because a card left opaque is a large
green region and so is green artwork. The site wordmark trips both.

What separates them is the *shape* of what would be cut. Card spill is a rim
one or two pixels wide around everything and card left opaque is a few
blobs; green artwork is lettering. So `key_is_solid()` erodes the mask twice
and reports what survives: 6% for the science mark, 11% for the French, 30%
for the site wordmark — those are its blobs — and 52% for this one.
`make_icons.py` refuses to key above 40%. Calibrated on four files, so it is
a prompt to go and look rather than a law, and **looking means rendering the
mask**: an outline is spill, lettering is artwork.

A mark that is not keyed is trusted to arrive cut out, so that is checked
instead of assumed — a real alpha channel rather than a binary one, and
clear corners. Both halves were proved by planting them.

`check_site.py`'s "no background-green survived" check now runs on the keyed
marks only, because on this one the card's colour and the artwork's are the
same colour and the question has no answer. It counts what it looked at and
fails below two, or the keyed flag could be turned off one mark at a time
until the check was passing on nothing.

**The science mark arrived already cut out, and that is the first one that
has.** Its alpha is a real eight-bit channel rather than the binary 0-or-255
the other three came with, and no patch of the card survived. It still goes
through `dechroma`, because the soft edge is green: the keyed mask is the
outline of every letter and of the pink cloud, and nothing in the interior.
Composited on the navy band before and after, the difference is the olive
fringe going away.

Its yellow is why the despill count looks wrong. In the other three, green is
the middle or the smallest channel in every colour the artwork uses, so the
clamp touches about one pixel in fifty; here the yellow lettering has green a
hair above red, so it touches one in seven. The shift is 6 parts in 255 on
average and 14 at worst, which is nothing to look at, and the alternative is
a per-file threshold — which is how four marks start drifting apart. Measure
before changing it.

**"Is it near the card's green?" is not the test either; "is it *shaped*
like the card?" is.** Every mark picks up a rim of near-transparent pixels
at the resize, because averaging the artwork against the blanked
`(0, 0, 0, 0)` behind it drags it toward black — and this artwork's cyan,
dragged toward black, is a dark teal 83 away in RGB from the card, inside
the radius. The science mark failed on 212 of them. The same rim is on all
four marks; the quantiser and the browser canvas's premultiplied round-trip
happened to move three of them out of the radius, so three were passing by
luck. A check passing by luck looks exactly like a check passing.

What separates them is the shape, not the distance: the card's green sits 90
above its blue, and the teal rim sits below its own. So the test is
proximity **and** `green - blue > 20`.

**And that edge test cannot be made to fire through the real pipeline, which
is worth knowing before trying.** The bug it names — the resize averaging the
card in from behind the transparency — needs an un-premultiplied resize, and
Pillow's is not one; planting the green under the cleared pixels and resizing
produces a byte-identical file. It is proved against a halo composited in by
hand, which is what artwork arriving already resized badly would look like.

That also emptied the stylesheet's default. `.logomark` was the roundel —
150px wide and pulled 0.35rem left to take up the air inside its ring — with
the two wordmarks overriding it. All four are wide wordmarks now, so there
is one rule and no exceptions. If a roundel ever comes back it needs its own
class, not a change to the default.

**`transparent()` is still there and is now used by nothing.** It flood-fills
white inward from the border, which is right for artwork on a white card and
wrong for these, which arrive on green with an alpha channel that has to be
ignored. Left in place because the next piece of artwork may well arrive on
white again.

## House rules for code

- **Scoped styles do not reach elements JavaScript creates.** Astro scopes a
  component's CSS with a `data-astro-cid-*` attribute that only elements written
  in the file receive. `document.createElement("button")` gets no such
  attribute, so `.chip { … }` in `Flashcards.astro` compiled to a selector that
  could never match and the deck chips rendered as bare boxes reading
  "Vowels5". Hang such rules off a static ancestor — `.decks :global(.chip)` —
  which is in the markup and does carry the attribute.
- **Inline HTML in a prop needs `set:html`.** `lead`, `insist` and
  `contingency` items carry `<em>` and `<strong>`. Rendering them as `{value}`
  prints the tags.
- **MDX is JSX, and so is an `.astro` template.** Void tags self-close, a list
  item must be on one line, and a bare `<` in prose is read as a tag.

  **A newline between a closing tag and the next word is deleted.** Wrapping
  a paragraph as `…are <strong>physical</strong>\n  changes:` renders as
  *physicalchanges*, with no space, and the same for a line that begins with
  `<em>`. It is invisible in the source — the markup is correct and reads
  correctly — and it is only visible in the rendered page, which is where it
  was found. Keep a tag on the same line as the words either side of it, or
  use `{" "}`.
- **Two rules that set different properties both apply, and one can undo the
  other.** An answered quiz option is `disabled`, so it takes no more clicks,
  and `.exbtn[disabled]` dims to `opacity: 0.4`. It is also the feedback, and
  `.exbtn.right` paints it green — so both rules applied, in full, and the
  marking arrived at forty per cent: the green read as a grey-green and the
  red as a faint pink. Nothing was overridden, nothing was missing, and the
  DOM was perfect; it had simply been turned down. Every `choice` exercise on
  the site had shipped like that. Found by looking at a screenshot of the new
  run page, measured in the browser, then fixed once in `house.css` for all of
  them — a button with nothing to say still dims.
- **`[hidden]` is the weakest rule in CSS.** Any class that sets `display`
  beats the browser's own `[hidden] { display: none }`, so an element whose
  `hidden` property is perfectly true sits there on screen — and the DOM looks
  right, which is why it survives review. `house.css` now forces it globally.
  Assert the computed `display`, not the attribute.
- **`:global()` is Astro `<style>` syntax, not CSS.** `src/styles/house.css` is
  imported as a plain global stylesheet, so a rule written
  `.exercise :global(.exbtn)` there is invalid and the browser drops the whole
  rule. It does not look dropped: the element falls back to the browser's own
  grey button, which is why an assertion that only asked "is anything painted?"
  passed against the bug. Assert the actual value — the computed background
  against `--accent` — and prove it fails before calling it done.
- **The dark tokens exist twice, and the duplication is checked.** Once under
  `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])`,
  which is what a browser with no JavaScript gets, and once under
  `:root[data-theme="dark"]`, which is what the colour switch sets. CSS cannot
  share one declaration between a media query and a selector, so the two
  copies drift — `check_site.py` loads the site on a dark device with no
  override and on a light device with the switch forced to dark, and fails if
  any of the seventeen tokens differ. Add a token and add it to both blocks
  and to that list.
- **The saved theme is applied inline in `<head>`.** From the bundle it would
  run after the first paint, so a page set to dark arrives white and then
  turns. "Match my device" means no attribute at all, not a third value.
- **Text on a solid accent block uses `--on-accent`, never `#fff`.** The light
  theme's accent is a dark red and the dark theme's is a light salmon; white
  serves the first and fails the second at 2.7:1. `check_site.py` measures it
  in both themes and was proved against the bug.
- **Some browser globals cannot be assigned over, and fail silently.**
  `window.speechSynthesis` is a read-only accessor on `Window.prototype`, so
  `window.speechSynthesis = stub` in a non-strict script does nothing at all
  and throws nothing either. The voice checks appeared to find eight real
  failures before this was spotted — the test harness, not the site, was
  broken. Use `Object.defineProperty(window, name, { value, configurable: true })`,
  and have the stub assert it installed, so a harness that failed says so
  instead of reporting the page as broken.
- **An assertion gated on something optional may never run.** The wi-fi
  warning on the voice picker was checked only when a picker existed, and the
  case it was written for had a single voice, so no picker rendered and the
  check was dead code — it passed against a build with the warning removed.
  Proving an assertion against its bug catches this and nothing else does.
- **Shown is not the same as visible, and the checks knew only the first.**
  The `.sayit` rules were deleted by accident — a slice meant to remove the
  old voice picker took the whole block after it as well — and the speakers
  shipped like that for several commits with everything green. The button was
  in the DOM, it was not `hidden`, its computed `display` was `inline-block`,
  and it held a perfectly good `<svg>`. But that SVG carries a viewBox and no
  width or height attributes, so with no CSS to size it, it laid out at 0x0:
  beside every French word was an empty grey browser button. It took somebody
  looking at the site to find it.

  So a check on something a person is meant to see measures the thing they
  see — the glyph's box, and that the button is not the browser's default one
  — and not merely that an element exists and is not hidden.
- **A size assertion on something correctly hidden fails a correct build.**
  The run's answer carries a speaker, and the check measured its glyph —
  because a glyph laying out at 0x0 is the bug that shipped once. Played on
  a device with no French voice, where the speaker is *supposed* to be built
  and left hidden, a hidden element has no box at all, so the measurement
  came back 0 and reported the right behaviour as the defect. Measure the
  glyph where there is a voice; where there is not, assert the thing that
  should be true there instead — that the speaker is not visible. Two
  assertions, one per device, rather than one that is wrong on half of them.
- **A card that deliberately shows nothing has nothing to key on.** The check
  plays a run and answers a repeated card with what it revealed the first
  time, which means telling two cards apart by what is on them. The typed
  listening card shows no French and no English on purpose, so every one of
  them keyed identically, the replay typed the wrong answer, and one card
  came round 230 times until the step limit stopped it. Its audio *is* its
  question, so that is what it is keyed by. The reading is general: when a
  check identifies something by what is on the screen, a feature whose point
  is an empty screen will break it, and it breaks as a hang rather than as a
  failure.
- **`display` does not reach inside a closed `<details>`.** What the browser
  leaves unrendered is the element's own content slot, not its children, so
  `details > p { display: block !important }` does exactly nothing — the
  computed style of that paragraph is `block` while nothing is on screen. It
  is the `[hidden]` lesson inverted: there the style lied by saying shown,
  here it lies by saying shown while the element has no box at all. The
  measure that tells the truth is the box: `is_visible()`, or
  `getClientRects().length`.

  This mattered the moment the notes started folding by default. A closed
  `<details>` prints as its heading alone, so every printed pack would have
  lost every note — and the print rule written for the old behaviour was that
  very `display: block !important`, which had been correct when the notes
  were open and became a no-op the day they were not. Two things fix it now:
  `::details-content` in the print stylesheet, which addresses the slot but is
  a recent pseudo-element, and a `beforeprint`/`matchMedia` listener in
  `Base.astro` that opens the notes and shuts them again. `check_site.py`
  drives printing twice, once with scripts off, because either half alone
  would hold and a dead half looks exactly like a live one.
- **A surgical slice of a file takes everything between the two anchors.**
  `s[:s.index(start)] + s[s.index(end):]` removed four rules nobody meant to
  touch, because the block being removed was not the only thing before the
  end anchor. Where a stylesheet is edited by cutting a range, print what the
  cut contains before writing it, or match the rules by name.
- **"None of X" passes for free on a page with no X.** "No speaker on the
  pronunciation column" was asserted against the greetings pack, which has no
  pronunciation column — only the speaking-answers pack does. It passed with
  both of its guards deliberately removed. Any check of the form *none of
  these are wrong* has to assert first that there was something to be wrong:
  count the cells, fail if the count is zero, and say that the check is
  passing vacuously.
- **A guard worth having twice is a guard that needs both halves removed to
  prove the check.** That same column is kept silent by the template not
  marking it and by `sayfrench.ts` refusing `.say` outright. Removing either
  one alone leaves the other holding, and the check correctly stays green —
  which looks exactly like a dead assertion. Remove both to prove it fires,
  then put both back.
- **A runner can quietly ignore a field the schema allows.** `runReveal` never
  rendered `ex.text`, so *A text you have not been taught* shipped asking the
  reader to find words in a French passage that was in the page as JSON and
  never on the screen. Nothing failed: the data was valid, the exercise
  rendered, the questions appeared. If the schema offers a field, something
  has to assert that the page shows it.
- **The bug can be a rule that does not exist, and reading finds nothing.**
  The site had no style for a link in prose, for its whole life. Every link
  is painted by the component that owns it — `.crumbs a`, `.pagenav a`,
  `footer a`, the card grid's `a { color: inherit }` — so each one looked
  right, and a link written in an ordinary sentence fell through to the
  browser's `rgb(0, 0, 238)`, underlined and blue in the middle of a
  cream-and-oxblood page. Seven of them, on five pages, four from the
  start, one being the only route to the run page from *Mix it up*. Nothing
  in the stylesheet was wrong; grepping for the broken rule finds nothing
  because there is no rule. `check_site.py` now measures every link on
  every built page against the browser's own blue.

- **Prove a site-wide style change by diffing every instance, before and
  after.** `main a` ties with `footer a` on specificity — the footer is
  inside `<main>` — so the new rule silently repainted all fifty back-links
  from `--ink-faint` to accent red, and the page it was written for looked
  perfect. The snapshot said 57 links changed where 7 should have; the fix
  was to break the tie (`footer a, main footer a`) rather than to rely on
  source order, which is invisible and reorders itself the next time
  somebody tidies the file. Scanning the computed colour of all 384 links
  takes seconds and is the only thing that would have caught it.

- **Always name the encoding.** `read_text()` and `write_text()` without
  `encoding="utf-8"` are how the decks came to say *cittÃ* and *â* instead of
  *città* and an em dash — text already in UTF-8, decoded as Latin-1 and
  encoded again. It survived a month because nothing throws.

## Before committing

```
npm run build
python3 tools/check_all.py
```

`check_all.py` runs five checks now; `check_french.py` needs nothing and so
runs everywhere, CI included.

Then read the unit, against the list above. That runs all five and says which
of them did not run — a skipped check and a
passing check look identical otherwise. `check_site.py` needs a build and a
browser; the two vocabulary checks need `tools/spec.txt`. CI has neither the
specification nor a browser, so it runs `check_text.py` alone and the rest are
yours to run before you push.

`check_site.py` catches a crash and reports it as a finding rather than dying
on it. A step that throws — a selector timing out because the thing it drives
is gone — used to end the run and take every finding made before it with it.
If you add a step that drives something, guard it the way the Back-button
checks do: a missing control is a finding, not an exception.

`check_site.py` is not decoration. Every failure this project has shipped was
silent — nothing threw, the page just looked wrong — so it asserts computed
styles and positions, not only text. **When you fix a bug of that kind, add the
assertion that would have caught it, and prove the assertion fails against the
bug before you call it done.** Every guard in these tools was verified that way,
against the actual defect it exists for.

**Verify in the browser, not by grepping the HTML.** Astro's entity encoding
does not match what you expect, and a `grep` that returns 0 will convince you a
working feature is broken. It has already happened once.

## Publishing

Push to `main`. The workflow checks, builds and deploys.

**Give the live link every time something is deployed.** Not "it is live" —
the URL, clickable, in the reply, so it can be opened without going looking
for it. The page that was just changed, and the front door with it when the
change is wide. Asked for directly, and easy to let slide once the work
itself feels finished.

Work it out rather than storing it, for the same reason the base path is
never written down: a GitHub project page is served from
`https://<owner>.github.io/<repo>/`, and `git remote -v` plus the repository's
*current* name give both halves. The repository has already been renamed once
and the old remote URL still redirects, so a URL copied from an earlier
session or from the remote can be stale while everything still appears to
work. Checking it returns 200 before posting it costs one request.

**The base path follows the repository's name and is never written down.** A
GitHub project page is served from `/<repo>/`, so `astro.config.mjs` reads it
from `GITHUB_REPOSITORY` (falling back to the checkout directory, overridable
with `BASE_PATH`), and `check_site.py` reads it back out of the build. Hard-code
it in either place and a rename leaves every stylesheet pointing at a path that
no longer exists — the site comes back unstyled with nothing in the build log to
say why. Renaming the repository is the only way to change the URL, and the
workflow must be re-run afterwards so the pages are rebuilt. Ref deletions and general outbound HTTPS are
blocked from the agent sandbox, so deleting a branch or opening the live URL is
a job for whoever is at a real machine.
