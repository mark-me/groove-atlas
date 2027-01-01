---
icon: lucide/factory
---

# The pressing plants

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.19.0](../roadmap.md#v0190) | Done | [#391](https://github.com/mark-me/groove-atlas/issues/391) | [Where a record was recorded](studios.md) · [Where your music comes from](places.md) · [What is special about your pressing](pressing.md) · [The year of the music and of the pressing](two-years.md) |

## Why

**Places** shows in which countries your records were pressed. Discogs often knows the factory too, and those tell a story of their own: Haarlem in the seventies and eighties, and the plants of the return of vinyl after 2010.

## What you see

- **The pressing plants**, on **Places**: a line for each of the plants with the most of your records, from the first to the last year, with a dot for each year that is larger with more records. Plants of the same time are near each other.
- **On the page of a record**, who pressed it, with a link to that plant.
- **The page of a plant**: your records from there, by the year of the pressing.

![Twenty plants with a line each through the years, from Phonodisc in the seventies and CBS in Haarlem until 1989 to Optimal Media, with the largest dots, after 2010](../../images/sketches/plants.webp){ loading=lazy }

The picture is a mock-up with a real collection.

## Rules

- **Only "Pressed By"** of Discogs. "Manufactured By" and "Made By" can be a company without a press.
- **The year is that of the pressing**, not of the music. A record without one counts, and has no place in time.
- **Each record counts**, as two pressings of an album can come from two plants.
- **A plant is what Discogs makes it.** "Optimal Media Production" and "Optimal Media GmbH" are two, and "CBS, Haarlem" and "Record Industry" too.
- **CDs count too**, when Discogs says who pressed them.
- **The twenty with the most** are shown, in the order of the year in the middle of their records. A button shows the others.
- **On a small screen** the lines slide sideways, and the names stay in sight.
- **It says what is missing**: for more than half of the records Discogs does not know the plant.
- **Before the next load** it is not there, and **Places** says that the next load brings it.

## Not included

- **Only a list with numbers.** It is there for who does not see the picture; by itself it does not tell the story.
- **The plants on the map**: of the 117, Wikidata has a place for 11.
- **Who cut or mastered it.** The people are under [the sound and the look](makers.md).
- **What a plant is known for.**

## Done when

- [x] The numbers and the years follow the rules above, checked by a test
- [x] The picture has a list with the same numbers, for who does not see it
- [x] With a database from before this load, the page works and says what to do, checked by a test
- [x] The page of a record leads to its plant
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

From the same table as [the studios](studios.md), `release_companies`. The places of the lines and the dots are worked out in `analytics/plants.py`.

| Tried on 1,483 records | |
| ---------------------- | --- |
| With a plant | 678 |
| Plants | 117, of which 44 with three records or more |
| The most | Optimal Media 131, Record Industry 63, GZ Media 61 |
| CBS in Haarlem | 24, from 1972 to 1989 |
