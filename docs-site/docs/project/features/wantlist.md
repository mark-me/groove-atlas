---
icon: lucide/bookmark
---

# Your wantlist in Discover

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../roadmap.md#v090) | Done | [#153](https://github.com/mark-me/groove-atlas/issues/153) | [The best known you do not have](best-known.md) · [Discover as a radar](discover-radar.md) · [D2](../decisions.md#d2) · [D4](../decisions.md#d4) |

## Why

What you are looking for is on your wantlist at Discogs. The app does not know that, so **Discover** shows it as if you had never thought of it.

## What you see

A mark on each release you miss that is on your wantlist. In **Discover** you choose between everything, only what is on your wantlist, and only what is not.

## Rules

- **Each load reads the wantlist**, as it is at that moment.
- **The app only reads it** ([D2](../decisions.md#d2)). To put something on it or take it off, you go to Discogs.
- **Any version counts**: with one pressing of an album on your wantlist, the album has the mark ([D4](../decisions.md#d4)).
- **The mark** is in the list and in the radar of **Discover**, on the page of an artist, and on [that of an album](album-you-miss.md). It is never a colour alone: in the radar it is a square.
- **The choice goes with the others**: the decade, the genre and more than three per artist.
- **What is on your wantlist and not among what your artists released** is not in **Discover**, which is about your artists. The page says how many those are.
- **Without a wantlist** the choice is not there.
- **When Discogs does not give the wantlist**, the load goes on and the app keeps the one it had.

## Not included

A page for the whole wantlist, prices, and a message when one is for sale.

## Done when

- [x] A load reads the wantlist, and goes on without it, checked by a test
- [x] The mark is on every version of an album, in the list, the radar and the page of an artist
- [x] The choice works together with the others
- [x] It can be read without seeing the colours
