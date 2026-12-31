---
icon: lucide/list-video
---

# Keep playing

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Planned | [#319](https://github.com/mark-me/groove-atlas/issues/319) | [Watch on a television](television.md) · [Close to it](close-to-it.md) |

## Why

On [the television](television.md) you choose each video by hand. When you listen to a record, the next one could start by itself: first the rest of this record, and then one that is close to it.

## What you see

**Keep playing** below the screen has three positions: **Off**, **This record**, and **And what is close to it**. Next to the set, below it on a phone, is **Up next**: the videos that follow, and with each other record why it is there.

![The television on the page of a record, with the choice to keep playing below the screen and what comes next beside it](../../images/sketches/keep-playing.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Nothing plays before you press Listen**, and **Off** of the television stops it all. Nothing is asked of YouTube before that either.
- **Off** is how it begins, as the television works now. The browser remembers the position you chose.
- **This record** plays its tracks in order from the one you chose, over both sides, each once. A track with more videos plays the first. Loose videos, which belong to no track, only play when no track has one. After the last it stops.
- **And what is close to it** goes on with the eight albums that are the closest to **the first record**, the closest first, each with its tracks. After those it stops, and says so.
- **Close to the first, and not to the last one.** Going each time to what is close to the last one can end far away: from *Dummy* by Portishead, the fifth record was a duet of Julio Iglesias and Willie Nelson.
- **The rules of [Close to it](close-to-it.md)** choose the eight: by other artists, at most two by the same one, and each with its reason. An album without a video is skipped, and the next closest takes its place.
- **You stay on the page.** The television shows which record plays, with a link to it. Opening it stops the player, as any other page does.
- **Next** goes to the next in **Up next**, also when it is of another record. Choosing one there goes straight to it.
- **A video that may not play here**, or is gone, is skipped. After five in a row it stops, and says so.
- **When YouTube no longer tells that a video ended**, nothing starts by itself, and **Next** still works.
- **Without JavaScript** there is no television, and so no choice.

## Not included

- **A page of its own** for an evening, which was the other variant.
- **A list you put together yourself**, and playing in a random order.
- **Music from another source** than the videos at Discogs.

## How it is built {#how}

- **No library of YouTube is needed.** With `enablejsapi=1` and `origin` in its address, the player sends messages to the page once that has sent `{"event": "listening"}`. In them `playerState` 0 is the end, and `onError` a video that does not play.
- **Each video gets a new player**, as **Next** does now. Loading the next one into the same player failed after a video that may not play.
- **It was tried** on 2026-12-31 in Chromium, with a row of short videos: after one press the next began within a second of the end, and two that may not play on another site were skipped, each in about two seconds. Firefox and Safari still have to be tried, as they have their own rules for what plays by itself.
- **These messages are not in the documentation of YouTube**, so they can change. That is why the page has to work without them.
- **Only messages from the player** count: the address of YouTube, and the window of this iframe.
- **`album_close` keeps ten albums** in the place of four, so there are enough with a video. **Close to it** goes on showing four. In the tried collection, 92 percent of the albums have at least five with a video among those ten. A database from before the next load plays the four it has.
- **The videos of another record** are asked of the app when its turn comes near.

## Done when

- [ ] The three positions do what the rules say, checked in a browser with a made-up player
- [ ] The order of the records and their reasons are checked by a test, with one without a video skipped
- [ ] A video that does not play is skipped, and five in a row stop it
- [ ] Without messages from the player, the television works as it did
- [ ] It was tried with real videos in Chromium, Firefox and Safari, or the user guide says where it does not go on by itself
- [ ] It works with the keyboard, and says to a screen reader what plays
- [ ] The user guide describes it
