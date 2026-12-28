---
icon: lucide/refresh-cw
---

# Refresh the releases of an artist

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.4.0](../roadmap.md#v040) | Planned | [#41](https://github.com/mark-me/groove-atlas/issues/41) | [Loading a collection](loading.md) · [Not in your collection](not-in-your-collection.md) |

## Why

The list of what an artist made is as old as the first load of that artist. A new album never shows up.

## What you see

Nothing new to press. Each load also fetches again the lists that are the oldest, so **Not in your collection** stays up to date. The page of an artist says from when its list is.

## Rules

- **A part at a time**: the oldest lists first, up to a fixed number per load, so a later load does not take hours again.
- **The old list stays** until the new one is there as a whole, also when Discogs cannot give it or the load stops.
- **After a stop**, the load does not fetch again what it had refreshed already ([D6](../decisions.md#d6)).
- **An artist without releases** has a date too, or it would be asked for in every load.

## Not included

Refreshing the profile, the pictures and the members, and a button to refresh one artist.

## Open questions

- How many lists per load? With 50, and a load each week, 1,100 artists are done in about five months.

## Done when

- [ ] A new release at Discogs shows up after the list is refreshed
- [ ] A test stops a load while it refreshes, and nothing is lost or there twice
- [ ] The page of an artist says from when its list is
