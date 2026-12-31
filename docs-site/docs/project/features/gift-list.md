---
icon: lucide/gift
---

# A list to give from

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.16.0](../roadmap.md#v0160) | Planned | [#355](https://github.com/mark-me/groove-atlas/issues/355) | [In the shop](in-the-shop.md) · [Your wantlist in Discover](wantlist.md) · [D3](../decisions.md#d3) · [D10](../decisions.md#d10) |

## Why

"What do you want for your birthday?" The answer is on your shopping list, but that is in an app behind your password. And who gives you a record often knows little about them: which one is it exactly, and does the pressing matter?

## What you see

**To look for**, the shopping list of [In the shop](in-the-shop.md), has a button **Make a list to give from**. You tick the albums that go on it, and get a page that is easy to read for someone who does not collect records:

- **For each album**: the artist, the title, the year, and a link to it at Discogs.
- **A note**, when you wrote one, such as "Only on vinyl" or "Any pressing is fine".
- **A line at the top** that you write yourself.

**Print** makes a sheet or a PDF of it, and **Copy as text** puts it in a message. On a phone **Share** hands it to another app.

## Rules

- **You send it yourself.** The app sends nothing, and there is no address where others can open the list: an installation has one owner ([D3](../decisions.md#d3)).
- **What is ticked at first** is what you put on the shopping list yourself. What comes from your wantlist at Discogs is there too, not ticked.
- **A note belongs to the album**, and is kept with it in `shopping.yml`, so you also see it in the shop. An album of your wantlist gets a note only once you put it on your own list.
- **The line at the top and the ticks are not kept.** They are for this one time.
- **No covers.** Discogs gives its images for personal use, and this list goes to others. The same reason as for the screenshots ([D10](../decisions.md#d10)).
- **Nothing about you**: no name, no number of records, no value, and not the address of the app.
- **The day it was made** is on it. Who gets an old list then knows to ask.
- **An album that you have by now** is not on it, as it is off the shopping list after a load.
- **On paper** it is black on white, with no menu and no buttons, and an album is never split over two pages. The link is written out in short.
- **An empty shopping list** says how to put something on it, and has no button.

## Not included

- **Who gives what.** Two people with the same list can buy the same record. The app does not know who has it, so agreeing on that is up to them.
- **Prices, and shops** that have it.

## Done when

- [ ] The list has what was ticked, with the notes, checked by a test
- [ ] Neither the page nor the text has a cover, a name, a value or the address of the app, checked by a test
- [ ] A note stays with its album after a load, checked by a test
- [ ] **Copy as text** gives the same albums as the page
- [ ] Printed, it is readable in black and white, tried in Firefox and Chromium
- [ ] Making and printing the list works without JavaScript; **Copy as text** and **Share** are only there when they work
- [ ] The user guide describes it

## How it could be built {#how}

After [In the shop](in-the-shop.md), as it needs its list. It needs no new load and no new package: the browser prints, copies and shares.
