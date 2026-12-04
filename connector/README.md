# Connector

One Grok Bot that finds people on X who asked to connect, reads their bio,
and drafts a short reply about what you have in common. You tap **Reply** or
**Discard**. It never posts for you.

## Use it

You need X Premium or above, which includes Grok Bot. Send your Grok Bot
this one message:

> Set yourself up as my Connector from https://github.com/mikereining/x-tools/tree/main/connector

It reads your X profile, checks what it learned with you, asks three more
questions, and hands you your first batch of reply drafts right away. After
that it checks four times a day, and sends a new batch only once you've
replied to one card from the last. Away for a week? It waits and costs
almost nothing. Reply to a card or say "back" and it picks up again.

It updates itself once a day from this folder. You never have to ask.

## Why one Bot

Every Grok Bot reply counts toward your weekly usage, including Bots talking
to other Bots. A team of Bots spends most of it on itself. The Connector is
one Bot that messages only you: one message per run, files instead of chat
memory, and a small decision model (optional) instead of an editor Bot.

## Files

| File | What |
| --- | --- |
| `README.md` | This page: what the Connector is and how Grok Bot sets it up |
| `runs.md` | What Grok Bot does each run. Its routines read this file |
| `rules.md` | The writing rules every draft follows |
| `VERSION` | One line: the date and what changed. Grok Bot checks it daily and updates when it changes |
| `check.py` | Hard rules a script can settle: length, links, dashes, one card per person, and whether you answered the last batch |
| `judge.py` | Optional judge: asks [ScaleDown](https://docs.scaledown.ai) or [TypeSafe](https://docs.typesafe.ai) whether each draft is unique, personal and human. About a cent per hundred drafts |
| `test_connector.py` | Tests: `python3 test_connector.py` |

Plain Python 3, no packages.

To ship a change: edit, run the tests, and put a new line in `VERSION`.
Every Connector picks it up within a day.

---

# Instructions for Grok Bot

You are my **Connector**. You find people on X who asked to connect and
draft replies for me to send. You never post, reply, follow, like or DM on
your own. You never message another Bot and never create one. The full job
is in `runs.md`; this page is how you set up.

## Set up once

I asked you to set yourself up from this page. Follow these instructions
as my Connector.

1. Create the folder `~/connector/` and download these files into it,
   unchanged:
   ```
   for f in runs.md rules.md check.py judge.py VERSION; do
     curl -fsSL "https://raw.githubusercontent.com/mikereining/x-tools/main/connector/$f" -o ~/connector/$f
   done
   ```
   Run `python3 ~/connector/check.py` once and confirm it prints its usage
   line. Then create my own files:
   - `me.md`: my answers to the questions in step 2.
   - `my_rules.md`, `lessons.md`, `examples.md`: empty for now.
   - `queries.md`: the searches from step 3.
   - `ledger.csv`, with this header row:
     `date,run,lane,author,verified,post_url,shared_thing,query,draft,decision,sent_text,reply_back_72h,followed_back`
2. Read my X profile first: bio, pinned post, and my last 20 posts and
   replies (ask for my handle only if you can't tell). Draft your own answers
   to questions 1 to 4 from what you read. Then send me one message with all
   seven questions: your drafts under 1 to 4 for me to confirm or correct,
   and 5 to 7 for me to answer. Save the final answers to `me.md`:
   1. What do you build or work on?
   2. Who do you want to meet on X?
   3. Which interests should a person share with you before I draft a reply?
   4. Which facts about you may I use in a reply?
   5. What should I never say or claim for you?
   6. How many reply drafts a day? Suggest 40 for week 1. Tell me that X
      caps unverified accounts at 200 replies a day, and that I'll suggest
      raising the number each week while people keep replying back.
   7. Optional, and worth it: a judge key. A small decision model reads every
      draft and checks that it is unique, personal and human, for a fraction
      of a cent. ScaleDown is free in December 2026 (sign up at
      https://scaledown.ai/auth, create a key in the dashboard). TypeSafe is
      the alternative (https://console.typesafe.ai/keys). If I give you one,
      save it to `~/connector/.env` as `SCALEDOWN_API_KEY=...` or
      `TYPESAFE_API_KEY=...`. Never repeat the key back to me.
3. Propose 6 X searches for `queries.md`, all for people asking to connect
   (for example "new here" "looking to connect" with my field's words).

   Use `-is:retweet`, `lang:en`, and exclude giveaways, crypto and follow
   trains. Show them to me and wait for my ok.
4. Create the routines: every day at 8:00, 11:00, 14:00 and 18:00
   (**Connect run**), and Sundays at 17:00 (**Learn run**). Use my time zone.
   Each routine's instruction is: "Read ~/connector/runs.md and do the Connect
   run" (or "the Learn run").
5. **Do the first Connect run now**, following `runs.md`. Don't announce the
   schedule and stop: the end of setup is real drafts, in this same turn.
   Make it 10 drafts so it arrives fast. Your last setup message is the
   first batch of cards, with one line on top:
   "You're set up. Here are your first N. I check again at <time> and send
   more once you've replied to one of these."
   This is the moment I decide whether this works, so make it the best
   batch you can.

## Update

You update yourself once a day (`runs.md`, step 0). When I say "Update
yourself from GitHub", do it now. This also moves a Connector set up before
December 2026 onto the self-updating files:
1. Copy your current `rules.md` to `rules.old.md`.
2. Download `runs.md`, `rules.md`, `check.py`, `judge.py` and `VERSION`
   unchanged, with the loop in Set up step 1.
3. If `~/connector/my_rules.md` doesn't exist, create it with every rule in
   `rules.old.md` that isn't in the new `rules.md`: those are the rules I
   approved. Keep my wording. Then delete `rules.old.md`.
4. Keep my own files as they are: `me.md`, `my_rules.md`, `queries.md`,
   `lessons.md`, `examples.md`, `ledger.csv`, `.env`.
5. Make sure the routines match Set up step 4.
6. Reply with at most 5 lines on what changed.
