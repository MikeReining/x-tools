# Seven Posts

A skill for Claude that makes a week of photo posts for a business. Seven at a
time, each built like a post that already travelled, and each with its own look.

1. It reads your website and asks one question.
2. It searches a public library for small accounts whose posts went far past
   their followers. One had 122 followers and 457,000 views. It opens each one
   and works out how it was built.
3. It writes seven posts from your facts, and designs each as its own thing.
4. It checks every slide for text that's cut off, too small or hard to read,
   and flags posts that look alike.
5. You answer "yes 1, 3, 5, no 2 too salesy". It remembers why.

It never posts for you, and it has no analytics. You tell it what worked.

## Install

In the Claude desktop app, open the **Code** tab, choose an empty folder and
paste this:

```
Install the seven-posts skill from https://github.com/mikereining/x-tools/tree/main/seven-posts and run it.
```

You need a paid Claude plan, Chrome (or Edge), and Python 3, which Claude can
help you install. Any other AI that can read files and run commands should work
too: point it at `SKILL.md`.

## What it costs

The skill is free, and so are posts made with your own photos or with none. If
you want generated photos, they cost about a cent each through your own
[OpenRouter](https://openrouter.ai) account. Claude tells you the price first.
All of this uses your normal Claude allowance.

## What it does online

`factory.py` contacts two places: the
[UGC Formats](https://www.ugcformats.com) library, with your search words, and
OpenRouter, only if you ask for a generated photo. Slides can load fonts from
Google. Claude also reads your website.

Copy how a post is built. Don't copy its words or pictures.

## Instructions for Claude

Copy this folder to `~/.claude/skills/seven-posts/`, replacing an older copy.
Then read the `SKILL.md` you copied and follow it.

Made by [Mike Reining](https://x.com/mikereining). MIT licence.
