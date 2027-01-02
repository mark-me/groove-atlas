---
icon: lucide/rocket
---

# The explorer in the menu

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#503](https://github.com/mark-me/groove-atlas/issues/503) | [Explore from your own records](explorer.md) · [A page of their own for the galaxies](galaxies-page.md) · [A password for guests](guests.md) |

## Why

The explorer has no place in the menu. You come there with **Fly from here**, and Home only leads to it once a journey has begun. A guest has a journey of their own, so on their first visit Home says nothing of it, and who does not know the app does not find it.

## What you see

Home has the tabs **Home**, **Galaxies** and **Explorer**. The last one opens the explorer:

- **Without a journey** you choose who to leave from, as now at **Leave from somewhere else**.
- **On a journey** you are where you left off.

## Rules

- **The owner and guests** both have the tab. Each goes on with their own journey.
- **The explorer still fills the screen**, without the menu. **Groove Atlas** and ++escape++ lead back to where you came from.
- **Without stars there is no tab**: before the first load that makes them, or when nobody leads to another artist.
- **The other doors stay**: **Fly from here**, and **Go on with your journey** on Home.
- **Looking is no stop**: opening the tab adds nothing to the logbook.

## Not included

- **A card on Home** for who has no journey yet: the tab is enough.
- **A part of its own in the menu**, next to Play and Discover.

## Done when

- [ ] **Explorer** is the last tab of Home, for the owner and for guests, checked by a test
- [ ] Without stars there is no tab, checked by a test
- [ ] Without a journey it opens where you choose who to leave from, and with one where you are, each with their own journey, checked by a test
- [ ] **Groove Atlas** and ++escape++ lead back to the page where you chose the tab
- [ ] The tabs fit a screen of 360 pixels wide, and work with the keyboard
- [ ] The guide says how to get there from the menu, also for guests

## How it could be built {#how}

No new load is needed. Build it after [the page for the galaxies](galaxies-page.md), which gives Home its tabs and has `tabs_of` count them after leaving some out.

- **`navigation.py`**: `Tab("Explorer", "explorer.page")` as the last of the part Home. Its other pages have no menu, so they need no place there. `test_navigation.py` has the explorer under `others`: take `explorer.page` out.
- **`TABS_WITH` in `app.py`** asks whether a table has something. For the stars it is `Stars.are_there`, which is what the page itself goes by.
- **Guests** may open all of it already: `FOR_GUESTS` in `login.py`.
- **The way back** works by itself: `explorer.js` keeps the page you came from.
- **The guide**: "Leaving" in `explorer.md`, and the tabs in `home.md`.
