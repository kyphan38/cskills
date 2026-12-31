#!/usr/bin/env python3
"""List Anki cards on a topic, weakest first. Read only: it never changes a card.

Usage: python3 weak.py "<topic>" [--deck "Interview Prep"] [--limit 10]

Order: cards answered "Again" in the last 30 days, then cards forgotten before,
then hard ones, then other cards already studied, then new cards.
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


def call(action, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL, body), timeout=30) as res:
        data = json.load(res)
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data["result"]


def plain(value, limit):
    text = re.sub(r"\{\{c\d+::(.*?)(::.*?)?\}\}", r"\1", value)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def rank(card, again):
    """Smaller sorts first. Ease (factor) is 0 for new cards."""
    return (card["cardId"] not in again, -card["lapses"], card["reps"] == 0, card["factor"] or 9999)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic")
    ap.add_argument("--deck", default="Interview Prep")
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()

    deck = '"deck:%s"' % args.deck.replace('"', "")
    topic = re.sub(r'["\\*_:]', " ", args.topic).strip()
    if not topic:
        sys.exit("Give a topic, for example: weak.py kubernetes")
    try:
        # A subdeck named after the topic is the best match. Otherwise search the card text.
        scope = f'{deck} "deck:*{topic}*"'
        ids = call("findCards", query=scope)
        if not ids:
            scope = f'{deck} "{topic}"'
            ids = call("findCards", query=scope)
        again = set(call("findCards", query=f"{scope} rated:30:1"))
        cards = call("cardsInfo", cards=ids)
    except urllib.error.URLError:
        sys.exit("Anki is not reachable. Open Anki (with AnkiConnect) and try again.")
    except RuntimeError as err:
        sys.exit(f"AnkiConnect error: {err}")

    if not cards:
        sys.exit(f'No cards about "{topic}" in {args.deck}.')
    cards.sort(key=lambda c: rank(c, again))
    studied = sum(1 for c in cards if c["reps"])
    print(f"{len(cards)} cards, {studied} studied, {len(again)} answered Again in the last 30 days\n")
    for c in cards[: args.limit]:
        fields = [f["value"] for f in sorted(c["fields"].values(), key=lambda f: f["order"])]
        state = "again" if c["cardId"] in again else "new" if not c["reps"] else "studied"
        print(f"[{state}, forgotten {c['lapses']}x] {c['deckName']}")
        print(f"  Q: {plain(fields[0], 300)}")
        if len(fields) > 1:
            print(f"  A: {plain(fields[1], 300)}")


if __name__ == "__main__":
    main()
