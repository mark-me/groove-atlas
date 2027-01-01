---
icon: lucide/orbit
---

# A page of their own for the galaxies

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#500](https://github.com/mark-me/groove-atlas/issues/500) | [A universe with an overview](universe.md) · [Explore from your own records](explorer.md) |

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

## Done when

- [ ] Home has no galaxies, and everything else is there in the same order, checked by a test
- [ ] **Galaxies** has all that the picture on Home did, with and without JavaScript, checked by a test
- [ ] An old address with `galaxy`, `album`, `artist`, `missed` or `until` leads to the same view on the new page, checked by a test
- [ ] Without galaxies there is no tab and Home says why, checked by a test
- [ ] The links of the year in records and of a career go to the new page, checked by a test
- [ ] Guests can open it, and nobody gets in without a login, checked by a test
- [ ] Home opens faster than before, measured after a start of the app
- [ ] The guide has a page for it, old links into the guide still work, and the screenshots are new

## How it could be built {#how}

No new load is needed.

- **The route** `/galaxies` takes `galaxy`, `album`, `artist`, `missed` and `until` from `home`. With one of those `home` leads there with a redirect, with the same query. `q`, `kind`, `another` and `find` stay at Home.
- **`first_page` in `analytics/home.py`** keeps the cards, and the picture with `look` goes into a function of its own. `needs_load` is for both.
- **The templates**: `#about-universe` and the include of `universe.html` move from `home.html`. Addresses that begin with `/?` are in `universe.html`, `home.html`, `universe.js` and `look.py`, and `url_for('home', galaxy=…)` in `year_in_records.html` and `people/career.html`. Look for both.
- **The styles**: `#found:not(:empty) ~ #universe` in `style.css` hides the picture during a search. The rest of `.first` is for the search and the picture together.
- **The menu**: a second `Tab` in the part Home of `navigation.py`, and `galaxies` in `TABS_WITH` of `app.py`. `tabs_of` looks at how many tabs a part has before it leaves some out, so without galaxies Home would show one tab alone: count after.
- **For guests** the page has to be on the list of what they may open, as everything that is not is closed.
- **The guide**: the part on the universe in `home.md` becomes a page `galaxies.md`. `GUIDE` and the texts behind a **?** in `navigation.py` point to it. Keep the headings of `home.md` that other pages link to, or change those links.
