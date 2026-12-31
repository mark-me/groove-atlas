---
icon: lucide/layers
---

# One cover for an album

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Done | [#271](https://github.com/mark-me/groove-atlas/issues/271) | [Any version of an album counts](../decisions.md#d4) · [Your collection as a universe](universe.md) · [The year of the music and of the pressing](two-years.md) |

## Why

Who has an album on LP and on CD sees it twice in every row of covers, with the same name below it. In a collection of 1,483 records there are 1,412 albums; of 68 of those there are two or three pressings, nearly always in other formats. The universe has one star for such an album, and the rest of the app does not follow.

## What you see

- **One cover**, with the edge of a second one behind it, and **2 pressings** below the name.
- **On the page of the record** your pressings are next to each other, such as **Vinyl 1994** and **CD 2010**. Choose one to see that one: its label, its tracks, who is on it and since when you have it.

## Rules

- **The same album** is what has the same master release at Discogs ([D4](../decisions.md#d4)). A single and the album it is from are two.
- **The cover is that of the pressing you added first**, as in the universe. It opens the page of that one.
- **Where you have an album**, it is there once: **Records**, the search, the page of an artist or a person, scenes, styles, and close to it.
- **Where it is about the thing itself** each pressing stays apart: **Value**, **Rare and wanted**, **When you added them**, and **Your pressings** in **Years**.
- **A genre or a style of one pressing** counts for the album, so a station has it when one of them fits.
- **Who is on one pressing** counts for the album. Someone is on several records of others when those are several albums: two pressings are not two any more.
- **A count says what it counts**: albums where they are there once, and records where each is apart.
- **Two copies of the same pressing** are one there, with **2 copies**.
- **Each pressing keeps its address**, so a bookmark works.
- **A name for a pressing** is its format and its year. Two with the same get what differs too: their label, or their catalogue number.

## Not included

Choosing which pressing gives the cover, putting two albums together that Discogs keeps apart, and comparing the sound of pressings.

## Done when

- [x] An album with two pressings is once in each place above, checked by a test for each
- [x] From the page of one pressing one gets to the others, also with the keyboard and without scripts
- [x] The value and the number of records stay the same, checked by a test
- [x] The guide says when an album is there once and when each pressing is
