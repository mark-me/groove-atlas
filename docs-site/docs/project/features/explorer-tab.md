---
icon: lucide/rocket
---

# The explorer in the menu

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#503](https://github.com/mark-me/groove-atlas/issues/503) | [Explore from your own records](explorer.md) · [A page of their own for the galaxies](galaxies-page.md) · [A password for guests](guests.md) |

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

## How it is built {#how}

- **The tab** is in `navigation.py`, and there when `Stars.are_there` says so.
- **The explorer has no tabs itself**: the row is a block of `layout.html` that `explorer/full.html` leaves empty.

The [developer guide](../../developer/web-app.md) has the rest.
