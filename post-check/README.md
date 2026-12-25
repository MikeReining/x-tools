# Post check

Paste a draft X post and see it before X does: where "Show more" cuts it, what
breaks when you paste it, and what reads like AI. Plain rules in one file. No
model, no network, no install beyond [Node](https://nodejs.org).

```bash
node post-check.js draft.txt
pbpaste | node post-check.js -
```

| Group | What it catches |
| --- | --- |
| **Breaks on X** | Bold, headings, quote marks and link syntax that X shows as typed characters |
| **Reads like AI** | Stock phrases, the "it's not X, it's Y" shape, dashes |
| **Worth a look** | Links in the post, hashtags, walls of text, a long opening sentence, asking for likes or follows |

The first two groups exit 1, so a script or an agent can stop on them. Notes
are your call and exit 0.

It counts characters the way X does: a link is 23, an emoji is 2. The cut is
at 280, measured on two long posts on x.com on 2026-12-24.

It can't tell you whether a post is good. A clean result means nothing is in
the way.

Tests: `node --test`
