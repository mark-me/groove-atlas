---
icon: lucide/orbit
---

# A page of their own for the galaxies

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#500](https://github.com/mark-me/groove-atlas/issues/500) | [A universe with an overview](universe.md) · [Explore from your own records](explorer.md) |

## Why

The galaxies fill the first page. What they alone show is which worlds your collection is made of, how those grew, and which album ties two of them. That is something to look at now and then, and not each time you open the app. What is new, your journey and the cards are below it, out of sight.

What else the picture does has a place elsewhere: the search, what is close to an album on the page of a record, and what you miss in Discover. And where your records lead is now [the explorer](explorer.md).

## What you see

- **Home** has the search, your journey or your trip when you are on one, **Just in**, **Did you know?**, **Where to today?** and the record you may have forgotten. In that order, as now.
- **Galaxies** is a second tab next to Home, with all that the picture has now: opening a galaxy, lighting up an artist, what you miss, **Through the years** and the list.

## Rules

- **Nothing of the galaxies goes away**, and the load still makes them. The year in records, the career of an artist and the forgotten record use them too.
- **Old addresses lead on**: what someone kept of a galaxy, an album, an artist or a year on the first page opens on the new one.
- **Without galaxies**, before the first load with them, there is no tab, and Home says that the next load makes them.
- **The name** is Galaxies. "The universe" is from now on that of the explorer.
- **Searching on Home** takes the place of the rest of the page, as now, and emptying the field brings it back.
- **Guests** have the page too.

## Not included

- **A small picture of the galaxies on Home**: the tab is enough.
- **A card for the explorer on Home**. **Go on with your journey** stays as it is.
- **The galaxies in the sky of the explorer**. First see whether you miss them there.

## How it is built {#how}

- **The page** is `/galaxies`, with `galaxies_page` in `analytics/home.py`. An address of Home that has something of the galaxies leads there.
- **The tab** is there when `Universe.are_there` says so. `tabs_of` counts the tabs after leaving some out, so one alone is not shown.
- **The guide** has the page `galaxies.md`, and the headings of before are still in `home.md`, for who has an old link.

The [developer guide](../../developer/web-app.md) has the rest.
