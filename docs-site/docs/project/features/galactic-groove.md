---
icon: lucide/sparkles
---

# Galactic Groove, the name of the explorer

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#509](https://github.com/mark-me/groove-atlas/issues/509) | [Explore from your own records](explorer.md) · [The explorer in the menu](explorer-tab.md) · [The look of the app](look.md) |

## Why

The app is an atlas: you look things up in it. The explorer is something else, a flight past the stars with music, in a look of its own. It is a place by itself and has no name, only what it is: "the explorer".

## What you see

- **Where you leave from**: **Galactic Groove** in large letters, with below it "Where do you leave from?" as now.
- **On your way**: the name in the bar at the top, between the buttons and **Help**. On a phone the bar has no room for it, and it is not there.
- **In the tab of your browser**: "Groove Atlas - Karen Dalton - Galactic Groove".
- **Without stars**: the name above the text that says why there are none.

## Rules

- **Groove Atlas stays the name of the app**, and the button back keeps that name.
- **The name is for the place, "the explorer" for what it is.** The tab in the menu stays **Explorer**, as a guest has to know what is behind it. In sentences, in the guide and in messages it is "the explorer".
- **The buttons stay**: **Fly from here** and **Go on with your journey** say what they do.
- **In the letters of the app**, Righteous, and in cream. It is text and no picture, and does not move.
- **In the bar it is only a name**: no button, and no heading. The heading of a place is its artist.

## Not included

- **Another name for the app**, the repository, the image or an address.
- **A logo of its own.**
- **Older pages**: the changelog and the designs of what was released keep "the explorer".

## How it is built {#how}

- **The name** is `NAME` in `explorer_page.py`, and once in `explorer.js`, which sets the title after a flight.
- **In the bar** it is a block of `explorer/full.html` that only the page of a place fills: on the others it is the heading.

The [developer guide](../../developer/web-app.md) has the rest.
