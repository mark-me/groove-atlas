---
icon: lucide/message-circle-question-mark
---

# Help on the page itself

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../roadmap.md#v0130) | Planned | [#295](https://github.com/mark-me/groove-atlas/issues/295) | [The user guide in the app](help.md) · [A guide that follows the app](guide-that-follows.md) |

## Why

**Help** in the menu opens the guide at the screen you are on, in another tab. What you wonder about is mostly one part of that screen: what a ring means, why an album is close to this one, what counts as rare. You then leave the page, and have to find the right lines yourself.

## What you see

A small **?** next to the heading of a part that needs explaining. Choose it, and a panel opens on the page with what the guide says about that part, and nothing else. What you were looking at stays as it was.

Below the text, **Read on in the guide** opens the guide at that place, in the tab that **Help** uses. The cross, Escape or a click next to the panel closes it.

| Page | Parts with a **?** |
| ---- | ------------------ |
| Home | The universe, an open galaxy, what you miss, through the years |
| Artists, Records | The tuner |
| An artist | Everything they made, around the artist, also appears on |
| A record | Who plays on it, close to it, sounds like it |
| Years, Value, Rare and wanted | Each picture |
| Discover | Worth finding today, the radar |
| Connections | The rings of the network, find the way, the tape of People, a scene, the map of styles, through the galaxies |

## Rules

- **The text is that of the user guide**, and is written once. When it reads badly in a panel, the guide is what changes.
- **A part is a heading of the guide or one point of a list.** Of a heading it is the text up to the next heading, of a point only that point.
- **At most about 150 words.** A longer part gets a shorter point of its own in the guide to open, and the rest is behind **Read on in the guide**.
- **Without the pictures of the guide**: they show the page that you are already on.
- **A link in the text** opens in the tab of the guide too, so the page stays.
- **One panel at a time.** Another **?** replaces what is in it.
- **On a phone** the panel comes from the bottom, at most half the screen high, and scrolls by itself.
- **With the keyboard and a screen reader**: the **?** says what it is about, such as "Help about Close to it". The focus goes to the panel, and back to the **?** when it closes.
- **The ? is a link to the guide** that the panel takes over. So without scripts, or when the text cannot be fetched, it opens the guide at the right place.
- **Run from source** the app has no built help, and the **?** opens the guide on the web, as **Help** does.
- **Help in the menu stays** as it is, for the whole screen.

## Not included

- **A ? everywhere**: a list of records or a search field explains itself, and a page full of question marks does not.
- **A tour** that shows the app step by step at the first visit.
- **A search** in the help on the page. The guide has one.

## How it is built {#how}

- **The panel fetches the page of the guide** from `/help/`, which the image has already, takes out the part and shows it. It needs no other build and nothing from outside.
- **A point of a list gets an address** in the guide by an id on its first words: `**Close to it**{ #close }`. Tried with the build of the help: the id is in the page, without a warning.
- **The links and pictures in the guide are relative** to its own page, so the links get their full address before they are shown.
- **The places are together** in `navigation.py`, next to `GUIDE`, so a test can compare all of them with the guide.

## Done when

- [ ] Every part in the table has a **?** that opens its own text of the guide
- [ ] A test fails when a part leads to a heading or a point that is not in the guide, or to more than 150 words
- [ ] The panel works with the keyboard, says what it is to a screen reader, and gives the focus back
- [ ] It works on a screen of 360 pixels wide
- [ ] It works without internet, and without scripts the **?** opens the guide at the right place
- [ ] The user guide says that the **?** is there
