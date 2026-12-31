---
icon: lucide/menu
---

# The menu gets a part for playing

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.20.0](../roadmap.md#v0200) | Planned | [#399](https://github.com/mark-me/groove-atlas/issues/399) | [One place for your collection](collection-menu.md) · [A menu that follows your questions](find-your-way.md) · [How long do you have?](how-long.md) · [A trip through time](trip.md) · [Guess the record](guess-the-record.md) |

## Why

"What shall I play?" is the question an owner has most often, and its answers are in three places: an evening and the songs in **Discover**, the trip through time behind **Years**, and how long you have behind **An evening**. **Discover** is for "What do I miss?", and songs you have are not an answer to that.

## What you see

Five parts in the menu instead of four:

| Menu | Question | Tabs |
| ---- | -------- | ---- |
| **Home** | Where do I start? | |
| **Collection** | What do I have? | **Artists**, **Records**, **Years**, **Value**, **Rare and wanted** |
| **Play** | What shall I play? | **An evening**, **How long?**, **Songs**, **A trip through time**, **Guess the record** |
| **Discover** | What do I miss? | **What you miss**, **In the shop** |
| **Connections** | Who belongs with whom? | **Network**, **People**, **Scenes**, **Styles**, **Places** |

[Search](search-everywhere.md), **Help** and **Settings** are on the right.

![The menu with Home, Collection, Play, Discover and Connections, and below it the five tabs of Play](../../images/sketches/play.webp){ loading=lazy }

The picture is a mock-up. What it calls new has a new place in the menu.

## Rules

- **Only the place in the menu changes.** What is on the pages stays, and so do their addresses: a bookmark of `/evening` or `/trip` works.
- **How long?** is the choice **By the time you have** of [How long do you have?](how-long.md), which gets a tab of its own. Its address stays the one it gets in v0.18.0.
- **Play opens on An evening.**
- **Years keeps its way to the trip**, as that is where you see the years.
- **Five tabs stays the most** a part has.
- **The choices inside a tab stay there**: by instrument and duos in **People**, band families in **Scenes**, studios and plants in **Places**. The search finds what is in them.
- **On a screen where the bar does not fit** it folds away behind a button sooner than now, instead of taking two lines.
- **The guide follows the menu**: it gets a page about **Play**, and a link to a heading that moved still works.

## Not included

- **Other names for the tabs that stay**, or another order.
- **Hiding parts you do not use.**

## Open questions

- **One part more, or two?** The other variant also splits **Connections**, with a part **Who and where** for **People**, **Instruments**, **Duos**, **Places** and **Studios and plants**. Then nothing is behind a choice on a page. The advice is one part more: with six parts and four buttons the bar is full, and on a phone the menu gets long.

## Done when

- [ ] Each page is in the part of the table, and the menu and the tab show where you are, checked by a test
- [ ] Every address that worked still works, checked by a test
- [ ] No part has more than five tabs, checked by a test
- [ ] Help on each page leads to the right place of the guide, checked by a test
- [ ] The bar fits, or folds away, at every width from 360 pixels
- [ ] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

`navigation.py` holds the menu, the tabs and where the guide describes each page. Best built last in the release, as the pages it moves then exist, and [Guess the record](guess-the-record.md) has its place at once.
