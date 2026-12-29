---
icon: lucide/eye-off
---

# Not for me

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Planned | [#152](https://github.com/mark-me/groove-atlas/issues/152) | [The best known you do not have](best-known.md) · [Not in your collection](not-in-your-collection.md) · [D2](../decisions.md#d2) · [D6](../decisions.md#d6) |

## Why

The best known releases you miss are at the top of **Discover** at every visit, also those you know and do not want. They take the place of what you might like.

## What you see

**Not for me** with each release you miss. It goes away, and a line says so, with **Undo**. At the bottom of **Discover** is how many you have hidden, with a list to bring them back from.

## Rules

- **Hidden everywhere**: in **Discover**, the radar, and the list and the picture of **What you miss** on the page of an artist.
- **The next one takes its place**, also in the best known three of an artist.
- **The numbers follow**: what you miss of an artist does not count what is hidden, and the page says how many that is.
- **An album is hidden as a whole**, with all its versions.
- **It stays hidden** after a load and after an update. It is kept in a file of its own in the data directory, `hidden.yml`, which a load leaves alone ([D6](../decisions.md#d6)).
- **Nothing changes at Discogs** ([D2](../decisions.md#d2)).
- **One that you buy after all** is in your collection as any other.
- **A file that cannot be read** hides nothing and is left as it is. **Discover** says so, and hides nothing new until it is right again.

## Not included

Hiding an artist or a genre, and learning from what you hide.

## Done when

- [ ] A release can be hidden and brought back, and is gone from every place of the rules, checked by a test
- [ ] It is still hidden after a load
- [ ] The numbers on the page of an artist agree with the lists
- [ ] It can be used on a phone and with the keyboard
- [ ] The guide says where the choices are kept
