---
icon: lucide/headphones
---

# A page for an album you miss

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../roadmap.md#v090) | Done | [#151](https://github.com/mark-me/groove-atlas/issues/151) | [Details of the albums you miss](album-details.md) · [Records](records.md) · [The best known you do not have](best-known.md) |

## Why

An album you miss opens at Discogs, and there you leave what the app knows: that you have three records by this artist, and who else on it you know. You also want to hear it before you look for it in a shop.

## What you see

A page in the style of that of a record: the cover, the title, the year, the genres and styles, and how many people have it. Below that:

- **Tracks**, with their length.
- **Videos**, to listen to.
- **You know them from**: the artists of the album, and the people on it who are on your records too, each with a link to their page.

A button opens the album at Discogs.

## Rules

- **It opens from** every place that shows what you miss: **Discover**, the radar, the pages of an artist and a record, and **Worth finding** on the first page.
- **An album without details yet** opens at Discogs, as now. The app never asks Discogs for them while you wait.
- **A video** opens on the site where it is hosted, as on the page of a record.
- **The people** are those that Discogs names with the tracks of the album. That is not filled in for every album, so the page does not say that nobody else is on it. Which roles count follows [D5](../decisions.md#d5).
- **A part without anything** is left out.
- **An album you have by now** leads to your record, whichever version it is ([D4](../decisions.md#d4)).

## Not included

Prices, the versions of an album, and playing a video on the page itself.

## Done when

- [x] An album with details has its page, and one without opens at Discogs
- [x] The artists and people you know are on it, with a link that works
- [x] The address of an album that you have by now leads to your record
- [x] It can be used on a phone and with the keyboard
