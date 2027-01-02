---
icon: lucide/sparkles
---

# Galactic Groove, the name of the explorer

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#509](https://github.com/mark-me/groove-atlas/issues/509) | [Explore from your own records](explorer.md) · [The explorer in the menu](explorer-tab.md) · [The look of the app](look.md) |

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

## Done when

- [ ] The page where you choose who to leave from has **Galactic Groove** above its question, for the owner and for guests, checked by a test
- [ ] The name is in the bar on a wide screen, and the bar still fits at 360 pixels wide
- [ ] The title of each page of the explorer ends with the name, also after a flight, checked by a test
- [ ] The page without stars has the name, checked by a test
- [ ] The tab is still called **Explorer**, and every address is as it was, checked by a test
- [ ] The guide says at once that Galactic Groove is the explorer, and its old links still work

## How it could be built {#how}

No new load is needed.

- **`explorer/begin.html`**: the name becomes the `h1`, and the question an `h2` that labels the section. `none.html` has "The explorer" as its `h1`.
- **`explorer/full.html`** has the bar. Hide the name there on the page to leave from, where it is large already, and below the width at which the panel becomes a sheet.
- **The title** is in `explorer_page.py` three times, and once in `explorer.js`, which sets it after a flight.
- **The guide**: `explorer.md` gets the title "Galactic Groove, the Explorer". The file keeps its name and its anchors. Name it once in `index.md` and `exploring.md` too.
- **The README and the screenshots** of the explorer show the bar, so make those again together with the others of this release.
