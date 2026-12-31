---
icon: lucide/gift
---

# Your year in records

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.16.0](../roadmap.md#v0160) | Done | [#352](https://github.com/mark-me/groove-atlas/issues/352) | [How the collection grew](growth.md) · [Through the years](through-the-years.md) · [A record you may have forgotten](forgotten-record.md) · [D1](../decisions.md#d1) · [D5](../decisions.md#d5) |

## Why

At the end of a year you want to look back: what came in, and what did it bring? **Years** in **Figures** has the records added in a year as a list, and [the universe](growth.md) shows where they landed. Neither tells the story of the year.

## What you see

A page for a year, to scroll through from top to bottom, with one thing at a time:

1. **What came in**: how many albums, as a stack of their covers for each month.
2. **New faces**: the artists you had nothing by before, and the styles that are new on your shelf.
3. **Where it went**: the galaxy that got a larger part of the year than of the year before.
4. **The record that tied the most**: the one that brought together the most artists you had already, and who did that.
5. **The oldest and the newest music** that came in.
6. **Next year**: which of your albums then turn 25, 50, 75 or 100.

![A page with below each other: the covers of a year in a stack for each month, the artists and styles that were new, the galaxy that grew the most, the record that brought artists together, the oldest and newest music, and the albums with a birthday next year](../../images/sketches/year-in-records.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

At the top you go to another year. From 1 December until 31 January **Home** has a card that leads to it.

## Rules

- **It is one long page**, which **Years** in **Figures** leads to. It can be read back, and works without JavaScript.
- **The stacks have one scale** for the whole year, so the month with the most stands out. On a small screen they slide sideways, and each has its number.
- **A record belongs to the year** in which you added it at Discogs. The page says so, as that need not be the year you bought it.
- **An album counts once**, in the year of its first copy, as in [how the collection grew](growth.md). A second pressing is no news.
- **The years when you entered your collection** have no page: the dates then say when you typed, not when you bought. The start is worked out as in [how the collection grew](growth.md).
- **New** is what no album added before that year has: an artist, or a style. "Various" is never a new artist.
- **A tie** is made by playing, not by writing or designing ([D5](../decisions.md#d5)). A record ties two artists when it is the first of your records that does. An album with more than forty players ties nobody, as it would tie everyone.
- **A round number** is 25, 50, 75 or 100. Every ten years as well would be 141 albums in 2027, instead of 33. It goes by the year of the music, not of the pressing, as Discogs often knows no day.
- **The year that is not over** says **so far**.
- **The galaxy** has at least three albums of the year, and is not named when the year before does not say when things came.
- **A part with nothing to tell** is not there. With fewer than five albums, the page only has what came in.
- **What you sold** is not in it, as Discogs does not list it any more. The page says so, as an old year can change by it.
- **No money**: what you spent is not at Discogs, and what it is worth is in [Value](collection-value.md).

## Not included

- **What you played**, as the app does not know that.
- **A picture to share.** The covers are for your own use at home, by the rules of Discogs.
- **Comparing with other collectors.**

## Done when

- [x] Each part shows what the rules above say, checked by a test
- [x] A year in which the collection was entered has no page, checked by a test
- [x] The card on **Home** is there from 1 December until 31 January and not outside it, checked by a test
- [x] A year with a few albums, or none, gives a page that makes sense, checked by a test
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it, and says what the dates mean

## How it could be built {#how}

No new load is needed: the days are in `collection_copies`, and the rest is in the tables that **Figures** and **Connections** use.

| Tried on 1,483 records, as loaded on 29 December 2026 | 2024 | 2025 | 2026 |
| ----------------------------------------------------- | ---- | ---- | ---- |
| Records added | 74 | 53 | 119 |
| Artists that were new | 36 | 33 | 62 |
| Styles that were new | 1 | 6 | 4 |

In 2027, 17 of its albums turn fifty, and 15 turn twenty-five.
