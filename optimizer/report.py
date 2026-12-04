#!/usr/bin/env python3
"""Optimizer report: honest numbers from your own posts.

Both modes write the same file, posts.csv, and read it with this script.
  Pro:  pull.py fills it from your own X app (exact stats, $0.001 a post).
  Free: Grok Bot reads your posts on X and adds them with `add`.

Usage:
  python3 report.py add posts.json        upsert posts (Free mode)
  python3 report.py note                  morning note: recent posts vs your usual
  python3 report.py week [--change DATE]  weekly review; DATE (YYYY-MM-DD) is
                                          when this week's experiment started

posts.json: [{"id": "...", "created_at": "2026-12-04T15:02:00Z", "kind": "post|quote",
              "has_media": true, "has_link": false, "text": "...", "impressions": 812,
              "likes": 9, "replies": 3, "reposts": 1, "quotes": 0, "bookmarks": 2}]

Why medians: one post that takes off can double an average by itself. A median
tells you what a normal post does. Posts over 5x the median are listed as
outliers and left out of every comparison.
"""
import csv
import json
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
POSTS = HERE / "posts.csv"
FOLLOWERS = HERE / "followers.csv"
FIELDS = ["id", "created_at", "kind", "has_media", "has_link", "text", "impressions",
          "likes", "replies", "reposts", "quotes", "bookmarks", "profile_clicks",
          "link_clicks", "source", "pulled_at"]
NUMBERS = ["impressions", "likes", "replies", "reposts", "quotes", "bookmarks",
           "profile_clicks", "link_clicks"]
OUTLIER = 5.0
MIN_POSTS = 5
CLEAR = 0.20


def now():
    return datetime.now(timezone.utc)


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def read_posts(path=POSTS):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        return []
    for r in rows:
        r["at"] = parse_time(r["created_at"])
        for k in NUMBERS:
            r[k] = int(r[k]) if r.get(k) not in (None, "") else None
    return rows


def upsert(new_rows, source, path=POSTS):
    """Add or replace posts by id. The newest pull of a post wins."""
    by_id = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            by_id = {r["id"]: r for r in csv.DictReader(f)}
    except FileNotFoundError:
        pass
    stamp = now().strftime("%Y-%m-%dT%H:%M:%SZ")
    for p in new_rows:
        row = {k: p.get(k, "") for k in FIELDS}
        row["id"] = str(p["id"])
        row["text"] = " ".join(str(p.get("text", "")).split())[:120]
        row["has_media"] = "1" if p.get("has_media") else "0"
        row["has_link"] = "1" if p.get("has_link") else "0"
        row["kind"] = p.get("kind") or "post"
        row["source"] = source
        row["pulled_at"] = stamp
        by_id[row["id"]] = row
    rows = sorted(by_id.values(), key=lambda r: r["created_at"])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return len(new_rows)


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def split_outliers(rows):
    """Posts over OUTLIER x the median take off for reasons a format can't repeat."""
    m = median(r["impressions"] for r in rows)
    if not m:
        return rows, []
    normal = [r for r in rows if (r["impressions"] or 0) <= OUTLIER * m]
    return normal, [r for r in rows if (r["impressions"] or 0) > OUTLIER * m]


def per_1k(rows, keys=("replies", "reposts", "quotes", "bookmarks")):
    """Conversation per 1,000 views: the actions that spread a post, not likes."""
    views = sum(r["impressions"] or 0 for r in rows)
    acts = sum(r[k] or 0 for r in rows for k in keys)
    return round(1000 * acts / views, 1) if views else None


def label(r):
    return f'"{r["text"][:60]}"'


def times(x):
    return f"{x:.1f}x" if x is not None else "n/a"


def note(rows, at=None):
    """Posts 12 to 36 hours old, each against the median of the 28 days before."""
    at = at or now()
    recent = [r for r in rows if timedelta(hours=12) <= at - r["at"] <= timedelta(hours=36)]
    base = [r for r in rows if timedelta(hours=36) < at - r["at"] <= timedelta(days=28)]
    normal, _ = split_outliers(base)
    m = median(r["impressions"] for r in normal)
    lines = []
    if not recent:
        lines.append("No posts from yesterday to score.")
    elif not m or len(normal) < MIN_POSTS:
        lines.append(f"{len(recent)} posts yesterday. Not enough history yet for a usual (need {MIN_POSTS}).")
    else:
        lines.append(f"Your usual post: {int(m)} views (median, last 28 days).")
        for r in sorted(recent, key=lambda r: -(r["impressions"] or 0)):
            lines.append(f"{times((r['impressions'] or 0) / m)} {label(r)}")
    return {"usual_views": m, "posts_scored": len(recent), "lines": lines}


def by_group(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    return {g: {"posts": len(v), "median_views": median(x["impressions"] for x in v),
                "conversation_per_1k": per_1k(v), "enough": len(v) >= MIN_POSTS}
            for g, v in sorted(groups.items())}


def daily(rows):
    """Views per post can rise while views per day fall. Show both."""
    days = defaultdict(list)
    for r in rows:
        days[r["at"].date()].append(r)
    by_count = defaultdict(list)
    for d, v in days.items():
        by_count[len(v)].append(sum(x["impressions"] or 0 for x in v))
    return {n: {"days": len(t), "median_views_per_day": median(t),
                "views_per_post": round(median(t) / n) if median(t) else None}
            for n, t in sorted(by_count.items())}


def followers_per_day(path=FOLLOWERS):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = sorted(csv.DictReader(f), key=lambda r: r["date"])
    except FileNotFoundError:
        return []
    return [{"date": b["date"], "new": int(b["followers"]) - int(a["followers"])}
            for a, b in zip(rows, rows[1:])]


def verdict(before, after):
    """Keep, drop, or no clear change. Needs MIN_POSTS on both sides."""
    mb, ma = median(r["impressions"] for r in before), median(r["impressions"] for r in after)
    if len(before) < MIN_POSTS or len(after) < MIN_POSTS or not mb:
        return {"result": "not enough posts yet", "before": mb, "after": ma,
                "posts_before": len(before), "posts_after": len(after)}
    change = (ma - mb) / mb
    result = "keep" if change >= CLEAR else "drop" if change <= -CLEAR else "no clear change"
    return {"result": result, "change": round(change, 2), "before": mb, "after": ma,
            "posts_before": len(before), "posts_after": len(after)}


def week(rows, change=None, at=None):
    at = at or now()
    window = [r for r in rows if at - r["at"] <= timedelta(days=28) and r["impressions"] is not None]
    normal, outliers = split_outliers(window)
    out = {
        "posts_28d": len(window),
        "median_views": median(r["impressions"] for r in normal),
        "conversation_per_1k": per_1k(normal),
        "outliers": [{"views": r["impressions"], "text": r["text"][:60]} for r in outliers],
        "by_kind": by_group(normal, lambda r: r["kind"]),
        "by_media": by_group(normal, lambda r: "media" if r["has_media"] == "1" else "text only"),
        "by_link": by_group(normal, lambda r: "link" if r["has_link"] == "1" else "no link"),
        "by_hour_utc": by_group(normal, lambda r: f"{r['at'].hour // 3 * 3:02d}-{r['at'].hour // 3 * 3 + 3:02d}"),
        "by_posts_per_day": daily(window),
        "followers_per_day": followers_per_day()[-14:],
    }
    if change:
        start = datetime.combine(date.fromisoformat(change), datetime.min.time(), timezone.utc)
        before = [r for r in normal if start - timedelta(days=21) <= r["at"] < start]
        after = [r for r in normal if r["at"] >= start and at - r["at"] >= timedelta(hours=24)]
        out["experiment"] = verdict(before, after)
    return out


def main(argv):
    if len(argv) >= 2 and argv[0] == "add":
        with open(argv[1], encoding="utf-8") as f:
            print(json.dumps({"added": upsert(json.load(f), "grok")}))
    elif argv[:1] == ["note"]:
        print(json.dumps(note(read_posts()), indent=1))
    elif argv[:1] == ["week"]:
        change = argv[2] if len(argv) == 3 and argv[1] == "--change" else None
        print(json.dumps(week(read_posts(), change), indent=1, default=str))
    else:
        sys.exit(__doc__.split("\n\n")[2])


if __name__ == "__main__":
    main(sys.argv[1:])
