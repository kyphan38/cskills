#!/usr/bin/env python3
"""List Anki cards on a topic, weakest first. Read only: it never changes a card.

Usage: python3 weak.py "<topic>" [--deck "Interview Prep"] [--limit 10]

Order: cards answered "Again" in the last 30 days, then cards forgotten before,
then other cards already studied, then new cards. Suspended cards are left out.
If the deck has nothing on the topic, all decks are searched.
Needs Anki open with the AnkiConnect add-on.
"""
import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8765"
CLOZE = re.compile(r"\{\{c(\d+)::(.*?)(?:::.*?)?\}\}", re.S)


def call(action, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL, body), timeout=30) as res:
        data = json.load(res)
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data["result"]


def plain(value, limit):
    text = html.unescape(re.sub(r"<[^>]+>", " ", value))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def rank(card, again):
    """Smaller sorts first."""
    return (card["cardId"] not in again, -card["lapses"], card["reps"] == 0)


def sides(card):
    """Question and answer. A cloze card hides only its own number: c1 is card 0."""
    fields = [f["value"] for f in sorted(card["fields"].values(), key=lambda f: f["order"])]
    if not CLOZE.search(fields[0]):
        return fields[0], fields[1] if len(fields) > 1 else ""
    own = str(card["ord"] + 1)
    answers = [m[2] for m in CLOZE.finditer(fields[0]) if m[1] == own]
    return CLOZE.sub(lambda m: "[...]" if m[1] == own else m[2], fields[0]), ", ".join(answers)


def search(deck, topic):
    """A subdeck named after the topic is the best match. Otherwise search the card text."""
    for scope in (f'{deck} "deck:*{topic}*"', f'{deck} "{topic}"', f'"{topic}"'):
        scope += " -is:suspended"
        ids = call("findCards", query=scope)
        if ids:
            return ids, set(call("findCards", query=f"{scope} rated:30:1"))
    return [], set()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic")
    ap.add_argument("--deck", default="Interview Prep")
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()

    deck = '"deck:%s"' % args.deck.replace('"', "")
    topic = re.sub(r'["\\*:\s]+', " ", args.topic).strip()
    if not topic:
        sys.exit("Give a topic, for example: weak.py kubernetes")
    try:
        ids, again = search(deck, topic)
        cards = call("cardsInfo", cards=ids)
    except urllib.error.URLError:
        sys.exit("Anki is not reachable. Open Anki (with AnkiConnect) and try again.")
    except RuntimeError as err:
        sys.exit(f"AnkiConnect error: {err}")

    if not cards:
        sys.exit(f'No cards about "{topic}" in Anki.')
    if not any(c["deckName"].split("::")[0] == args.deck.split("::")[0] for c in cards):
        print(f'Nothing in "{args.deck}", so these come from other decks.')
    cards.sort(key=lambda c: rank(c, again))
    studied = sum(1 for c in cards if c["reps"])
    print(f"{len(cards)} cards, {studied} studied, {len(again)} answered Again in the last 30 days\n")
    for c in cards[: args.limit]:
        question, answer = sides(c)
        state = "again" if c["cardId"] in again else "new" if not c["reps"] else "studied"
        print(f"[{state}, forgotten {c['lapses']}x] {c['deckName']}")
        print(f"  Q: {plain(question, 300)}")
        print(f"  A: {plain(answer, 300)}")


if __name__ == "__main__":
    main()
