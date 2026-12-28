---
icon: lucide/circle-plus
---

# Not in your collection

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.1.0](../changelog.md#v010) | Released | — | [User guide](../../user/exploring.md#not-in-your-collection) · [D4](../decisions.md#d4) |

## Why

The collection says what you have. What an artist also made, and you do not have, is what you came to discover.

## What you see

A list on the page of an artist, as the [user guide](../../user/exploring.md#not-in-your-collection) describes. Each release opens at Discogs.

## Rules

- **The best known first**: by how many people at Discogs have it.
- **Any version counts** as having an album.
- **Left out**: records the artist only appears on, which are under [Also appears on](also-appears-on.md), and unofficial releases.
- **Singles are in the list**, as Discogs does not say which release is one.
- **"Various"** has no page, so no list either: Discogs does not have it as an artist.
- **As old as the first load** of the artist: a later load does not fetch the list again.

## Not included

Prices, a wish list, and telling albums from singles.
