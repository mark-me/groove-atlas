---
icon: lucide/waypoints
---

# Where Connections begins

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Done | [#264](https://github.com/mark-me/groove-atlas/issues/264) | [The network around one artist](network-page.md) · [User guide](../../user/connections.md#connections) |

## Why

**Connections** opens with the artist of yours who has the most ties. Only the guide says so. On the page it is a name out of nowhere, and what else to start from is an empty search field.

## What you see

Above the picture is why it opens with this one: the name, and **the best connected artist in your collection**. Below the search are other ways in:

- **Also well connected**: the next five artists of yours with the most ties, on a phone three.
- **Another one**: an artist of yours at random.
- **Back to …**: who was in the middle when you last left the page.

## Rules

- **The reason is there only when the app chose.** Who chose an artist, or came from the page of one, knows why.
- **The start is the same each time**, until a load changes who has the most ties. It is not random, as that would explain even less.
- **The kinds of tie that are on** do not change the start, but stay on when you choose another way in.
- **Another one** is an artist with a record of yours and three ties or more, and never the one in the middle.
- **Back to …** is kept in the browser, so it is not there on another device. It is left out when that artist is in the middle already, or is not in the network any more.
- **The ways in are only at the start.** Once you walk through the network, they make room for it.
- **In a small network** the ways in that lead nowhere are not there.

## Not included

A picture of the whole network at once: [the page opened with that before](network-page.md), and it was hundreds of dots without a name. A start that follows what you did last.

## Done when

- [x] The page says why it opens on an artist, and only then, checked by a test
- [x] Every way in leads to an artist with ties, checked by a test
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The guide says what the ways in are
