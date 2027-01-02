---
name: anki-saa
description: "Turn the subtitles (.srt) of an AWS Solutions Architect Associate (SAA-C03) video course into Anki cards, a few lessons at a time. Checks facts against AWS docs, writes exam-style scenario, compare and limit cards in simple English, shows a preview, and adds them to Anki (decks under 'aws saa') only after the user approves. Also makes cards from missed practice-exam questions and finds services the course does not teach. Use when the user studies for AWS SAA and wants cards from lessons (e.g. 'lam the bai 11-17'), pastes a missed exam question, or runs /anki-saa."
argument-hint: init <srt folder> | batch <lessons> | push | miss <question> | gaps
allowed-tools: Bash(python3 *)
---

# Anki SAA

Arguments: `$ARGUMENTS`

Goal: pass SAA-C03 and still remember the ideas at work. The exam gives a
situation and a constraint, then asks for the best choice. Cards train that
choice. Reviewing is the bottleneck, not making cards, so make few good ones.

Script: `P=<skill-dir>/scripts/saa.py` (needs the sibling skill `anki-tech`).
Work folder: `~/Documents/anki-saa/`. Course text and cards stay there, never
in this repo, because the repo is public.

Decks:
- `aws saa::1 lessons::<section>::<lesson>`: one small deck per video. Only
  lessons that have cards get a deck.
- `aws saa::2 gaps`: services in the exam guide that the course misses.
- `aws saa::3 exam misses`: from practice-exam questions the user got wrong.

Do only the mode asked for, then stop.

## Mode `init`

1. `python3 $P init <srt folder>`.
2. Write `sections.txt` in the work folder: about 20 groups in course order,
   one per line, e.g. `01 accounts and first steps: 1-17`. Late "update"
   lessons go to the section of their topic. Run `init` again until no lesson
   is missing.
3. Write `services.txt` from the in-scope services page of the current exam
   guide: `AWS Shield | shield` (name, then words to search for).
4. With Anki open: `python3 $P decks`.

## Mode `batch <lessons>`

A batch is 3 to 6 related lessons. Short intro lessons can go in a bigger one.

1. `python3 $P read <lessons>` and read all of it. Also read the user's notes
   if they give any; `??` in them marks what they did not understand.
2. If the user just watched the lessons, ask 3 short recall questions first,
   one message, and use the answers to see what is shaky. Skip this when the
   user only wants the cards.
3. Look for overlap: search the ids and fronts in `cards/*.txt`, and the later
   lesson titles in `course.json`. If a later lesson teaches the point fully,
   leave the card for that lesson.
4. List every knowledge point in `cards/<first>-<last>_points.md`, one table
   row each: lesson, point, grade, card id or the reason for no card.
   - A: the exam can turn it into a choice. Gets a card.
   - B: useful, but unlikely in the exam or already known. No card by default.
     General IT basics (OSI, TCP, binary, what MFA is) are B, unless the user
     marked them `??` or AWS has its own twist.
   - C: story, course admin, console clicks. No card.
5. Check facts (see "Facts").
6. Write `cards/<first>-<last>.txt` (see "Cards").
7. `python3 $P check <file>`, fix all errors and warnings, then
   `python3 $P preview <file>`.
8. Show the user: the cards, what the course has wrong or old, and the points
   without a card. Do not push. Wait for a clear yes; the user may drop or
   change cards by id.

## Mode `push`

Only after the user approved the cards: `python3 $P push <file>`. Use
`--update` when cards that are already in Anki were changed. Report the count.

## Mode `miss`

The user pastes a practice question they got wrong. Find the reason: did not
know it, mixed up two services, or missed a word in the question. Write 1 or 2
cards for the idea, never a copy of the question, with ids `M1`, `M2`... in
`cards/misses.txt`. For a mix-up, write a `compare` card. Then steps 5, 7 and 8
of `batch`.

## Mode `gaps`

`python3 $P coverage` marks services that no lesson really teaches (`GAP`).
It counts words, so check the marks by hand. Propose the most important ones,
then write cards from AWS docs with ids `G1`, `G2`... in `cards/gaps.txt`.

## Facts

Subtitles are made by speech-to-text and the course gets old.

- Fix words that sound alike before you use a sentence. Real example:
  "a synchronous" for "asynchronous" turns the meaning around.
- Look up AWS docs (search the web, read the page) before any card about: a
  number or limit, encryption, backups, a default setting, what a policy can
  or cannot restrict, a service that was renamed or closed, or "best
  practice". Memory is not enough.
- When docs and course differ, the card follows the docs, gets the flag
  `updated`, and `W:` says what the course says.
- Not found in the docs: flag `check` and tell the user.

## Cards

Budget: about 6 to 10 cards per batch, fewer for intros and demos. Never pad.
Over 10 needs a reason.

Types, over the whole course: about 45% `scenario`, 30% `compare`, 25% `limit`
(a condition, default or number that decides a design). No multiple choice
(the user would remember the options) and no cloze.

    ## 0202.1 | scenario | resilient | rds | updated
    Q: A bad deployment **corrupts** data in an RDS database. The team has a
       read replica and automated backups. How should they recover the data?
    A: Use **point-in-time recovery** to restore to just before the deployment.
    W: RDS restores the data to a new DB instance.
    T: Do not promote the replica. The bad data was probably copied there too.
    V: corrupt = làm hỏng dữ liệu
    E: A read replica copies every change, so it copies bad writes too. Backups
       keep the past: a daily snapshot plus the transaction logs. RDS uses both
       to rebuild the database as it was at the time you choose.
    X:
    > 14:00  bad deployment changes the orders table
    > 14:01  the replica has the same bad data
    > 14:30  restore to 13:59 -> new DB instance with good data
    C: **accidental delete** or **corrupted data** points to backups, not replicas.
    S: Lesson 0202, 0203. RDS docs: Point-in-time recovery

- Header: id (`<lesson>.<n>`), type, exam domain (`secure`, `resilient`,
  `performance`, `cost`), service in lower-case, then flags (`check`,
  `extra` = not in the lesson, `updated` = the course is old).
- English at CEFR B1 to B2 (about IELTS 6.0): short sentences, common words,
  easy to say out loud. Keep the exam's
  own phrases ("least operational overhead", "cost-effective", "decouple") and
  explain them in `V:` the first time. Vietnamese only in `V:`, at most 2
  entries, one `V: term = meaning` line each.
- `Q`: one situation, one question, only one right answer. No yes/no. The
  question must not give the answer away.
- `A`: max 25 words. This is the only part the user grades, so the key term
  belongs here, not in `W:`.
- `compare`: `Q` names what to compare, so the user knows what to recall. `A`
  can be a table of at most 3 rows and 40 words:

      Q: RDS Multi-AZ instance vs read replica: compare **replication** and
         **main purpose**.
      A:
      | | Multi-AZ | Read replica |
      | Replication | Synchronous | Asynchronous |
      | Purpose | High availability | Read scaling |

- Service tag: the short name as in `services.txt`, without AWS or Amazon. For
  two services, use the one that is the answer.
- A wrapped line joins the line above. Multi-line code goes only in `X:`, each
  line starting with `> `, at most 60 characters.
- `W`: 1 or 2 sentences. `T`: one sentence, only when people really mix it up.
- `E`, `X`, `C` are in a part that is closed until the user clicks it. It is for
  cards they got wrong or do not understand, so it must teach, not repeat `A`
  and `W`.
  - `E`: every card. How it works inside, 40 to 65 words.
  - `X`: one concrete case: a policy, a command with its real output, a small
    diagram, a timeline or a cost sum. Use realistic values and the example
    account ids from AWS docs. Leave it out if it would be forced.
  - `C`: the words in an exam question that point to this answer. Leave it out
    if there is no clear clue.
  - Check these parts against the docs like the rest (see "Facts"). A point the
    user must remember goes in `A` or gets its own card, never only here.
- One idea per card. One card must not give away the answer of another.

Before showing them, read each card as an exam writer: is another answer also
right? Is it still true today? Does it need the video to make sense?
