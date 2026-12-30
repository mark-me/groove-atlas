---
icon: lucide/tv
---

# Watch on a television

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Done | [#289](https://github.com/mark-me/groove-atlas/issues/289) | [A new page for a record](record-page.md) · [An album you miss](album-you-miss.md) · [The look of the app](look.md) |

## Why

**Listen** opens a video in a new tab. You leave the record you were looking at, and for the next track you have to come back first.

## What you see

The page opens with the turntable, as now. Press **Listen**, and a television from about 1958 takes its place: a walnut case on splayed legs, with an antenna on top. The video plays on its screen, and the tracks stay next to it, with the one that plays marked.

Below the screen are the title of the video and two knobs:

- **Next** goes to the next video of the record, and after the last one to the first. A record with one video does not have it.
- **Off** stops the video and brings the turntable back.

**Listen** at another track changes the channel. The videos that belong to no track play on the television too.

## Rules

- **The turntable stays**: it shows the sides and how long each track is, which a television cannot.
- **Nothing is asked of YouTube before you press Listen.** From then on YouTube knows that you watch, as it does now in the new tab. The player comes from the address of YouTube that keeps no cookies until a video plays.
- **Open it at YouTube** is always below the set, as the owner of a video can forbid that it plays on another site. The player then says so itself.
- **Nothing lies over the player**, and its corners are not cut off: YouTube does not allow it. The rounded edge is around it.
- **Turning the record** while the television is on changes the tracks next to it. The video goes on.
- **One television** on a page, so two videos never play at once.
- **On a wide screen** the set stays in view while you go down a long list of tracks. On a phone it is above the list, and the page moves to it when you press **Listen**.
- **Without a turntable**, for a side with more than 20 tracks or a record with only loose videos, the television comes in the same place and goes away with **Off**.
- **A video that is not at YouTube** opens in a new tab, as now. So does every video without JavaScript, and one you open with Ctrl or the middle button.
- **With the keyboard**: the focus stays on **Listen**, and goes back to it after **Off**, or to the button that turns the record when that track is on the other side.

## Not included

- **The next track by itself** when a video ends. The page would need a script of YouTube for that, which has no fixed version, while every other library [has one](../../developer/checks.md#cdn). It stays with the [ideas](../ideas.md).
- **A choice of televisions**: a set with a loose screen on a neck, one of coral plastic and a plain panel were in the sketch.

## How it is built {#how}

- **The address** is `https://www.youtube-nocookie.com/embed/<id>?autoplay=1`, with the `id` from the `v` of the link that Discogs gives. In a collection with 11,082 videos every link has that form.
- **YouTube refuses a player that does not say which site it is on** (error 153). So the iframe has `referrerpolicy="strict-origin-when-cross-origin"`, and the app may never send a `Referrer-Policy` of `no-referrer`.
- **An iframe that moves in the page starts again.** The set therefore has a place of its own, outside the sides of the record, and turning only changes the list.
- **The size**: YouTube asks for at least 200 by 200 pixels and advises 480 by 270. The knobs are below the screen, not next to it, to keep it that wide.
- **The links stay links**; `static/record.js` takes over the click. It needs no key and no account.

| What | Value |
| ---- | ----- |
| Case | walnut, `#8A5230` to `#6B3B20`, with the corners of a panel |
| Edge of the screen | `#0B0D0E` with a line of `#A99C7C` |
| Front with the knobs | `#EFE6D0`, text `#06191C` |
| Knobs | **Next** `#3FA9B5`, **Off** `#FF7A59`, 44 pixels |

## Done when

- [x] A video plays on the page of a record and of an album you miss
- [ ] It plays on the server of the owner as well, with the address used there
- [x] The page asks nothing of YouTube before **Listen** is pressed, checked by a test
- [x] A video that may not play elsewhere leaves a way to open it at YouTube
- [x] Turning the record while a video plays does not start it again
- [x] The knobs work with the keyboard, and the focus is on **Listen** again after **Off**
- [x] Without scripts **Listen** opens the video at YouTube, as it does now
- [x] The set fits on a screen of 360 pixels wide, with a player of at least 200 pixels high
- [x] The user guide says how it works, and what YouTube gets to know
