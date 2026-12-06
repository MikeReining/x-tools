import unittest
from datetime import date

from datetime import datetime

from check import budget, check, links, waiting
import subprocess
import sys
import tempfile
from pathlib import Path

from judge import QUESTIONS, judge, provider_and_key, request_for

TODAY = date(2026, 12, 4)


def card(n, draft, author="@a", lane="newcomer", **extra):
    return {"n": n, "author": author, "lane": lane, "draft": draft, **extra}


class CheckTest(unittest.TestCase):
    def test_clean_reply_passes(self):
        r = check([card(1, "Day 3 of a paywall test is where it gets real.")], [], TODAY)
        self.assertEqual(r, [{"n": 1, "ok": True, "problems": []}])

    def test_hard_rules(self):
        r = check([card(1, "See https://x.y — #ai " + "a" * 200)], [], TODAY)[0]["problems"]
        self.assertIn("dash", r)
        self.assertIn("link, hashtag or mention", r)
        self.assertTrue(any("characters" in p for p in r))

    def test_question_share_scales_with_batch(self):
        two = check([card(1, "Which store first?"), card(2, "What stack?", "@b")], [], TODAY)
        self.assertTrue(all(not c["ok"] for c in two))
        ten = [card(i, f"Statement {i}.", f"@u{i}") for i in range(1, 9)]
        ten += [card(9, "Which store first?", "@q1"), card(10, "What stack?", "@q2")]
        self.assertTrue(all(c["ok"] for c in check(ten, [], TODAY)))

    def test_one_card_per_newcomer_ever_but_conversations_continue(self):
        for decision in ("replied", "edited", "discarded", "skip", ""):
            ledger = [{"date": "2026-10-01", "author": "@pat", "lane": "newcomer", "decision": decision}]
            self.assertFalse(check([card(1, "Nice call.", "@Pat")], ledger, TODAY)[0]["ok"], decision)
            self.assertTrue(check([card(1, "Nice call.", "@pat", "conversation")], ledger, TODAY)[0]["ok"])
        self.assertTrue(check([card(1, "Nice call.", "@sam")], ledger, TODAY)[0]["ok"])


def row(run, decision, author="@a"):
    return {"run": run, "author": author, "decision": decision}


class WaitingTest(unittest.TestCase):
    def test_no_batch_yet_goes(self):
        self.assertEqual(waiting([]), "go")
        self.assertEqual(waiting([row("2026-12-04 08:00", "skip")]), "go")

    def test_one_reply_in_the_last_batch_is_enough(self):
        ledger = [row("2026-12-04 08:00", ""), row("2026-12-04 08:00", "edited", "@b")]
        self.assertEqual(waiting(ledger), "go")

    def test_untouched_or_discarded_last_batch_waits(self):
        for decision in ("", "discarded"):
            ledger = [row("2026-12-03 18:00", "replied"), row("2026-12-04 08:00", decision)]
            self.assertEqual(waiting(ledger), "wait", decision)

    def test_skips_after_the_batch_do_not_hide_it(self):
        ledger = [row("2026-12-04 08:00", ""), row("2026-12-04 11:00", "skip", "@s")]
        self.assertEqual(waiting(ledger), "wait")
        ledger[0]["decision"] = "replied"
        self.assertEqual(waiting(ledger), "go")

    def test_cli_prints_go_or_wait(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.csv"
            path.write_text("date,run,lane,author,decision\n2026-12-04,2026-12-04 08:00,newcomer,@a,\n")
            here = Path(__file__).parent / "check.py"
            out = subprocess.run([sys.executable, str(here), "--waiting", str(path)],
                                 capture_output=True, text=True, check=True).stdout
            self.assertEqual(out.strip(), "wait")


class JudgeTest(unittest.TestCase):
    def fake(self, scores_by_draft):
        calls = []

        def post(url, headers, body):
            calls.append((url, headers, body))
            draft = body["state"].rsplit("DRAFT:\n", 1)[1]
            return {"answers": {q: {"type": "noul", "noul": s} for q, s in scores_by_draft[draft].items()}}
        return post, calls

    def test_both_providers_send_the_documented_shape(self):
        c = card(1, "Same, shipping on iOS first.", bio="iOS dev", post="new here")
        for provider, url, header in (("scaledown", "https://api.scaledown.ai/v1/scaledown", "x-api-key"),
                                      ("typesafe", "https://api.typesafe.ai/v1/systemone", "Authorization")):
            post, calls = self.fake({c["draft"]: {"unique": 0.9, "personal": 0.9, "human": 0.9}})
            r = judge([c], [], provider, "k", TODAY, post)
            self.assertTrue(r[0]["ok"])
            sent_url, headers, body = calls[0]
            self.assertEqual(sent_url, url)
            self.assertIn(header, headers)
            self.assertEqual(set(body["questions"]), set(QUESTIONS))
            self.assertTrue(all(q["type"] == "noul" for q in body["questions"].values()))

    def test_low_score_names_the_problem(self):
        c = card(1, "Love this journey!")
        post, _ = self.fake({c["draft"]: {"unique": 0.8, "personal": 0.1, "human": 0.2}})
        r = judge([c], [], "scaledown", "k", TODAY, post)[0]
        self.assertFalse(r["ok"])
        self.assertEqual(r["problems"], ["not about this person's bio or post", "reads as AI-written"])

    def test_state_carries_todays_sent_replies_and_earlier_passes(self):
        ledger = [{"date": "2026-12-04", "decision": "replied", "sent_text": "Sent earlier today."},
                  {"date": "2026-12-03", "decision": "replied", "sent_text": "Yesterday's."}]
        a, b = card(1, "First draft."), card(2, "Second draft.", "@b")
        post, calls = self.fake({d: {"unique": 0.9, "personal": 0.9, "human": 0.9} for d in ("First draft.", "Second draft.")})
        judge([a, b], ledger, "scaledown", "k", TODAY, post)
        first, second = calls[0][2]["state"], calls[1][2]["state"]
        self.assertIn("Sent earlier today.", first)
        self.assertNotIn("Yesterday's.", first)
        self.assertIn("- First draft.", second)

    def test_env_file_picks_the_provider(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            env.write_text('# judge\nexport TYPESAFE_API_KEY="ts-1"\n')
            self.assertEqual(provider_and_key({}, env), ("typesafe", "ts-1"))
            self.assertEqual(provider_and_key({"SCALEDOWN_API_KEY": "sd-2"}, env), ("scaledown", "sd-2"))
            self.assertEqual(provider_and_key({}, Path(d) / "missing"), (None, None))

    def test_request_is_plain_json(self):
        body = request_for("typesafe", card(1, "x"), [])
        self.assertEqual(body["model"], "jev-latest")


NOW = datetime(2026, 12, 6, 12, 0)


def sent(run, n, channel="card"):
    return [{"run": run, "author": f"@u{i}{channel}", "decision": "", "channel": channel} for i in range(n)]


class BudgetTest(unittest.TestCase):
    def test_fresh_ledger_allows_a_full_run(self):
        self.assertEqual(budget([], NOW), {"cards_left": 20, "links_left": 10, "cards_now": 5, "links_now": 5})

    def test_cards_and_links_count_separately_in_the_last_24_hours(self):
        ledger = sent("2026-12-06 08:00", 15) + sent("2026-12-06 09:00", 4, "link")
        ledger += sent("2026-12-05 11:00", 9)  # 25 hours before NOW: outside the window
        b = budget(ledger, NOW)
        self.assertEqual((b["cards_left"], b["links_left"]), (5, 6))
        self.assertEqual((b["cards_now"], b["links_now"]), (5, 5))

    def test_old_rows_and_skips_do_not_count(self):
        ledger = sent("2026-12-05 11:00", 20) + [{"run": "2026-12-06 08:00", "decision": "skip", "channel": ""}]
        self.assertEqual(budget(ledger, NOW)["cards_left"], 20)

    def test_spent_budget_means_nothing_left(self):
        b = budget(sent("2026-12-06 08:00", 20), NOW)
        self.assertEqual((b["cards_left"], b["cards_now"]), (0, 0))


class LinksTest(unittest.TestCase):
    def test_one_line_per_person_with_reply_and_follow(self):
        cards = [{"author": "@pat", "shared_thing": "you both ship iOS apps.", "draft": "Same, App Review is brutal.",
                  "post_url": "https://x.com/pat/status/123"}]
        out = links(cards)
        self.assertIn("1. @pat: you both ship iOS apps. — [Reply](https://x.com/intent/post?in_reply_to=123&text=", out)
        self.assertTrue(out.endswith("[Follow](https://x.com/intent/follow?screen_name=pat)"))

    def test_no_post_id_means_follow_only(self):
        out = links([{"author": "@pat", "shared_thing": "x", "draft": "y", "post_url": ""}])
        self.assertNotIn("Reply", out)
        self.assertIn("[Follow]", out)


if __name__ == "__main__":
    unittest.main()
