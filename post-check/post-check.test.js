const test = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync, spawnSync } = require('node:child_process');
const { join } = require('node:path');
const { FOLD, xLength, fold, check } = require('./post-check.js');

const groups = (text, group) => check(text).filter((f) => f.group === group);

test('counts the way X does: links 23, emoji 2, arrows 2', () => {
  assert.equal(xLength('hello'), 5);
  assert.equal(xLength('see https://example.com/a/very/long/path/that/goes/on'), 4 + 23);
  assert.equal(xLength('ok 👍🏽'), 5);
  assert.equal(xLength('👨‍👩‍👧'), 2);
  assert.equal(xLength('0 → 7'), 6);
});

test('fold: a post that fits has no Show more', () => {
  assert.deepEqual(fold('a'.repeat(FOLD)), { shown: 'a'.repeat(FOLD), hidden: '' });
});

test('fold: cuts at a word end and loses nothing', () => {
  const text = 'word '.repeat(100).trim();
  const { shown, hidden } = fold(text);
  assert.equal(shown + hidden, text);
  assert.ok(xLength(shown) <= FOLD);
  assert.ok(shown.endsWith('word'));
  assert.ok(xLength(shown) > FOLD - 6);
});

test('fold: one unbroken run still cuts', () => {
  assert.equal(fold('a'.repeat(400)).shown.length, FOLD);
});

test('a clean post comes back clean', () => {
  const post = 'I deleted 5 of my 6 bots.\n\nMy weekly limit stopped running out.\n\nThe bots were talking to each other. Every message was billed.';
  assert.deepEqual(check(post), []);
});

test('markdown breaks on X', () => {
  assert.equal(groups('**Big** news\n# Title\n[site](https://a.com)\n> quote\nrun `npm i`', 'breaks').length, 5);
});

test('AI phrases match whole words only', () => {
  assert.equal(groups("Let's delve into it", 'ai').length, 1);
  assert.equal(groups('The seamstress was robustly built by Delver', 'ai').length, 0);
});

test('AI shapes, with straight and curly quotes', () => {
  assert.equal(groups("It's not a tool. It's a movement.", 'ai').length, 1);
  assert.equal(groups('It’s not just fast, it’s free.', 'ai').length, 1);
  assert.equal(groups("This isn't about speed. It's about trust.", 'ai').length, 1);
  assert.equal(groups("It's not ready. I ship Friday.", 'ai').length, 0);
});

test('AI shapes: the "never the problem" versions', () => {
  assert.equal(groups("the problem wasn't the regulars. it was me", 'ai').length, 1);
  assert.equal(groups('the regulars were never the problem. i was', 'ai').length, 1);
  assert.equal(groups('The problem was the oven. It was too small.', 'ai').length, 0);
});

test('a long opening sentence is a note, a one-block post of short ones is not', () => {
  assert.equal(groups("I've logged 41 callouts since September. 17 were the same thing. Limescale. A test strip for your water is about 40p. Buy some.", 'note').length, 0);
  assert.equal(groups('word '.repeat(25), 'note').length, 1);
});

test('a generic closer is a note', () => {
  assert.equal(groups('I raised prices 9%.\n\nWhat do you think?', 'note').length, 1);
  assert.equal(groups('What do you think about when you bake at 5am?', 'note').length, 0);
});

test('dashes: counted once, compound words and list markers are fine', () => {
  assert.equal(groups('One — two — three', 'ai').length, 1);
  assert.equal(groups('A three-day trip in 2020-2024\n- item one\n- item two', 'ai').length, 0);
});

test('bait, hashtags, links and walls are notes, not failures', () => {
  assert.equal(groups('Comment "KIT" and I send it', 'note').length, 1);
  assert.equal(groups('Follow me for more', 'note').length, 1);
  assert.equal(groups('Shipped it #buildinpublic', 'note').length, 1);
  assert.equal(groups('We are #1 in C#', 'note').length, 0);
  assert.equal(groups('Try it: example.com/kit', 'note').length, 1);
  assert.equal(groups(`Short.\n${'words here '.repeat(30)}`, 'note').length, 1);
});

test('empty input does not crash', () => {
  assert.deepEqual(check('  \n'), []);
  assert.deepEqual(fold(''), { shown: '', hidden: '' });
});

test('command line: exit 1 on a problem, 0 on notes only', () => {
  const cli = join(__dirname, 'post-check.js');
  assert.equal(spawnSync('node', [cli, '-'], { input: '**bold**' }).status, 1);
  assert.equal(spawnSync('node', [cli, '-'], { input: 'Shipped #today' }).status, 0);
  assert.match(execFileSync('node', [cli, '-'], { input: 'Plain post.' }).toString(), /Nothing to fix/);
});
