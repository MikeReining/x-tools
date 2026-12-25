# x-tools

Free tools for growing on X and beyond, one folder each. I build them for my own
work. New ones go up first at [@mikereining](https://x.com/mikereining).

| Tool | Runs on | What it does |
| --- | --- | --- |
| [Connector](connector/) | Grok Bot | Finds people who asked to connect, reads their bio, drafts a short reply you send with one tap |
| [Post check](post-check/) | Terminal, or any page | Shows where "Show more" cuts your post, what breaks on X, and what reads like AI |
| [Writer](writer/) | Claude, or any AI that reads files | Learns your voice from your own posts, then drafts from things you actually did |
| [Field Notes](field-notes/) | Claude, plus any image tool | Turns one idea into a hand-drawn infographic with your handle and color |
| [Seven Posts](seven-posts/) | Claude | Makes seven Instagram, TikTok or LinkedIn photo posts for your business, each built like one that took off |
| [Optimizer](optimizer/) | Grok Bot, optionally your own X app | Reads your own posts each morning, tells you what actually worked, tests one change a week |

Nothing here posts, replies or follows for you.

## Install

**Connector and Optimizer** set themselves up. Send your Grok Bot the one
message at the top of the tool's page.

**Writer, Field Notes and Post check** install together in Claude Code:

```
/plugin marketplace add mikereining/x-tools
/plugin install x-kit@x-tools
```

**Seven Posts** installs on its own. In Claude Code, paste: "Install the
seven-posts skill from https://github.com/mikereining/x-tools/tree/main/seven-posts
and run it."

For the X kit, say "learn my voice" or "make a field notes card about...".

In another AI, attach the tool's `SKILL.md` and say "follow this". For the
Writer, attach `hooks.md` too.
