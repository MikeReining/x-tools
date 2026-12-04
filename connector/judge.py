#!/usr/bin/env python3
"""Connector judge: a decision model reads every draft before you see it.

Optional. Uses ScaleDown (free in December 2026) or TypeSafe. Both take the same
request: a state plus yes/no questions, answered as calibrated probabilities.
  ScaleDown: https://docs.scaledown.ai/api-reference/decisions.md
  TypeSafe:  https://docs.typesafe.ai/api/system-one.md

Usage: python3 judge.py cards.json ledger.csv
Key: SCALEDOWN_API_KEY or TYPESAFE_API_KEY, from the environment or from the
.env file next to this script. Whichever is set picks the provider.
cards.json: [{"n": 1, "author": "@handle", "lane": "...", "bio": "...", "post": "...", "draft": "..."}]
Prints one JSON line per card: {"n": 1, "ok": true, "scores": {...}, "problems": [...]}
"""
import csv
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
PASS = 0.5
PROVIDERS = {
    "scaledown": {"url": "https://api.scaledown.ai/v1/scaledown", "model": "classify",
                  "auth": lambda key: {"x-api-key": key}},
    "typesafe": {"url": "https://api.typesafe.ai/v1/systemone", "model": "jev-latest",
                 "auth": lambda key: {"Authorization": f"Bearer {key}"}},
}
QUESTIONS = {
    "unique": "The DRAFT makes a different point and opens differently from every reply under SENT TODAY. "
              "Answer no if the DRAFT reads like the same template as any of them with the names swapped.",
    "personal": "The DRAFT is about something specific from THEIR BIO or THEIR POST, "
                "and would not make sense under anyone else's post.",
    "human": "The DRAFT reads like a quick reply a real person typed on their phone, not like AI-written text: "
             "no praise, no summary of their post, no polished marketing tone.",
}
PROBLEM = {
    "unique": "looks like a reply already sent today",
    "personal": "not about this person's bio or post",
    "human": "reads as AI-written",
}


KEY_NAMES = {"scaledown": "SCALEDOWN_API_KEY", "typesafe": "TYPESAFE_API_KEY"}


def read_env(path):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.strip().removeprefix("export ").partition("=")
            if sep and not name.startswith("#"):
                values[name.strip()] = value.strip().strip("'\"")
    return values


def provider_and_key(environ, env_file):
    values = {**read_env(env_file), **{k: v for k, v in environ.items() if v}}
    for provider, name in KEY_NAMES.items():
        if values.get(name):
            return provider, values[name]
    return None, None


def sent_today(ledger, today):
    day = today.isoformat()
    return [r.get("sent_text") or r.get("draft", "") for r in ledger
            if r.get("date", "") == day and r.get("decision") in ("replied", "edited")]


def state_for(card, sent):
    lines = "\n".join(f"- {s}" for s in sent) or "(none yet)"
    return (f"THEIR BIO:\n{card.get('bio', '')}\n\nTHEIR POST:\n{card.get('post', '')}\n\n"
            f"SENT TODAY:\n{lines}\n\nDRAFT:\n{card['draft']}")


def request_for(provider, card, sent):
    return {"model": PROVIDERS[provider]["model"], "state": state_for(card, sent),
            "questions": {name: {"type": "noul", "instructions": text} for name, text in QUESTIONS.items()}}


def http_post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def judge(cards, ledger, provider, key, today=None, post=http_post):
    p = PROVIDERS[provider]
    sent = sent_today(ledger, today or date.today())
    out = []
    for card in cards:
        answers = post(p["url"], p["auth"](key), request_for(provider, card, sent))["answers"]
        scores = {name: round(answers[name]["noul"], 3) for name in QUESTIONS}
        problems = [PROBLEM[name] for name, s in scores.items() if s < PASS]
        if not problems:
            sent = sent + [card["draft"]]  # later drafts in the batch must differ from this one too
        out.append({"n": card["n"], "ok": not problems, "scores": scores, "problems": problems})
    return out


def read_ledger(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 judge.py cards.json ledger.csv")
    provider, key = provider_and_key(os.environ, HERE / ".env")
    if not key:
        sys.exit("no judge key: put SCALEDOWN_API_KEY=... or TYPESAFE_API_KEY=... in .env (the judge is optional)")
    with open(sys.argv[1], encoding="utf-8") as f:
        cards = json.load(f)
    for result in judge(cards, read_ledger(sys.argv[2]), provider, key):
        print(json.dumps(result))
