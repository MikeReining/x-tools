---
name: field-notes
description: Turn one idea into a hand-drawn notebook infographic for X, in the same recognizable style every time, with the person's own handle and accent color. Use when someone wants an infographic, a diagram, a sketch card, an image for an X post or article cover, or says "field notes".
---

# Field Notes

One idea, drawn like a page from a builder's notebook: cream paper, charcoal
pencil, one colored pen. The same look every time, so people know the card is
theirs before they read the name. `example.jpg` next to this file shows it.

## First time

Look for `~/.x-kit/field-notes.md`. If it's missing, ask two things and save
the answers there:

1. Their X handle, for the small signature. Skip this if
   `~/.x-kit/voice.md` already has it.
2. One accent color. Offer brick red (`#A63A32`), ink blue (`#2F4B8F`), forest
   green (`#2E6B4A`) or their own. One color only, and they keep it.

## Make a card

1. **Find the one idea.** If the source is a post, it's the line people would
   repeat. If you can't say it in one sentence, the card isn't ready.
2. **Pick the layout that fits the idea:**

   | Layout | Use it for |
   | --- | --- |
   | **Before / After** | A habit or workflow that changed. Left plain, right in the accent color |
   | **Balance** | A tradeoff. A hand-drawn scale with 2 to 4 short items a side |
   | **Three-step loop** | A process. Three boxes and arrows |
   | **Annotated receipt** | One real number, circled, with a handwritten note on why it matters |

   Don't use the same layout twice in a row. Note each card's date and layout
   in `field-notes.md` so you can tell.
3. **Write every word that will appear, about 25 at most** without the signature:
   title, labels, and one takeaway at the bottom.
4. **Check the words as a skeptic.** Short labels drift into being wrong.
   "Same bug" and "similar bug" are different claims. Numbers must come from
   the person.
5. **Fill in the prompt** below. Don't put the layout's name in it:
   write "Before / After" and the image will print those words. Describe what
   you see instead, such as two halves split by a dashed line. Naming an
   object, such as a paper receipt, is fine. Show the layout and the exact words in one
   message, and get a yes before making the image if it costs money.
6. **Make the image** with whatever image tool you have. If you have none, hand
   over the finished prompt to paste into Grok, ChatGPT or Gemini, and ask them
   to send you the result. The prompt works alone. If you attach
   `example.jpg`, add this line: "Match the attached image's style only.
   Ignore its words, handle and color."
7. **Look at the result before handing it over.** Read every word in it
   letter by letter. Wrong spelling, extra words, a second color or a face
   means you run it again. Shrink it to phone width: if a label can't be
   read, cut words instead of shrinking the type.

Sizes: `16:9` for a post. `5:2` for an X Article cover, because X crops
anything taller.

## The prompt

```text
A hand-drawn notebook infographic, [16:9 | 5:2]. It looks like a page from a
builder's sketchbook: warm cream paper with light texture, charcoal pencil and
black ink, slightly sketchy double-stroke edges, light cross-hatching.

Color: charcoal black for everything, plus one pen in [ACCENT NAME, HEX], used
only for underlines, the circle around a key number, and the main arrow. No other color.

Lettering: clean, bold, hand-lettered print, large enough to read on a phone.
Spell every word exactly as written below. Add no other words.

Drawing: [WHAT IS DRAWN WHERE, in one or two sentences]

Title, top: "[TITLE]"
Labels: "[LABEL]", "[LABEL]", "[LABEL]"
Takeaway, bottom center, underlined in the accent pen: "[ONE LINE]"
Signature, small, bottom right: "@[HANDLE]"

Simple stick figures, boxes, arrows and charts only. No realistic people, no
faces, no gradients, no 3D, no gloss, no logos. Plenty of empty paper.
```

## Alt text

Write one plain sentence saying what the card shows, for the image description
on X.
