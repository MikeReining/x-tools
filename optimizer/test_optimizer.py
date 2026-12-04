import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import report
from pull import oauth1_header, to_row

NOW = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)


def post(i, hours_ago, views, **extra):
    at = NOW - timedelta(hours=hours_ago)
    return {"id": str(i), "created_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"), "text": f"post {i}",
            "impressions": views, "likes": 1, "replies": 1, "reposts": 0, "quotes": 0,
            "bookmarks": 0, **extra}


def stored(rows):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "posts.csv"
        report.upsert(rows, "test", path)
        return report.read_posts(path)


class StoreTest(unittest.TestCase):
    def test_newest_pull_wins(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "posts.csv"
            report.upsert([post(1, 50, 100)], "grok", path)
            report.upsert([post(1, 50, 900)], "api", path)
            rows = report.read_posts(path)
        self.assertEqual([(r["id"], r["impressions"], r["source"]) for r in rows], [("1", 900, "api")])


class NoteTest(unittest.TestCase):
    def test_yesterday_against_usual(self):
        history = [post(i, 48 + 24 * i, 1000) for i in range(6)]
        rows = stored(history + [post(99, 20, 3000)])
        n = report.note(rows, NOW)
        self.assertEqual(n["usual_views"], 1000)
        self.assertEqual(n["lines"][1], '3.0x "post 99"')

    def test_says_when_history_is_short(self):
        n = report.note(stored([post(1, 20, 500)]), NOW)
        self.assertIn("Not enough history", n["lines"][0])


class WeekTest(unittest.TestCase):
    def test_one_viral_post_is_an_outlier_not_a_trend(self):
        rows = stored([post(i, 24 * (i + 1), 1000) for i in range(9)] + [post(50, 30, 300000)])
        w = report.week(rows, at=NOW)
        self.assertEqual(w["median_views"], 1000)
        self.assertEqual([o["views"] for o in w["outliers"]], [300000])

    def test_fewer_posts_can_mean_more_per_post_and_less_per_day(self):
        # Tony-style numbers: 11 posts at 750 vs 6 posts at 980.
        busy = [post(100 + i, 24 * 3 + i, 750) for i in range(11)]
        quiet = [post(200 + i, 24 * 2 + i, 980) for i in range(6)]
        d = report.week(stored(busy + quiet), at=NOW)["by_posts_per_day"]
        self.assertEqual(d[6]["views_per_post"], 980)
        self.assertEqual(d[11]["views_per_post"], 750)
        self.assertLess(d[6]["median_views_per_day"], d[11]["median_views_per_day"])

    def test_experiment_verdicts(self):
        before = [{"impressions": 1000}] * 5
        self.assertEqual(report.verdict(before, [{"impressions": 1300}] * 5)["result"], "keep")
        self.assertEqual(report.verdict(before, [{"impressions": 700}] * 5)["result"], "drop")
        self.assertEqual(report.verdict(before, [{"impressions": 1100}] * 5)["result"], "no clear change")
        self.assertEqual(report.verdict(before, [{"impressions": 5000}] * 2)["result"], "not enough posts yet")


class PullTest(unittest.TestCase):
    def test_oauth1_signature_matches_x_docs_example(self):
        # https://developer.x.com/en/docs/authentication/oauth-1-0a/creating-a-signature
        env = {"X_API_KEY": "xvz1evFS4wEEPTGEFPHBog",
               "X_API_SECRET": "kAcSOqF21Fu85e7zjz7ZN2U4ZRhfV3WpwPAoE3Z7kBw",
               "X_ACCESS_TOKEN": "370773112-GmHxMAgYyLbNEtIKZeRNFsMKPR9EyMZeS9weJAEb",
               "X_ACCESS_SECRET": "LswwdoUaIvS8ltyTt5jkRh4J50vUPVVHtR2YPi5kE"}
        params = {"status": "Hello Ladies + Gentlemen, a signed OAuth request!", "include_entities": "true"}
        h = oauth1_header("POST", "https://api.twitter.com/1.1/statuses/update.json", params, env,
                          nonce="kYjzVBB8Y0ZFabxSWbWovY3uYSQ2pTgmZeNu2VS4cg", timestamp=1318622958)
        self.assertIn('oauth_signature="hCtSmYh%2BiHYCEqBWrE7C7hYmtUk%3D"', h)

    def test_private_impressions_win_over_public(self):
        t = {"id": "1", "created_at": "2026-12-03T10:00:00.000Z", "text": "hi",
             "public_metrics": {"impression_count": 10, "like_count": 2},
             "non_public_metrics": {"impression_count": 12, "user_profile_clicks": 3},
             "referenced_tweets": [{"type": "quoted", "id": "9"}],
             "entities": {"urls": [{"expanded_url": "https://x.com/a/status/9"}]}}
        r = to_row(t)
        self.assertEqual((r["impressions"], r["profile_clicks"], r["kind"], r["has_link"]), (12, 3, "quote", False))


if __name__ == "__main__":
    unittest.main()
