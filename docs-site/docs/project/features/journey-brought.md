---
icon: lucide/package-open
---

# What a journey brought

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#499](https://github.com/mark-me/groove-atlas/issues/499) | [The road travelled](road-travelled.md) · [In the shop](in-the-shop.md) · [Explore from your own records](explorer.md) |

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

## How it is built {#how}

- **`Road.brought`** in `analytics/road.py` gives the albums of the stops that you do not have. Nothing new is kept.
- **On the road** both lists are in the answer, and `road.js` shows one of them.
- **The question before a new log** is a window, filled from `/explore/brought` each time it opens, so the number is right after **Look for it**. Without a sky it shows the list itself.

The [developer guide](../../developer/web-app.md) has the rest.
