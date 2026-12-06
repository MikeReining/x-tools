#!/usr/bin/env python3
"""Connector hard rules: facts a script can settle for free, before the judge.

Taste (is it unique, personal, human) is the judge's job (judge.py), or the
Bot's own when no judge key is set. This file only checks rules with one
right answer, and does the counting and link formatting so the Bot doesn't.

Usage: python3 check.py cards.json ledger.csv
cards.json: [{"n": 1, "author": "@handle", "lane": "conversation|newcomer", "draft": "..."}]
Prints one JSON line per card: {"n": 1, "ok": true, "problems": []}

Usage: python3 check.py --waiting ledger.csv
Prints "go" if I replied to at least one card from the last batch (or there
is no batch yet), "wait" if not. A batch is every row sharing the last row's
`run`; `skip` rows are not batch rows.

Usage: python3 check.py --budget ledger.csv
Prints what this run may send, counting the last 24 hours:
{"cards_left": 20, "links_left": 10, "cards_now": 5, "links_now": 5}
Cards are in-chat reply cards (Grok Bot caps them at 20 a day). Links are the
overflow list. A row is a link when its `channel` is "link"; otherwise a card.

Usage: python3 check.py --links cards.json
Prints the overflow list as Markdown, one person per line, with Reply and
Follow links. cards.json needs author, shared_thing, draft and post_url.
"""
import csv
import json
import re
import sys
from datetime import datetime, timedelta
from urllib.parse import quote

MAX_CHARS = 200
DAILY_CARDS = 20
DAILY_LINKS = 10
RUN_CARDS = 5
RUN_LINKS = 5
WINDOW = timedelta(hours=24)
RUN_FORMAT = "%Y-%m-%d %H:%M"
DASH = re.compile(r"[–—]|\s-\s|--")


def read_ledger(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def check(cards, ledger, today=None):
    # Everyone already in the ledger outside a conversation: shown, replied,
    # discarded, skipped or linked. A newcomer gets one card, ever.
    seen = {r["author"].lower() for r in ledger if r.get("lane") != "conversation"}
    questions = sum(1 for c in cards if c["draft"].strip().endswith("?"))
    out = []
    for c in cards:
        text = c["draft"].strip()
        problems = []
        if not text:
            problems.append("empty")
        if len(text) > MAX_CHARS:
            problems.append(f"{len(text)} characters, max {MAX_CHARS}")
        if DASH.search(text):
            problems.append("dash")
        if re.search(r"https?://|\bwww\.|#\w|@\w", text):
            problems.append("link, hashtag or mention")
        if text.endswith("?") and questions > max(1, len(cards) // 5):
            problems.append("too many drafts in this batch end on a question (max one in five)")
        if c.get("lane") != "conversation" and c["author"].lower() in seen:
            problems.append("already in the ledger: one card per newcomer, ever")
        out.append({"n": c["n"], "ok": not problems, "problems": problems})
    return out


ANSWERED = ("replied", "edited")


def waiting(ledger):
    cards = [r for r in ledger if r.get("decision") != "skip"]
    if not cards:
        return "go"
    last = cards[-1].get("run", "")
    batch = [r for r in cards if r.get("run", "") == last]
    return "go" if any(r.get("decision") in ANSWERED for r in batch) else "wait"


def budget(ledger, now):
    """Cards and links sent in the last 24 hours, and what this run may still send."""
    cards = links = 0
    for r in ledger:
        if r.get("decision") == "skip":
            continue
        try:
            run = datetime.strptime(r.get("run", ""), RUN_FORMAT)
        except ValueError:
            continue
        if run > now or now - run > WINDOW:
            continue
        if r.get("channel") == "link":
            links += 1
        else:
            cards += 1
    cards_left = max(0, DAILY_CARDS - cards)
    links_left = max(0, DAILY_LINKS - links)
    return {
        "cards_left": cards_left,
        "links_left": links_left,
        "cards_now": min(RUN_CARDS, cards_left),
        "links_now": min(RUN_LINKS, links_left),
    }


def reply_url(post_url, draft):
    match = re.search(r"/status/(\d+)", post_url or "")
    if not match:
        return None
    return f"https://x.com/intent/post?in_reply_to={match.group(1)}&text={quote(draft)}"


def links(cards):
    lines = []
    for c in cards:
        follow = f"https://x.com/intent/follow?screen_name={c['author'].lstrip('@')}"
        parts = [f"[Follow]({follow})"]
        reply = reply_url(c.get("post_url", ""), c["draft"])
        if reply:
            parts.insert(0, f"[Reply]({reply})")
        lines.append(f"{len(lines) + 1}. {c['author']}: {c['shared_thing']} — " + " · ".join(parts))
    return "\n".join(lines)


if __name__ == "__main__":
    usage = ("usage: python3 check.py cards.json ledger.csv | --waiting ledger.csv "
             "| --budget ledger.csv | --links cards.json")
    if len(sys.argv) != 3:
        sys.exit(usage)
    if sys.argv[1] == "--waiting":
        print(waiting(read_ledger(sys.argv[2])))
    elif sys.argv[1] == "--budget":
        print(json.dumps(budget(read_ledger(sys.argv[2]), datetime.now())))
    elif sys.argv[1] == "--links":
        with open(sys.argv[2], encoding="utf-8") as f:
            print(links(json.load(f)))
    else:
        with open(sys.argv[1], encoding="utf-8") as f:
            cards = json.load(f)
        for result in check(cards, read_ledger(sys.argv[2])):
            print(json.dumps(result))
