---
icon: lucide/refresh-cw
---

# Refresh the releases of an artist

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.4.0](../changelog.md#v040) | Released | [#41](https://github.com/mark-me/groove-atlas/issues/41) | [User guide](../../user/connect-discogs.md#refresh) · [Loading a collection](loading.md) · [Not in your collection](not-in-your-collection.md) |

## Why

The list of what an artist made is as old as the first load of that artist. A new album never shows up.

## What you see

Nothing new to press. Each load also fetches again the lists that are the oldest, so **Not in your collection** stays up to date. The page of an artist says from when its list is, and the [loading page](loading-page.md) shows it as a step of its own.

## Rules

- **A part at a time**: the oldest lists first, up to 50 per load, so a later load does not take hours again.
- **The old list stays** until the new one is there as a whole, also when Discogs cannot give it or the load stops.
- **After a stop**, the load does not fetch again what it had refreshed already ([D6](../decisions.md#d6)).
- **An artist without releases** has a date too, or it would be asked for in every load.
- **What a load fetched for the first time** it does not refresh as well.
- **When Discogs fails to give a list**, the next load asks for it first. When it says that it does not have it, the artist waits for its turn again.
- **When Discogs does not answer any more** during this step, the load finishes without the rest. The new records do not wait for it.
- **Only artists in the collection**: not "Various", and not one whose last record is gone.

## Not included

Refreshing the profile, the pictures and the members, and a button to refresh one artist.

## Done when

- [x] A new release at Discogs shows up after the list is refreshed
- [x] A test stops a load while it refreshes, and nothing is lost or there twice
- [x] The page of an artist says from when its list is
