---
icon: lucide/package-open
---

# What a journey brought

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#499](https://github.com/mark-me/groove-atlas/issues/499) | [The road travelled](road-travelled.md) · [In the shop](in-the-shop.md) · [Explore from your own records](explorer.md) |

## Why

On a journey you come by albums that you do not have. Which ones those were is spread over the logbook, and **Begin a new log** throws them away.

## What you see

[The road travelled](road-travelled.md) has two buttons above the list: **Stops**, and **New to you** with how many there are. The second shows the albums you landed on and do not have, each with its cover, the artist, the year, the number of the stop and **Look for it**.

**Begin a new log** tells what goes with it:

> Begin a new log? The stops of this journey go. You found 12 albums that are not on your list, and those go too.

With **Show them** you see them first.

## Rules

- **An album counts** when it is the album of a stop, and you do not have it. Each is there once, the last one first.
- **One album for each time you were at a star**, as the logbook keeps it: the last one you looked at there.
- **What you bought since** is not in it any more after the next load.
- **On your list already** shows with the button, as everywhere. In the question of **Begin a new log** those do not count.
- **Nothing of theirs yet** stands with an album by an artist of whom you have nothing.
- **Without any** the buttons are not there, and **Begin a new log** asks what it asks now.
- **Guests** see what their own journey brought, without **Look for it**, which is not theirs.
- **Choosing an album** goes to that stop on the map, as choosing it in the list does.

## Not included

- **Old journeys**: a log that you begin anew is gone. What you look for stays on [your list](in-the-shop.md).
- **All albums you passed**: the logbook does not keep them, and a list of everything is no harvest.
- **A page of its own** or something to share. First see whether it is used.

## Done when

- [ ] **New to you** has each album of the logbook that you do not have once, the last one first, checked by a test
- [ ] An album you have is not in it, and one that is no longer among the stars does no harm, checked by a test
- [ ] **Begin a new log** says how many are not on your list, and shows them when asked, checked by a test
- [ ] Guests see theirs, without the button, checked by a test
- [ ] With the keyboard and a screen reader you can change between the two lists, and it fits 360 pixels wide
- [ ] The guide has it, with a blurred screenshot

## How it could be built {#how}

No new load is needed, and nothing new is kept.

- **`Road.brought(stops)`**, next to `of_journey`: the albums of the stops in `star_album` that are not `is_own`, with the name of the star, and `is_kept` from `shopping_keys`. `road.html` shows them with `look_for_it` of `macro_cards.html`.
- **Both lists are in the answer**, and `road.js` shows one of them. `hidden.js`, which listens to the button, is on the page already.
- **The number for the question** goes with the page, next to `data-begin`. `beginAgain` in `explorer.js` is a `confirm` now, which has no third button: use the kind of window of `#course`. It is asked from the logbook and from the road, so count again after **Look for it**.
- **Without a sky** there is no road: there **Show them** opens the same list in the window.
