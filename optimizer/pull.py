#!/usr/bin/env python3
"""Optimizer pull (Pro mode): your own post stats from your own X app.

X bills reads of your own posts at $0.001 each when the app belongs to you
("Owned Reads", https://docs.x.com/x-api/getting-started/pricing). The same
post read twice in one UTC day is billed once. Stats for posts under 30 days
old include impressions and profile clicks, which only the owner can see.

Usage: python3 pull.py [--days 7] [--max-posts 200]
Keys, in the .env file next to this script (or the environment), either
  OAuth 1.0a, from the console's Keys and tokens tab:
    X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET
  or an OAuth 2.0 user token with tweet.read and users.read:
    X_USER_TOKEN
Writes posts.csv and followers.csv next to this script. Prints one JSON line.
Never posts, likes, follows or writes anything to X.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta
from pathlib import Path

import report

API = "https://api.x.com/2"
POST_READ = 0.001
USER_READ = 0.010
FIELDS = "created_at,public_metrics,non_public_metrics,attachments,entities,referenced_tweets"


def load_env(path=report.HERE / ".env"):
    env = dict(os.environ)
    try:
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass
    return env


def enc(s):
    return urllib.parse.quote(str(s), safe="~")


def oauth1_header(method, url, params, env, nonce=None, timestamp=None):
    """RFC 5849 HMAC-SHA1 signature over the URL and its query parameters."""
    oauth = {
        "oauth_consumer_key": env["X_API_KEY"],
        "oauth_nonce": nonce or secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(timestamp or int(time.time())),
        "oauth_token": env["X_ACCESS_TOKEN"],
        "oauth_version": "1.0",
    }
    pairs = sorted((enc(k), enc(v)) for k, v in {**params, **oauth}.items())
    base = "&".join([method, enc(url), enc("&".join(f"{k}={v}" for k, v in pairs))])
    key = f"{enc(env['X_API_SECRET'])}&{enc(env['X_ACCESS_SECRET'])}"
    oauth["oauth_signature"] = base64.b64encode(
        hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    return "OAuth " + ", ".join(f'{enc(k)}="{enc(v)}"' for k, v in sorted(oauth.items()))


def auth_mode(env):
    if all(env.get(k) for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")):
        return "oauth1"
    if env.get("X_USER_TOKEN"):
        return "oauth2"
    sys.exit("No keys. Put X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN and X_ACCESS_SECRET "
             "(or X_USER_TOKEN) in the .env file next to this script.")


def get(path, params, env):
    url = f"{API}{path}"
    if auth_mode(env) == "oauth1":
        auth = oauth1_header("GET", url, params, env)
    else:
        auth = f"Bearer {env['X_USER_TOKEN']}"
    query = "&".join(f"{enc(k)}={enc(v)}" for k, v in params.items())
    req = urllib.request.Request(f"{url}?{query}",
                                 headers={"Authorization": auth, "User-Agent": "x-tools-optimizer"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {"detail": e.reason}


def to_row(t):
    pub, private = t.get("public_metrics", {}), t.get("non_public_metrics", {})
    refs = {r["type"] for r in t.get("referenced_tweets", [])}
    urls = [u.get("expanded_url", "") for u in t.get("entities", {}).get("urls", [])]
    return {
        "id": t["id"], "created_at": t["created_at"], "text": t.get("text", ""),
        "kind": "quote" if "quoted" in refs else "post",
        "has_media": bool(t.get("attachments", {}).get("media_keys")),
        "has_link": any(u and "x.com/" not in u and "twitter.com/" not in u for u in urls),
        "impressions": private.get("impression_count", pub.get("impression_count")),
        "likes": pub.get("like_count"), "replies": pub.get("reply_count"),
        "reposts": pub.get("retweet_count"), "quotes": pub.get("quote_count"),
        "bookmarks": pub.get("bookmark_count"),
        "profile_clicks": private.get("user_profile_clicks"),
        "link_clicks": private.get("url_link_clicks"),
    }


def save_followers(count, path=report.FOLLOWERS):
    today = report.now().date().isoformat()
    rows = {}
    if path.exists():
        rows = dict(line.split(",") for line in path.read_text().splitlines()[1:] if line)
    rows[today] = str(count)
    path.write_text("date,followers\n" + "".join(f"{d},{n}\n" for d, n in sorted(rows.items())))


def pull(days, max_posts, env):
    status, me = get("/users/me", {"user.fields": "public_metrics"}, env)
    if status != 200:
        sys.exit(f"X answered {status} on /users/me: {json.dumps(me)[:300]}")
    user = me["data"]
    save_followers(user["public_metrics"]["followers_count"])
    start = (report.now() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    params = {"max_results": 100, "exclude": "replies,retweets", "start_time": start,
              "tweet.fields": FIELDS}
    posts, private = [], True
    while len(posts) < max_posts:
        params["max_results"] = max(5, min(100, max_posts - len(posts)))
        status, page = get(f"/users/{user['id']}/tweets", params, env)
        if status in (400, 403) and private:
            # Private stats need user-level login on your own app. Fall back to public.
            private = False
            params["tweet.fields"] = FIELDS.replace("non_public_metrics,", "")
            continue
        if status != 200:
            sys.exit(f"X answered {status} on your posts: {json.dumps(page)[:300]}")
        posts += page.get("data", [])
        token = page.get("meta", {}).get("next_token")
        if not token:
            break
        params["pagination_token"] = token
    posts = posts[:max_posts]
    report.upsert([to_row(t) for t in posts], "api")
    return {"handle": user["username"], "posts": len(posts), "private_stats": private,
            "followers": user["public_metrics"]["followers_count"],
            "estimated_cost_usd": round(len(posts) * POST_READ + USER_READ, 3)}


def arg(argv, name, default):
    return int(argv[argv.index(name) + 1]) if name in argv else default


if __name__ == "__main__":
    days = min(29, arg(sys.argv, "--days", 7))
    print(json.dumps(pull(days, arg(sys.argv, "--max-posts", 200), load_env())))
