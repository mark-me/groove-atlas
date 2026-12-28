---
icon: lucide/chart-scatter
---

# The work of an artist at a glance

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.5.0](../roadmap.md#v050) | Done | [#99](https://github.com/mark-me/groove-atlas/issues/99) | [User guide](../../user/exploring.md#works) · [Not in your collection](not-in-your-collection.md) · [A new page for an artist](artist-page.md) · [Refresh the releases of an artist](refresh-artists.md) · [D4](../decisions.md#d4) · [What the pictures share](index.md#pictures) |

## Why

**Not in your collection** says what you miss, one release after the other. It did not show which period you skipped, or that the one you miss is the one everybody has.

## What you see

On the page of an artist, all their releases from left to right in time, and higher when more people at Discogs have them. Those you have are filled, those you miss are open. The best known have their title. Choosing one opens it: your record in the app, another at Discogs.

## Rules

- **The same releases** as **Not in your collection**, together with those you have: any version counts as having an album ([D4](../decisions.md#d4)).
- **The height** goes in steps of ten times as many people, or one famous album would press the others together.
- **A release without a year** is not in the picture. The page says how many there are, and the list has them.
- **A list from before** the app kept how many people have a release shows all of them at one height, and says so, until it has been [refreshed](refresh-artists.md).
- **Titles** are only there for the best known, where they fit. Pointing at a release, or reaching it with the keyboard, says what it is below the picture. With a finger, the first tap says it and the second opens it.
- **No circle is on another.** Much from one year makes that year wider. On a small screen, or with a lot of releases, the picture moves sideways without the page doing so.
- **With the keyboard** the picture is one stop, and the arrows go through the releases in time.
- **With fewer than three releases** there is only the list.

## Not included

The records an artist only appears on, and telling albums from singles.

## Done when

- [x] The picture and the list hold the same releases, checked by a test
- [x] An artist with three releases and one with five hundred can both be read, also on a phone
