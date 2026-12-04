#!/usr/bin/env python3
"""Connector hard rules: facts a script can settle for free, before the judge.

Taste (is it unique, personal, human) is the judge's job (judge.py), or the
Bot's own when no judge key is set. This file only checks rules with one
right answer.

Usage: python3 check.py cards.json ledger.csv
cards.json: [{"n": 1, "author": "@handle", "lane": "conversation|newcomer", "draft": "..."}]
Prints one JSON line per card: {"n": 1, "ok": true, "problems": []}
"""
import csv
import json
import re
import sys
from datetime import date, timedelta

MAX_CHARS = 200
DASH = re.compile(r"[–—]|\s-\s|--")


def read_ledger(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def check(cards, ledger, today=None):
    today = today or date.today()
    since = (today - timedelta(days=7)).isoformat()
    cold = {r["author"].lower() for r in ledger
            if r.get("date", "") >= since and r.get("decision") in ("replied", "edited")
            and r.get("lane") != "conversation"}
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
        if c.get("lane") != "conversation" and c["author"].lower() in cold:
            problems.append("7-day rule: already replied to this person on someone else's post")
        out.append({"n": c["n"], "ok": not problems, "problems": problems})
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 check.py cards.json ledger.csv")
    with open(sys.argv[1], encoding="utf-8") as f:
        cards = json.load(f)
    for result in check(cards, read_ledger(sys.argv[2])):
        print(json.dumps(result))
