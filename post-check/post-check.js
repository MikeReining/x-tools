#!/usr/bin/env node
// Checks a draft X post: where "Show more" cuts it, what breaks when you paste
// it, what reads like AI. Plain rules, no model, no network. The same file runs
// on the web page and from a terminal:
//
//   node post-check.js draft.txt
//   pbpaste | node post-check.js -
//
// Exits 1 when something breaks on X or reads like AI. Notes alone exit 0.

(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.PostCheck = api;
})(typeof globalThis === 'object' ? globalThis : this, function () {
  'use strict';

  // Measured on two long posts on x.com, 2026-12-24: the timeline showed 280
  // and 276 characters, and the shorter one stopped at the end of a word.
  const FOLD = 280;
  const LONG_FIRST_LINE = 100;
  const WALL = 240;

  const URL = /https?:\/\/[^\s]+|\b(?:[a-z0-9-]+\.)+(?:ai|com|io|co|org|net|dev|app|gg|xyz|me|so|sh|ly|tv|to)\b(?:\/[^\s]*)?/gi;
  const EMOJI = /\p{Extended_Pictographic}(?:\uFE0F|\p{Emoji_Modifier}|\u200D\p{Extended_Pictographic}\uFE0F?)*/gu;

  // X counts most letters as 1, a link as 23, an emoji as 2, and anything
  // outside its light ranges (Chinese, Japanese, arrows) as 2.
  function light(cp) {
    return cp <= 4351 || (cp >= 8192 && cp <= 8205) || (cp >= 8208 && cp <= 8223) || (cp >= 8242 && cp <= 8247);
  }
  function xLength(text) {
    let n = 0;
    const rest = text.replace(URL, () => { n += 23; return ''; }).replace(EMOJI, () => { n += 2; return ''; });
    for (const ch of rest) n += light(ch.codePointAt(0)) ? 1 : 2;
    return n;
  }

  // Splits the post into what the timeline shows and what sits behind "Show more".
  function fold(text) {
    if (xLength(text) <= FOLD) return { shown: text, hidden: '' };
    let end = 0;
    for (const m of text.matchAll(/\S+/g)) {
      const next = m.index + m[0].length;
      if (xLength(text.slice(0, next)) > FOLD) break;
      end = next;
    }
    if (!end) end = FOLD; // one unbroken run of characters
    return { shown: text.slice(0, end), hidden: text.slice(end) };
  }

  const AI_PHRASES = [
    'delve', 'tapestry', 'testament to', 'game-changer', 'game changer', 'game-changing', 'supercharge',
    'seamless', 'seamlessly', 'robust', 'leverage', 'leveraging', 'utilize', 'synergy', 'furthermore',
    'moreover', 'in conclusion', 'arguably', 'elevate your', 'unlock the', 'unlock your', 'unleash',
    'harness the power', 'cutting-edge', 'revolutionize', 'deep dive', "let's dive in", 'dive into',
    "in today's fast-paced world", "in today's world", 'ever-evolving', "here's the thing", "here's the kicker",
    'let that sink in', 'read that again', 'the real secret', 'buckle up', "it's worth noting",
    'the future is here', 'and honestly?',
  ];

  const AI_SHAPES = [
    { re: /\b(?:it|this|that)(?:'s| is) not (?:just |only |about )?[^.!?\n]{2,60}[.,;:]\s*(?:it|this|that)(?:'s| is)\b/gi,
      why: 'The "it\'s not X, it\'s Y" shape. Say Y and stop.' },
    { re: /\b(?:isn't|aren't|wasn't) (?:just|only|about) [^.!?\n]{2,60}[.,;:]\s*(?:it|they|this|that)(?:'s|'re| is| are| was)\b/gi,
      why: 'The "isn\'t just X, it\'s Y" shape. Say Y and stop.' },
    { re: /\b(?:was|were|is|are) (?:never|not) (?:just |only |about |really )?the (?:problem|point|issue|goal|answer|hard part)\b[^.!?\n]{0,40}[.,;:]\s*(?:it|they|i|we|the \w+)\b/gi,
      why: 'The "X was never the problem, Y was" shape. Say Y and stop.' },
    { re: /\b(?:problem|point|issue|goal|answer) (?:wasn't|isn't|was never|is never|was not|is not) [^.!?\n]{2,60}[.,;:]\s*(?:it|they)(?:'s| was| were| is)\b/gi,
      why: 'The "the problem wasn\'t X, it was Y" shape. Say Y and stop.' },
    { re: /\bnot only\b[^.!?\n]{2,80}\bbut also\b/gi, why: '"Not only, but also". Make it two plain sentences.' },
    { re: /\b(?:no|zero) [a-z]+\. (?:no|zero) [a-z]+\. (?:no|zero|just) /gi, why: 'The "No X. No Y. Just Z." drumroll. Say Z.' },
  ];

  const BAIT = [
    /\blike (?:and|\+|&) (?:retweet|repost|rt|follow|comment)\b/gi,
    /\b(?:rt|retweet|repost) (?:this )?if\b/gi,
    /\bcomment ["“'][^"”'\n]{1,30}["”']/gi,
    /\bdrop a (?:\S+ )?(?:below|in the comments|if)\b/gi,
    /\bfollow (?:me )?for more\b/gi,
    /\btag (?:a friend|someone)\b/gi,
  ];

  const LAZY_END = /(?:^|\n|[.!?]\s+)((?:what do you think|thoughts|agree|who's with me)\?)\s*$/i;

  const MARKDOWN = [
    { re: /\*\*[^*\n]+\*\*/g, why: 'X shows the asterisks. Remove them.' },
    { re: /\[[^\]\n]+\]\([^)\s]+\)/g, why: 'X shows the brackets. Paste the bare link.' },
    { re: /^#{1,6} .+$/gm, why: 'X has no headings in posts. It shows the # sign.' },
    { re: /^> .+$/gm, why: 'X has no quote blocks in posts. It shows the > sign.' },
    { re: /`[^`\n]+`/g, why: 'X shows the backticks. Remove them.' },
  ];

  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  // group: "breaks" (wrong on X), "ai" (reads like AI), "note" (your call)
  function check(source) {
    const text = String(source).replace(/\r\n/g, '\n').replace(/[‘’]/g, "'").trim();
    const found = [];
    const add = (group, match, why) => {
      if (!found.some((f) => f.why === why && f.match === match)) found.push({ group, match: match.trim(), why });
    };
    const all = (group, re, why) => { for (const m of text.matchAll(re)) add(group, m[0], why); };
    if (!text) return found;

    for (const r of MARKDOWN) all('breaks', r.re, r.why);

    for (const p of AI_PHRASES) {
      const m = text.match(new RegExp(`(?<![\\w-])${escape(p)}(?![\\w-])`, 'i'));
      if (m) add('ai', m[0], 'A stock AI phrase. Use the plain word, or cut it.');
    }
    for (const r of AI_SHAPES) all('ai', r.re, r.why);
    const dashes = text.match(/—|[^\S\n]–[^\S\n]|\S[^\S\n]+--?[^\S\n]+\S/g);
    if (dashes) add('ai', dashes.length === 1 ? 'a dash' : `${dashes.length} dashes`, 'Many readers take dashes as an AI tell. Use a period or a comma.');

    for (const re of BAIT) all('note', re, "Asks for engagement. X's payout rules bar doing this repeatedly.");
    const end = text.match(LAZY_END);
    if (end) add('note', end[1], 'A generic closer. Ask something only this post could ask, or end on your point.');
    all('note', /(?<![\w&/])#[a-z]\w*/gi, 'A hashtag. It rarely helps and can look like spam.');
    const links = text.match(URL);
    if (links) add('note', links.join(', '), 'A link sends people away before they reply. Many put it in the first reply instead.');
    const first = text.split('\n')[0];
    const opener = first.split(/(?<=[.!?:])\s/)[0];
    if (xLength(opener) > LONG_FIRST_LINE) add('note', `${opener.slice(0, 48)}…`, `Your opening sentence is ${xLength(opener)} characters. A shorter one is easier to stop on.`);
    for (const para of text.split('\n')) {
      if (xLength(para) > WALL) add('note', `${para.slice(0, 48)}…`, `${xLength(para)} characters with no line break. That is a wall on a phone.`);
    }
    const emoji = text.match(EMOJI);
    if (emoji && emoji.length > 3) add('note', emoji.slice(0, 6).join(''), `${emoji.length} emoji. More than a few reads like an ad.`);
    return found;
  }

  return { FOLD, xLength, fold, check };
});

if (typeof module === 'object' && typeof require === 'function' && require.main === module) {
  const { readFileSync } = require('node:fs');
  const file = process.argv[2];
  if (!file) {
    console.log('usage: post-check.js <draft.txt>   (or - to read from a pipe)');
    process.exit(2);
  }
  const text = readFileSync(file === '-' ? 0 : file, 'utf8').trim();
  const { FOLD, xLength, fold, check } = module.exports;
  const cut = fold(text);
  const found = check(text);
  console.log(`${xLength(text)} characters`);
  console.log(cut.hidden ? `"Show more" cuts after: ...${cut.shown.slice(-60).replace(/\n/g, ' ')}` : `No "Show more": it fits in ${FOLD}.`);
  const titles = { breaks: 'Breaks on X', ai: 'Reads like AI', note: 'Worth a look' };
  for (const [group, title] of Object.entries(titles)) {
    const items = found.filter((f) => f.group === group);
    if (items.length) console.log(`\n${title}\n${items.map((f) => `- ${f.match}: ${f.why}`).join('\n')}`);
  }
  if (!found.length) console.log('\nNothing to fix.');
  process.exitCode = found.some((f) => f.group !== 'note') ? 1 : 0;
}
