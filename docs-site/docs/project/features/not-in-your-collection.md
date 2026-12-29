---
icon: lucide/circle-plus
---

# Not in your collection

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.1.0](../changelog.md#v010) | Released | — | [User guide](../../user/collection.md#work) · [D4](../decisions.md#d4) |

## Why

The collection says what you have. What an artist also made, and you do not have, is what you came to discover.

## What you see

A list on the page of an artist, as the [user guide](../../user/collection.md#work) describes. Each release opens at Discogs.

## Rules

- **The best known first**: by how many people at Discogs have it.
- **Any version counts** as having an album.
- **Left out**: records the artist only appears on, which are under [Also appears on](also-appears-on.md), and unofficial releases.
- **Singles are in the list**, as Discogs does not say which release is one.
- **"Various"** has no page, so no list either: Discogs does not have it as an artist.
- **As old as the page says**: each load [refreshes](refresh-artists.md) the lists that are the oldest.

Since v0.8.0 these releases are among [everything an artist made](artist-work.md), instead of in a list of their own.

## Not included

Prices, a wish list, and telling albums from singles.
