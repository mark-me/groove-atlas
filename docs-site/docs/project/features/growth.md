---
icon: lucide/sprout
---

# How the collection grew

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Done | [#223](https://github.com/mark-me/groove-atlas/issues/223) | [Your collection as a universe](universe.md) · [Through the years](through-the-years.md) |

## Why

**Figures** says how many records came in each year, not which. So it does not show that someone who began with rock has been buying mostly jazz since.

## What you see

The universe gets a button **Through the years**. It puts a slider below the picture, with a step for each year. The stars you had by then are lit, those that came in that year are coral, and the rest is dim. **Play** goes through the years by itself. Each galaxy has its number of albums, and how many are new.

Above it is what changed the most since the start, such as "“Around Miles Davis & Chet Baker” was 8% of your albums at the start, and 19% of those that came later". A year in which one galaxy got clearly more than in other years says so.

## Rules

- **When an album came** is the day its first record was added at Discogs.
- **The start**: who enters a whole collection does so on a few days, and the dates then say nothing about when a record was bought. A day with twenty or more records is one of those. Everything up to the last of them is **At the start**, as one step.
- **A large purchase later on** is no start: a day like that counts as bought when it is more than a year after the last one, and half of the collection was there already.
- **What changed** compares the start with all that came after it, from five percent points on.
- **A year stands out** when a galaxy got five albums or more, and clearly more than its part of all years after the start. With chance alone that happens once in five collections.
- **With fewer than thirty albums, or less than a year, after the start** there is no button.
- **The galaxies are those of now.** An album is where it is today, as the app does not keep how it was divided before.
- **What you sold** is not in it, as Discogs does not list it any more. The page says so.
- **The year is in the address**, and a list has the numbers of each year and galaxy, with links to the records in [Figures](through-the-years.md).
- **Who asked for less motion** has no **Play**: the slider goes step by step.

## Not included

Months, the price of what was bought, and what the collection was like before a record was sold.

## Open questions

None.

## Done when

- [x] Days on which a collection was entered count as its start, and a large purchase later on does not, checked by a test
- [x] With too little after the start there is nothing to choose, checked by a test
- [x] The numbers agree with those of the universe and of **Figures**
- [x] Who asked for less motion can step through the years without anything moving
- [x] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [x] The guides and the screenshots show it

## How it works {#how}

How it is worked out is in the developer guide: [Web App](../../developer/web-app.md).

| Tried on 1,483 records | |
| ---------------------- | --- |
| With a date | all |
| Added on days with twenty or more | 490 |
| The start | the first five years, with 723 of the 1,383 albums in a galaxy |
| What changed | Two galaxies of jazz went from 15% to 40% together, and two of rock from 35% to 11% |
| Years that stand out | 2 of 6, where chance gives 0.2 |

Comparing a year with the whole collection does not work: after a change like that every year stands out, also with the dates shuffled. That is why `grew_most` takes the years after the start only.
