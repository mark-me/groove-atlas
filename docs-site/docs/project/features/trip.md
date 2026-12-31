---
icon: lucide/milestone
---

# A trip through time

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.17.0](../roadmap.md#v0170) | Planned | [#366](https://github.com/mark-me/groove-atlas/issues/366) | [Through the years](through-the-years.md) · [The year of the music and of the pressing](two-years.md) · [Records with a birthday](birthdays.md) · [D1](../decisions.md#d1) |

## Why

A collection covers more years than you think, and you mostly play the same few. **Years** shows how many records each year has. It does not invite you to go through them.

## What you see

**A trip through time**, which **Years** leads to: one record for each year, from the oldest to the newest. The year you are at is large, with its record and two buttons: **On to** the next year, and **Another one from** this year. Around it are the covers of all years, those behind you bright and those to come dim. Choose one to go there.

When you are on your way, **Home** has a card with the year you are at.

## Rules

- **The year is that of the music**, not of the pressing.
- **Which record**: one with a pressing from the year itself before a later one, and then the one that most people at Discogs have.
- **No artist twice**, as far as that works. The years with the fewest records choose first. An artist is there again only when a year has nobody else.
- **Not by "Various"**, unless a year has nothing else.
- **Another one** goes through the others of that year. It is for now only: who comes back sees the first choice again.
- **A year without a record** is not on the trip. The numbers count the years that are.
- **Where you are is kept**, in a file `trip.yml` next to the database, as with [Not for me](not-for-me.md). It holds one year and nothing else: not what you played, nor when. A load and an update leave it alone.
- **New records can change the trip.** The year you are at stays.
- **At the end** the page says so, and offers to begin again.
- **The card on Home** is there once you have gone on from the first year, and is gone at the end. It is never in the way of who does not travel.
- **With fewer than ten years** there is no trip.

## Not included

- **A trip backwards, or through one genre.**
- **What you played.** Going on says that you want the next year, no more.
- **A plan**, such as a year each week. You go on when you want to.

## Open questions

- **How are the years shown?** As a ribbon that slides along, or as a shelf with a row for each decade. The advice is the shelf: it shows the whole trip and how far you are. On a phone it slides sideways.

## Done when

- [ ] There is one record for each year with one, by the rules above, checked by a test
- [ ] No artist is there twice while another could be, checked by a test
- [ ] Where you are is there again after a load, checked by a test
- [ ] A file that cannot be read says so, and starts nothing by itself, checked by a test
- [ ] The card on **Home** is only there on the way, checked by a test
- [ ] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

No new load is needed. The file can use `choices.py`, as `hidden.yml` and `labels.yml` do.

Tried on 1,412 albums: all 77 years from 1950 to 2026 have a record, 71 of them with a pressing from the year itself. One artist is there twice, in the early fifties, when there is little to choose from.
