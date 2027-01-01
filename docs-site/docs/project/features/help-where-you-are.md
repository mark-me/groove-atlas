---
icon: lucide/life-buoy
---

# Help that knows where you are

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.26.0](../roadmap.md#v0260) | Planned | [#473](https://github.com/mark-me/groove-atlas/issues/473) | [Help on the page itself](help-on-the-page.md) · [When there is nothing to show](nothing-to-show.md) · [A guide that follows the app](guide-that-follows.md) · [Explore from your own records](explorer.md) · [New after an update, without a load](new-without-a-load.md) |

## Why

[Help on the page itself](help-on-the-page.md) gave many parts of a page a **?**. Three things are still missing:

- **Help** itself opens the guide in another tab, so you leave what you were doing. In the explorer that is a journey with music.
- **The explorer and the settings** came later or were left out, and have no **?** at all.
- **What is not there says nothing.** After the update to v0.22.0 there was no **Fly from here** anywhere, and no word about why.

## What you see

**Help**, in the menu and in the explorer, opens the panel on the page you are on. It has up to three parts:

1. **What this screen is for**: how the guide begins about it, a few sentences.
2. **On this page**: the parts that have a **?**, each by its name. Choose one to read about it in the same panel. **Back** leads to the list.
3. **Not on this page**: what you could expect here and is not there, with the reason, such as "**Fly from here**: nobody on these records is on an album by someone else, as far as Discogs says."

Below it is **Read on in the guide**, as in the panel of a **?**.

For the page of a record it reads like this:

> **A record's page**
>
> It opens with the cover, the artists, the year, the format and the label, since when you have it, and how many people have it. …
>
> **On this page:** Your pressing · Who plays on it · Keep playing · Close to it
>
> **Not on this page**
>
> - **Listen**: Discogs has no video with this record.
> - **Where it was recorded**: Discogs names no studio for it.
>
> Read on in the guide

## Rules for Help

- **The words are those of the guide**, and are written once. Only the reasons of **Not on this page** are of the app, as they depend on your collection.
- **What a screen is for** is its text in the guide up to the first list, table or heading. At least 10 words and at most 150.
- **The list is of what is on the page now**, in its order. A part that is not shown is not in it, and one that is there twice is in it once.
- **A part of the three that is empty** is left out, with its heading.
- **One panel**: that of the **?**. Choosing a **?** while it is open puts that text in it. **Back** is there only for who came from the list.
- **Choosing Help again** closes it. So do the cross, Escape and a click next to it, and the focus goes back to **Help**.
- **The guide in another tab is one step away**: **Read on in the guide**, or **Help** with Ctrl, Shift or the middle button.
- **When it cannot be shown**, without scripts or without a built guide, **Help** opens the guide, as now.
- **On a phone** the menu closes when the panel opens, as the panel comes from the bottom.

## Where a ? comes {#where}

| Screen | Parts |
| ------ | ----- |
| The explorer | The sky (next to **See it all**), What you hear, Where to?, Set a course, Logbook |
| Settings, **Loading** | Let a load start by itself, What Wikidata knows, Get a message, Backups |
| Settings, **Discogs** | Choose the currency |
| The window **Add to a set** | Add to a set |
| An album you miss | You know them from |

- **No ? where the screen has one purpose**: a studio, a pressing plant, your year in records, the list for at the turntable, the password. There **Help** says what it is.
- **In the explorer nothing stops.** The music goes on, the place stays, and nothing is added to the logbook.
- **The panel never lies over the video** of the explorer, as YouTube does not allow that. When there is no room next to it, it is below it.
- **Keys of the explorer** (++1++ to ++5++ and ++o++) do nothing while the focus is in the panel. Escape closes the panel, and only the next one leads back to the app.
- **On a phone** the panel lies over the sheet that is open, and that sheet is there again when it closes.

## What is not on the page {#missing}

Only these. They are buttons and parts that someone looks for because they were on another page, or because the guide or a changelog names them.

| On the page of | What | When | What it says |
| -------------- | ---- | ---- | ------------ |
| An artist, a record | **Fly from here** | There are no stars yet | "The stars of the explorer are not there yet. The next load puts them in their place." |
| | | They are being worked out | "The stars of the explorer are being worked out. They are there in about a minute." |
| | | No way leads on | "Nobody on these records is on an album by someone else, as far as Discogs says." |
| An artist, a person | **Connections** | No tie in the network | "Nothing that Discogs knows ties them to another artist of yours." |
| An artist | **Where they come from** | Wikidata is off | "The app asks that of Wikidata, when you turn it on in the settings." |
| | | It is on, and the place is not known | "Wikidata does not say it, or was not asked yet. A load asks." |
| A record, an album you miss | **Listen** | No videos | "Discogs has no video with this record." |
| A record | **Who plays on it** | Discogs names people | "Nobody who is named on it is on another record of yours." |
| | | Discogs names nobody | "Discogs does not say who plays on it." |
| | **Where it was recorded** | No studio | "Discogs names no studio for it." |
| | **Close to it** | No album is close | "No other album of yours has enough in common with it." |

- **A reason must be true of this page**, and not a guess. When there can be two, such as no stars or no way, the app looks which it is.
- **No data at all is another reason than none for this one.** When a load has not fetched or worked out something yet, it says so: "This comes with the next load."
- **At most five**, in the order of the page.
- **Only in the panel.** The page itself stays as quiet as it is.
- **Where a setting would change it**, the sentence has a link to it.
- **An empty page** keeps [its own sentence and button](nothing-to-show.md).

## What the guide needs {#guide}

Nearly every screen has a beginning that fits already, between 15 and 114 words. These need one, or a shorter one:

- **Artists**, **Value**, **Rare and wanted** and the tab **Discogs** of the settings begin with a list or a heading. Each needs one or two sentences before it.
- **The list for at the turntable** leads to **Your sets** now. It gets the point about it, or a heading of its own.
- **For the new ?**: the texts about the sky, the sound, the schedule, Wikidata, the message and the backups are over the 150 words, or close to it. Each gets a shorter point to open with, and what it leads to stays.

## Not included

- **A tour** at the first visit, and help that opens by itself.
- **A search** in the panel. The guide has one.
- **Help about messages of an error.** Those say what to do themselves.
- **A reason for everything that is not there.** The table has all of them: a list of ten things you do not have is no help.

## Done when

- [ ] **Help** opens the panel on every screen with a text of 10 to 150 words from the guide, checked by a test that goes through all of `GUIDE`
- [ ] Every page with a menu or a **Help** button is in `GUIDE`, so a new screen without help fails a test
- [ ] The panel lists the parts of the page that have a **?**, in the order of the page, and choosing one shows its text with a way back, checked in a browser
- [ ] The explorer and the settings have a **?** at the parts in the table, checked by a test
- [ ] In the explorer the music plays on, the video stays free, and Escape closes the panel only, checked in a browser
- [ ] Each reason of **Not on this page** comes only when it is true, and none when the part is there, checked by a test for each
- [ ] Without scripts, without the built guide and with a modifier key **Help** opens the guide as now, checked by a test
- [ ] It can be done with the keyboard and a screen reader, and fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

It can go in three steps, each of use by itself: **Help** in the panel, then the **?** that are missing, then what is not on the page.

- **`help.js` has nearly all of it.** `fill` takes a part out of the guide. For a screen it stops at the first `UL`, `OL`, `TABLE`, `DETAILS` or admonition too, and begins at the `H1` for an address without a place, such as `home/`.
- **Help gets its own mark**, such as `data-help-screen` with the name of the screen, next to the address that `guide()` gives now. `GUIDE` has no names, so add them there, or take the heading from the guide without its sign at the end.
- **On this page** comes from the page itself: all visible `[data-help]` outside the panel, once by their address. So nobody has to keep a second list.
- **Not on this page** is a `<template id="help-missing">` in the page, with the sentences. `help.js` copies what is in it. Without scripts nobody sees it. In the explorer it is not needed.
- **The reasons** belong in one place, such as `app_explorer/missing_parts.py`, as functions that get what the page knows already (`can_fly`, `has_connections`, `people`, `studios`) and ask only for the rest. `missing.py` is about albums, so not there.
- **Who plays on it** goes by `People.with_others`: those who are on another record too. So an empty list does not mean that Discogs names nobody. Look at the credits for that.
- **Fly from here**: `Stars.table_exists("star")` tells whether there are stars, and `of_record` or `of_artists` whether a way leads on. That it is being worked out comes from [#470](https://github.com/mark-me/groove-atlas/issues/470). Until that is built, leave that line out.
- **The panel is a popover**, so it is above all else and the focus of the page is kept. In the explorer the page part is replaced at each step: when the **?** is gone by the time the panel closes, the focus goes to the name of the star.
- **Escape** is caught by `help.js` before `explorer.js` sees it. The other keys of the explorer have to look at the focus.
- **The video** has its height in `--below-video` on a phone. On a wide screen put the panel on the side where the video is not.
- **`test_help_panel.py`** checks the words of each **?**. Let the same go through `GUIDE`, and through the routes of the app that render a page, with a short list of those that need none, such as the login.
