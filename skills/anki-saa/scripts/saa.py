"""AWS SAA course subtitles -> Anki cards. Reuses anki-tech's tech.py.

  python3 saa.py init <srt-folder>     List the lessons, check sections.txt
  python3 saa.py decks                 Create the three main decks in Anki
  python3 saa.py read <lessons>        Print clean subtitles, e.g. 7-10,12
  python3 saa.py coverage              Services with few lessons or no cards
  python3 saa.py check <cards.txt>     Lint the cards, show what is new
  python3 saa.py push <cards.txt>      Add new cards (--update: also rewrite
                                       cards that are already in Anki)
  python3 saa.py preview <cards.txt>   Write an HTML preview next to the file

Work folder: ~/Documents/anki-saa (or $ANKI_SAA_DIR). It holds course.json,
sections.txt ("01 name: 1-17,383" per line), services.txt ("name | words to
search, more words" per line) and one folder of card files.

Card format (blank line between cards):

  ## 0007.1 | scenario | secure | iam
  Q: front
  A: answer, the only part that is graded
  W: why (optional)
  T: trap, why the tempting choice is wrong (optional)
  V: hard word = Vietnamese meaning (optional, one per line)
  E: explain, how it works (this and the next two open with a click)
  X: example; lines that start with "> " are code and keep their spaces
  C: exam clue, the words in a question that point to the answer
  S: lesson and doc page name

Header: id | type | exam domain | service, then optional flags. The id picks
the deck: 0007.1 = lesson 7, G1 = gap, M1 = missed exam question.
"""
import argparse
import html
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "anki-tech" / "scripts"))
from tech import CSS as BASE_CSS, YES_NO, anki, inline, render  # noqa: E402

WORK = pathlib.Path(os.environ.get("ANKI_SAA_DIR", "~/Documents/anki-saa")).expanduser()
MODEL = "Anki SAA"
ROOT = "aws saa"
LESSONS, GAPS, MISSES = f"{ROOT}::1 lessons", f"{ROOT}::2 gaps", f"{ROOT}::3 exam misses"
FIELDS = ["Id", "Front", "Answer", "Why", "Trap", "Words", "Source"]
TYPES = {"scenario", "compare", "limit"}
DOMAINS = {"secure", "resilient", "performance", "cost"}
FLAGS = {"check", "extra", "updated"}
MAX_ANSWER, MAX_TABLE, MAX_NOTE, MAX_EXPLAIN, MAX_CODE = 25, 40, 40, 70, 60

FRONT = '<div class="q">{{Front}}</div>'
BACK = (
    '{{FrontSide}}\n<hr id=answer>\n<div class="a">{{Answer}}</div>\n'
    '{{#Why}}<div class="x"><b>Why</b> {{Why}}</div>{{/Why}}\n'
    '{{#Trap}}<div class="x"><b>Trap</b> {{Trap}}</div>{{/Trap}}\n'
    '{{#Words}}<div class="x"><b>Words</b> {{Words}}</div>{{/Words}}\n'
    '{{#Source}}<div class="s">{{Source}}</div>{{/Source}}'
)
CSS = BASE_CSS + """
table { border-collapse: collapse; font-size: 17px; }
td, th { border: 1px solid rgba(127,127,127,0.4); padding: 4px 8px; text-align: left; }
.more { margin-bottom: 14px; padding: 10px 13px; border-radius: 12px; font-size: 16px; color: #141414;
  border: 1.5px solid rgba(59,130,246,.45); background: rgba(59,130,246,.07); }
.nightMode .more, .night_mode .more { color: #e6e6e6; }
.more summary { cursor: pointer; font-weight: 600; padding: 4px 0; }
.more pre { white-space: pre; overflow-x: auto; }
.h { margin: 12px 0 2px; font-size: 12px; font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; color: #2563eb; }
.nightMode .h, .night_mode .h { color: #7fb0ff; }"""


# ---------- course ----------

def clean_srt(text):
    keep = [l.strip() for l in text.replace("\ufeff", "").splitlines()
            if l.strip() and not l.strip().isdigit() and "-->" not in l]
    return re.sub(r"\s+", " ", " ".join(keep))


def clean_title(stem):
    s = stem.split("_", 1)[1] if "_" in stem else stem
    s = re.sub(r"(ASSOCIATE_?SHARED|SHAREDALL|update_ch_\d+_\d+_\d+|(Updated_)?\d{6}(UPDATE)?)_", "", s)
    return re.sub(r"[_\s]+", " ", s).strip().lower()


def ranges(text):
    out = []
    for part in text.replace(" ", "").split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def load_sections():
    path = WORK / "sections.txt"
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, _, nums = line.rpartition(":")
        for n in ranges(nums):
            if n in out:
                sys.exit(f"sections.txt: lesson {n} is in two sections")
            out[n] = name.strip()
    return out


def load_course():
    path = WORK / "course.json"
    if not path.exists():
        sys.exit("No course.json. Run: saa.py init <srt-folder>")
    c = json.loads(path.read_text(encoding="utf-8"))
    c["lessons"] = {int(k): v for k, v in c["lessons"].items()}
    return c


def lesson_text(course, n):
    f = pathlib.Path(course["folder"]) / course["lessons"][n]["file"]
    return clean_srt(f.read_text(encoding="utf-8", errors="replace"))


# ---------- cards ----------

def answer_html(lines):
    # Lines that start with "|" become one small table, first row = header
    rows = [l for l in lines if l.startswith("|") and not re.fullmatch(r"[|\s:-]+", l)]
    if not rows:
        return render(lines)
    cells = [[inline(c.strip()) for c in r[1:].rstrip().removesuffix("|").split("|")] for r in rows]
    trs = ["<tr>" + "".join(f"<{t}>{c}</{t}>" for c in r) + "</tr>"
           for r, t in zip(cells, ["th"] + ["td"] * len(cells))]
    rest = [l for l in lines if not l.startswith("|")]
    return "<table>" + "".join(trs) + "</table>" + (render(rest) if rest else "")


def example_html(lines):
    # "> " lines become one code block, the rest is normal text
    out, code = [], []
    for line in lines + [None]:
        if line is not None and line.startswith(">"):
            code.append(html.escape(line[1:].removeprefix(" "), quote=False))
            continue
        if code:
            out.append("<pre><code>" + "\n".join(code) + "</code></pre>")
            code = []
        if line is not None:
            out.append(f"<div>{inline(line)}</div>")
    return "".join(out)


def more_html(f):
    parts = [("Explain", render(f["E"])), ("Example", example_html(f["X"])), ("Exam clue", render(f["C"]))]
    body = "".join(f'<div class="h">{name}</div><div>{text}</div>' for name, text in parts if text)
    title = "Explain + example" if f["X"] else "Explain"
    return f'<details class="more"><summary>{title}</summary>{body}</details>' if body else ""


def words(lines):
    return len([w for w in " ".join(lines).replace("|", " ").split() if re.search(r"\w", w)])


def parse(text):
    cards, errors, seen = [], [], set()
    for block in re.split(r"\n(?=## )", "\n" + text.replace("\r\n", "\n")):
        block = block.strip()
        if not block.startswith("## "):
            continue
        lines = block.splitlines()
        head = [h.strip() for h in lines[0][3:].split("|")]
        cid = head[0]
        if len(head) < 4:
            errors.append(f"{cid}: header needs 'id | type | domain | service'")
            continue
        typ, dom, svc, flags = head[1], head[2], head[3], head[4:]
        if not re.fullmatch(r"\d{4}\.\d+|[GM]\d+", cid):
            errors.append(f"{cid}: id must look like 0007.1, G1 or M1")
        if cid in seen:
            errors.append(f"{cid}: id used twice")
        seen.add(cid)
        for value, allowed, what in ((typ, TYPES, "type"), (dom, DOMAINS, "domain")):
            if value not in allowed:
                errors.append(f"{cid}: unknown {what} '{value}'")
        if not re.fullmatch(r"[a-z0-9-]+", svc):
            errors.append(f"{cid}: service must be lower-case with hyphens")
        errors += [f"{cid}: unknown flag '{f}'" for f in flags if f not in FLAGS]
        f = {k: [] for k in "QAWTVEXCS"}
        key = None
        for line in lines[1:]:
            m = re.match(r"^([QAWTVEXCS]):\s?(.*)$", line)
            if m:
                key = m.group(1)
                f[key].append(m.group(2).strip())
            elif key == "X" and line.startswith(">"):
                f[key].append(line.rstrip())
            elif key == "X" and line.strip() and f[key][-1].startswith(">"):
                f[key].append(line.strip())
            elif line.strip().startswith(("|", "$ ")) and key:
                f[key].append(line.strip())
            elif line.strip() and key:  # a wrapped line continues the one above
                f[key][-1] = f"{f[key][-1]} {line.strip()}".strip()
        f = {k: [x for x in v if x] for k, v in f.items()}
        if not f["Q"] or not f["A"] or not f["S"]:
            errors.append(f"{cid}: needs Q:, A: and S:")
            continue
        warn = []
        if YES_NO.match(f["Q"][0]):
            warn.append("yes/no question")
        limit = MAX_TABLE if any(l.startswith("|") for l in f["A"]) else MAX_ANSWER
        if words(f["A"]) > limit:
            warn.append(f"answer has {words(f['A'])} words (max {limit})")
        for k, name in (("W", "why"), ("T", "trap")):
            if words(f[k]) > MAX_NOTE:
                warn.append(f"{name} has {words(f[k])} words (max {MAX_NOTE})")
        f["V"] = [w.strip() for v in f["V"] for w in v.split(";") if w.strip()]
        if len(f["V"]) > 2:
            warn.append("more than 2 entries in V:")
        if not f["E"]:
            warn.append("no E:, add a short explanation")
        if words(f["E"]) > MAX_EXPLAIN:
            warn.append(f"explanation has {words(f['E'])} words (max {MAX_EXPLAIN})")
        if any(len(l) - 2 > MAX_CODE for l in f["X"] if l.startswith(">")):
            warn.append(f"code line over {MAX_CODE} characters, too wide for a phone")
        lesson = [f"lesson::{cid[:4]}"] if cid[0].isdigit() else []
        cards.append({
            "id": cid, "service": svc, "warn": warn,
            "tags": [f"type::{typ}", f"domain::{dom}", f"service::{svc}"] + lesson + flags,
            "fields": {"Id": cid, "Front": render(f["Q"]), "Answer": answer_html(f["A"]),
                       "Why": render(f["W"]), "Trap": render(f["T"]), "Words": render(f["V"]),
                       # Kept in Source: a new field in Anki would force a full sync
                       "Source": more_html(f) + inline(" ".join(f["S"]))},
        })
    return cards, errors


def load_cards(path):
    cards, errors = parse(pathlib.Path(path).read_text(encoding="utf-8"))
    for e in errors:
        print("Error " + e)
    if errors:
        sys.exit(f"{len(errors)} errors, fix the file first.")
    return cards


def deck_of(cid, course, sections):
    if cid[0] == "G":
        return GAPS
    if cid[0] == "M":
        return MISSES
    n = int(cid[:4])
    if n not in course["lessons"] or n not in sections:
        sys.exit(f"{cid}: lesson {n} is not in course.json or sections.txt")
    return f"{LESSONS}::{sections[n]}::{n:04d} {course['lessons'][n]['title']}"


def existing_notes():
    # card id -> note id, for every card this skill made
    if MODEL not in anki("modelNames"):
        return {}
    infos = anki("notesInfo", notes=anki("findNotes", query=f'"note:{MODEL}"'))
    return {i["fields"]["Id"]["value"]: i["noteId"] for i in infos}


# ---------- commands ----------

def cmd_init(a):
    folder = pathlib.Path(a.folder).expanduser().resolve()
    lessons = {}
    for f in sorted(folder.glob("*.srt")):
        m = re.match(r"(\d{4})_", f.name)
        if m:
            lessons[int(m.group(1))] = {"file": f.name, "title": clean_title(f.stem)}
    if not lessons:
        sys.exit("No files like 0001_name.srt in that folder.")
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "cards").mkdir(exist_ok=True)
    (WORK / "course.json").write_text(
        json.dumps({"folder": str(folder), "lessons": lessons}, indent=1, ensure_ascii=False), encoding="utf-8")
    sections = load_sections()
    missing = sorted(set(lessons) - set(sections))
    print(f"{len(lessons)} lessons, {len(set(sections.values()))} sections")
    if missing:
        print(f"Not in sections.txt: {missing}")


def cmd_decks(a):
    for d in (LESSONS, GAPS, MISSES):
        anki("createDeck", deck=d)
    print("Decks ready: " + ", ".join((LESSONS, GAPS, MISSES)))


def cmd_read(a):
    course = load_course()
    for n in ranges(a.lessons):
        if n not in course["lessons"]:
            print(f"\n### {n:04d} no subtitles for this lesson")
            continue
        print(f"\n### {n:04d} {course['lessons'][n]['title']}\n{lesson_text(course, n)}")


def term_regex(term):
    # Whole words only; "load balancer" also finds "load-balancers"
    return re.compile(r"\b" + r"[\s-]*".join(map(re.escape, term.lower().split())) + r"s?\b")


def cmd_coverage(a):
    course = load_course()
    services = WORK / "services.txt"
    if not services.exists():
        sys.exit("No services.txt in the work folder, see Mode init in SKILL.md")
    texts = {n: lesson_text(course, n).lower() for n in course["lessons"]}
    titles = [v["title"] for v in course["lessons"].values()]
    counts = {}
    for f in sorted((WORK / "cards").glob("*.txt")):
        for c in parse(f.read_text(encoding="utf-8"))[0]:
            counts[c["service"]] = counts.get(c["service"], 0) + 1
    print(f"{'service':34}{'lessons':>8}{'mentions':>10}{'cards':>7}")
    for line in services.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, _, terms = line.partition("|")
        terms = [term_regex(t) for t in terms.split(",") if t.strip()] or [term_regex(name)]
        hits = {n: sum(len(w.findall(t)) for w in terms) for n, t in texts.items()}
        total, used = sum(hits.values()), sum(1 for h in hits.values() if h)
        # Subtitles misspell some names, so a lesson title also counts
        titled = any(w.search(t) for w in terms for t in titles)
        mark = "" if titled or max(hits.values()) >= 5 else "  GAP"
        slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower())
        cards = counts.get(re.sub(r"^(aws|amazon)-", "", slug), 0)
        print(f"{name.strip():34}{used:>8}{total:>10}{cards:>7}{mark}")


def cmd_check(a):
    cards = load_cards(a.cards)
    try:
        have = existing_notes()
    except ConnectionError as e:
        print(f"Warning: {e}")
        have = {}
    for c in cards:
        notes = c["warn"] + (["already in Anki"] if c["id"] in have else [])
        if notes:
            print(f"{c['id']}: " + "; ".join(notes))
    print(f"{len(cards)} cards, {sum(c['id'] not in have for c in cards)} new")


def cmd_push(a):
    cards, course, sections = load_cards(a.cards), load_course(), load_sections()
    if MODEL not in anki("modelNames"):
        anki("createModel", modelName=MODEL, inOrderFields=FIELDS, css=CSS, isCloze=False,
             cardTemplates=[{"Name": "Card 1", "Front": FRONT, "Back": BACK}])
    elif anki("modelStyling", modelName=MODEL)["css"] != CSS:
        anki("updateModelStyling", model={"name": MODEL, "css": CSS})
    have = existing_notes()
    added = updated = 0
    for c in cards:
        if c["id"] in have:
            if a.update:
                anki("updateNote", note={"id": have[c["id"]], "fields": c["fields"], "tags": c["tags"]})
                updated += 1
            continue
        deck = deck_of(c["id"], course, sections)
        anki("createDeck", deck=deck)
        # The id is the first field, so Anki's own duplicate check uses the id
        anki("addNote", note={"deckName": deck, "modelName": MODEL, "fields": c["fields"], "tags": c["tags"]})
        added += 1
    print(f"Added {added}, updated {updated}, left alone {len(cards) - added - updated}")


def cmd_preview(a):
    out = pathlib.Path(a.cards).with_suffix(".html")
    parts = []
    for c in load_cards(a.cards):
        f = c["fields"]
        extra = "".join(f'<div class="x"><b>{k}</b> {f[k]}</div>' for k in ("Why", "Trap", "Words") if f[k])
        parts.append(f'<section class="card"><div class="s">{c["id"]} &middot; {html.escape(" ".join(c["tags"]))}</div>'
                     f'<div class="q">{f["Front"]}</div><hr><div class="a">{f["Answer"]}</div>{extra}'
                     f'<div class="s">{f["Source"]}</div></section>')
    parts = [p.replace('<details class="more">', '<details class="more" open>') for p in parts]
    out.write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                   f"<title>{html.escape(out.stem)}</title><style>{CSS}\nbody {{ max-width: 720px; margin: 24px auto;"
                   " padding: 0 16px; background: #f3f3f3; }\n.card { padding: 18px; margin-bottom: 18px;"
                   " border-radius: 10px; }</style>" + "\n".join(parts), encoding="utf-8")
    print(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, arg in (("init", cmd_init, "folder"), ("decks", cmd_decks, None), ("read", cmd_read, "lessons"),
                          ("coverage", cmd_coverage, None), ("check", cmd_check, "cards"),
                          ("push", cmd_push, "cards"), ("preview", cmd_preview, "cards")):
        s = sub.add_parser(name)
        if arg:
            s.add_argument(arg)
        if name == "push":
            s.add_argument("--update", action="store_true")
        s.set_defaults(fn=fn)
    a = p.parse_args()
    try:
        a.fn(a)
    except ConnectionError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
