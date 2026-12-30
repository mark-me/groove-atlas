---
icon: lucide/map
---

# A map of styles

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Done | [#221](https://github.com/mark-me/groove-atlas/issues/221) | [Close to it](close-to-it.md) · [Connections along albums](along-albums.md) · [A collection to wander through](collection-pages.md) |

## Why

A record has two or three styles at Discogs, and there are some two hundred names. The tuner lists them, and nothing says that Hard Bop is next to Soul-Jazz, or what takes you from one to the other in your own collection.

## What you see

**Connections** gets a tab **Styles**: a map with the name of each style and a dot, larger with more of your albums. Styles that belong together are close to each other, with a line between the closest.

Choosing a style lights it up with its family, and dims the rest. Below the map is then, for each of them, how many albums have both, with their covers, and which artists have albums of either. Two buttons open the station of the style, in **Artists** and in **Records**.

## Rules

- **On the map** is a style that is on three or more of your albums. The page says how many are not.
- **How close two styles are** is what [Close to it](close-to-it.md) works out: often together on an album, or with the same artist.
- **A line** goes from each style to the three it is the closest to. One without family stands apart, below the others.
- **An album counts once**, whichever pressings you have ([D4](../decisions.md#d4)).
- **After a load** a style is where it was, and a new one comes next to its family. So you can learn your way around. When most styles are new, as after a small first collection, it is drawn anew.
- **The colours** are those of [the pictures](index.md#pictures): yellow for what you have, coral for what is chosen. A style has no colour of its own.
- **The chosen style** is in the address.
- **As a list** below the map is every style with its family. On a phone the map can be moved sideways.
- **With fewer than four styles** on the map there is no tab.

## Not included

Styles that you have no album of, a map of all music, and genres: a style belongs to several.

## Open questions

None.

## Done when

- [x] Two styles that share more albums and artists are closer than two that share none, measured on the demo collection
- [x] No name is over another, checked by a test
- [x] After a load a style is where it was, checked by a test
- [x] Every style leads to its station, and every line to the albums that have both
- [x] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [x] The guides and the screenshots show it

## How it works {#how}

How a load draws the map is in the developer guide: [The map of styles](../../developer/discogs-etl.md#styles), and how the page shows it in [Web App](../../developer/web-app.md#styles).
