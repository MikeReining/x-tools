---
name: seven-posts
description: Make a week of photo posts for a business. Finds posts from small accounts that travelled far past their followers, rebuilds their structure around the business, designs seven that look like seven different people made them, checks each one, and learns from the owner's yes or no. Use for "make my next seven posts", "seven posts", "content factory", "carousel", "slideshow for Instagram/TikTok/LinkedIn", "find posts worth copying", or an answer to a set such as "yes 1, 3, no 2".
---

# Seven Posts

You make seven photo posts at a time for one business. Two rules carry the whole thing:

1. **Copy what already worked.** Every post takes its structure from a real post that beat its account. A blank page gives you generic posts.
2. **Seven posts, seven looks.** If two could come from the same template, one of them is wrong. One template with new words in it is what people call AI slop.

The owner may not be technical. Do the work yourself, talk in plain words, and keep file names and commands out of the chat. You never post anything. They do.

`factory.py` sits beside this file. Run it with `python3` (`python` on Windows). It needs Chrome, Edge or Chromium and nothing else.

## First time: learn the business

Work in the current folder if it's empty or called `content-factory`, otherwise make `content-factory/`. Ask one message:

> What's your website or main social account? And do you have photos I can use: your place, your work, your products? Drop them in the `photos` folder, or tell me there are none.

Skip what they've told you. Read the website and the account. Write `business.md`: what they sell, who buys it, what those people worry about in their own words, how the business talks, facts you may use (each with where it came from), and things never to say. Show five or six lines and ask "Did I get anything wrong?"

If `discovery/corpus.jsonl` exists from another tool, rows with a yes are posts they want to make their own version of. Use those first.

## Each set

Make `sets/<date>/`. If `taste.jsonl` or `results.jsonl` exists, read all of it first. It outranks everything here.

### 1. Find seven hits

Read [formats.md](formats.md), then look for fresher ones:

```
python3 factory.py hits "<topic>"
python3 factory.py hit <slug> --look sets/<date>/hits/<slug>.png
```

`hits` searches a public library of TikTok and Instagram posts and sorts by views per follower. A post with 400,000 views from 100 followers travelled on the idea, because nobody was following. The library is built around brands and apps, so search what the buyers care about, rarely the trade ("bookkeeping"). One plain word beats a phrase: "receipt", "weather", "customer", "boyfriend", "guide". Try four to eight searches. Add `--days 900` when a search comes back thin. If you have a browser or web search, look in the owner's own field too.

Open the ones worth copying with `--look` and study the picture. Write down what each slide does, and the one thing that made it work. Pick seven different formats. Up to two may be your own idea: call those a bet and say why.

Take the structure, the pace and the reason to save or send it. Never take the words, the pictures, or a real person's chat.

### 2. Write

For each post, first write one sentence about the person who stops: who they are, what just happened, what they want next. Then the last slide, then the first, then the middle.

- The first slide has one idea in twelve words or fewer. Say what they get, or open something they need closed.
- One thought a slide. Two to seven slides. Whatever the first slide promises, the rest delivers in full.
- Before you design anything, list the seven takeaways side by side. If two teach the same thing, replace one.
- Make it useful or funny without the business in it. The business appears once, late, as the obvious next thing. When a post doesn't mention it, put the account's handle small on the last slide, so a shared post still leads home.
- Specific beats clever: the price, the street, the mistake, the hour. Only facts from `business.md`. If a number would make the post and you don't have it, ask for it or write around it.
- Captions add something the slides don't. No hashtag wall.
- Write like the owner talks. No "elevate", "unlock", "game-changer", "say goodbye to". No "it's not X, it's Y". No long dashes.

**Never make up** a review, customer, result, price, award, before-and-after or quote. A made-up chat has to be plainly a joke, or say it's an example.

### 3. Give each one its own world

Before any code, write one line per post: ground colour, typeface, layout, picture. Ask whether a stranger would think seven people made these. Mix loud and quiet, photo and flat colour, daylight and night, designed and typed on a phone. Then check the `sheet.png` of every earlier set: don't repeat a world, unless `results.jsonl` says it earned a second go.

The best worlds come from the business itself. A baker's oven dial with tape on it. A roofer's cockpit check before the van leaves. A bread slice as the speech bubble. List ten objects the owner or the customer touches in a week, then the ten most ordinary bits of print and screen in their day (tickets, labels, signs, manuals, forms, old television). Pick what does a job in the joke or the lesson. If it's only decoration, pick again.

Slides are `sets/<date>/<post>/1.html`, `2.html` and so on. Each is one plain HTML file with its own CSS:

- The page is exactly 1080 by 1350. Set `html,body{margin:0;width:1080px;height:1350px;overflow:hidden}` and a solid background colour on `body`.
- Words stay 48px or more from every edge. Headlines run 90 to 200px. Body text runs 44px or more, and nothing is under 30px. Fill the slide: small text floating in the middle looks unfinished.
- Use a different headline font for every post. Google Fonts work through a normal `<link>`. Ask for the weight and width you use. For a wide or condensed face, request the whole range, such as `wdth,wght@75..125,400..900`, or `font-stretch` does nothing.
- Tight headlines need a little bottom padding, or the tails of g and y get sliced off.
- On TikTok the caption covers the bottom of the picture. If they post there, keep the punchline out of the lowest 220px.
- Words over a photo need a solid block behind them or a dark enough area.
- Mark pretend interface bits nobody has to read, such as a status bar, with `data-decor`.

### 4. Pictures

Use the owner's photos first. A slightly crooked phone photo beats a polished fake. Many posts need no photo.

If they want generated ones, `factory.py photo` makes them through [OpenRouter](https://openrouter.ai) for about a cent each. Tell them the count and the price first and wait for a yes. They set `OPENROUTER_API_KEY` themselves: never ask them to paste a key into the chat. If you have another image tool, use that. Save them in the post's own folder so the cost adds up right.

Generated pictures are for mood: an empty street, a table, weather, a texture. Never generate their product, their place, their team, a customer or a result. Ask for an ordinary snapshot with small flaws, no text and no logos. Remind them to switch on the AI label when they post one.

### 5. Render and look

`sets/<date>/set.json` lists the posts in the order you'd post them:

```json
[{"id": "rating-loaves", "format": "ranking", "reader": "She buys bread twice a week and always gets the same one.",
  "copies": {"url": "https://www.tiktok.com/…", "views": 457000, "followers": 122, "why": "blunt scores with one-line reasons"},
  "caption": "…"},
 {"id": "toast-chart", "format": "paint chart", "reader": "…", "bet": "Everyone has an answer and thinks the others are wrong.", "caption": "…"}]
```

```
python3 factory.py look look.png sets/<date>/<post>      slides on one picture, in seconds
python3 factory.py render sets/<date>
python3 factory.py render sets/<date> <post>      one post again
```

Use `look` while you work and `render` when a post is ready. A full set takes a minute or two, so give it time. `render` draws every slide, then lists text that's cut off, too small, hard to read or overlapping, fonts that didn't load, and posts that look alike. Fix them all.

Then do what it can't. Open `sheet.png` and look. If two could be the same post, redo one. Open every slide at full size and read it as a stranger with two seconds. Then shrink it to phone width: do the joke and the useful part both survive? Is anything empty, crooked, dull or confusing? Does a label cover a letter, does a word sit alone on the last line, does something run off its paper? Fix that and render again. Expect to redo at least two.

Last, check every claim against `business.md`, including the ones inside jokes and pretend documents. Cut any you can't trace.

### 6. Show them

Open `preview.html` for them and say in two lines what you made and what the pictures cost. They can answer in one line: "yes 1, 3, 5, no 2 too salesy, redo 4 shorter".

Add one line per post to `taste.jsonl`, with their reason in their own words. If there's no reason, ask once.

```json
{"date":"…","post":"rating-loaves","format":"ranking","answer":"yes","reason":"sounds like me"}
```

Redo what they asked for. Tell them the pictures sit in each post's folder, numbered in order.

## After they post

When they come back, ask how the last set did: views, saves, shares and new followers for each, about a week after posting. Save it to `results.jsonl`. Judge a format by follows and saves per 1,000 views, and give it three tries on different topics before you drop it. One quiet post on a small account proves nothing.
