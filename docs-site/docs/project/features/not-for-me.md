---
icon: lucide/eye-off
---

# Not for me

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../roadmap.md#v090) | Done | [#152](https://github.com/mark-me/groove-atlas/issues/152) | [The best known you do not have](best-known.md) · [Not in your collection](not-in-your-collection.md) · [D2](../decisions.md#d2) · [D6](../decisions.md#d6) |

## Why

The best known releases you miss are at the top of **Discover** at every visit, also those you know and do not want. They take the place of what you might like.

## What you see

**Not for me** with each release you miss in **Discover** and on the page of an artist, and on [the page of an album](album-you-miss.md). It goes away, and a line says so, with **Undo**. At the bottom of **Discover** is how many you have hidden, with a list to bring them back from.

## Rules

- **Hidden everywhere**: in **Discover**, the radar, the page of an artist, also under **Also appears on**, the page of a record, and the first page.
- **The next one takes its place**, also in the best known three of an artist.
- **The numbers follow**: what you miss of an artist does not count what is hidden, and the page says how many that is.
- **A load does not ask for its details**, so there is room for another one.
- **An album is hidden as a whole**, with all its versions.
- **It stays hidden** after a load and after an update. It is kept in a file of its own in the data directory, `hidden.yml`, which a load leaves alone ([D6](../decisions.md#d6)).
- **Nothing changes at Discogs** ([D2](../decisions.md#d2)).
- **One that you buy after all** is in your collection as any other.
- **A file that cannot be read** hides nothing and is left as it is. **Discover** says so, and hides nothing new until it is right again.

## Not included

Hiding an artist or a genre, and learning from what you hide.

## Done when

- [x] A release can be hidden and brought back, and is gone from every place of the rules, checked by a test
- [x] It is still hidden after a load
- [x] The numbers on the page of an artist agree with the lists
- [x] It can be used on a phone and with the keyboard
- [x] The guide says where the choices are kept
