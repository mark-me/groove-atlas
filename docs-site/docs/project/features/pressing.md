---
icon: lucide/disc-3
---

# What is special about your pressing

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.19.0](../roadmap.md#v0190) | Planned | [#390](https://github.com/mark-me/groove-atlas/issues/390) | [A new page for a record](record-page.md) · [Rare and wanted](rare-and-wanted.md) · [The year of the music and of the pressing](two-years.md) · [One cover for an album](one-cover.md) · [D1](../decisions.md#d1) |

## Why

The record that comes out of the sleeve in the app is always black. Yours may be blue, numbered, or pressed with the wrong label. Discogs knows it, and it is often why someone bought that one.

## What you see

- **On the page of a record**: its colour, whether it is numbered, limited, in mono, or something else out of the ordinary, how heavy it is, and when and where it was pressed.
- **Special pressings**, on **Rare and wanted**: all your records with something special.

## Rules

- **The kinds**: coloured vinyl, picture disc, numbered, limited edition, Record Store Day, mono, etched or one-sided, a mistake (a misprint or a mispress), and promo. All but the colour are fixed terms of Discogs.
- **The colour is in free text**, such as "Olive Green & Bone Mix". The app has a list of words for colours. What it does not know, such as "Mulberry", is shown as text and has no colour.
- **A colour of something else does not count**: "Dark Orange Labels" and "Silver Cover" are not about the vinyl. Nor does black by itself.
- **The drawing is an approximation.** One colour is plain, two or more are mixed, and "split" is two halves. What is see-through is drawn so. A set with a disc in each colour has the first one drawn, and all named.
- **Heavy vinyl**, of 180 grams or more, is on the page of the record and is no kind of its own: with 272 records it is not special.
- **Pressed in the year of the music** is said on the page of a record, in words. It does not say "first pressing", as there can be several in one year.
- **It is about the record you have**, so each pressing of an album is by itself.
- **The words of Discogs** are always there next to the drawing, and the colour is never the only sign.
- **Before the next load** the record is black, as it is now, and **Special pressings** says that the next load brings them.

## Not included

- **The number on your copy**, and in what state it is: that is not at Discogs with the release, or yours to keep ([D1](../decisions.md#d1)).
- **What it is worth.** [Rare and wanted](rare-and-wanted.md) has how many people have it and want it.
- **What is scratched in the run-out.** Discogs has it for many records, but it takes the record in your hand to know which one is yours.
- **Pressings you do not have.**

## Open questions

- **How does the page of a record show it?** With labels below the title, or as the record itself in its colour, with a sentence. The advice is the record itself.
- **How are all of them shown?** As a wall of discs in the order of the rainbow, or by kind, with the disc coming out of the cover. The advice is by kind, with the coloured ones first.

## Done when

- [ ] A load stores the terms and the text of the format, checked by a test
- [ ] The texts of the tried collection give the right colours, and those about a label or a sleeve none, checked by a test
- [ ] Each kind has the right records, and a box with several formats counts once, checked by a test
- [ ] With a database from before this load, the pages work and say what to do, checked by a test
- [ ] A name of a colour from Discogs cannot get into the style of the page by itself: only colours of the list do, checked by a test
- [ ] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

Discogs gives it with each release, under `formats`, with `descriptions` and `text`. The load reads the name and the number only. It takes no request more.

| Tried on 1,483 records, of which 1,219 on vinyl | |
| ----------------------------------------------- | --- |
| With something special | 364 |
| Limited edition | 189 |
| A colour that was recognised | 155 |
| Mono | 117 |
| Numbered | 25 |
| Record Store Day | 20 |
| Picture disc, etched or one-sided, a mistake | 8 each |
| Promo | 7 |
