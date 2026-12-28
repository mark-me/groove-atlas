---
icon: lucide/telescope
---

# The best known you do not have

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.3.0](../roadmap.md#v030) | Planned | [#37](https://github.com/mark-me/groove-atlas/issues/37) | [Not in your collection](not-in-your-collection.md) · [D4](../decisions.md#d4) |

## Why

**Not in your collection** is a list per artist. To find the albums you may have overlooked, you now have to open every artist.

## What you see

**Discover** in the menu: one list over all your artists, the best known first, with the cover, the title, the artist and the year. You can narrow it to a decade, or to a genre. Each release opens at Discogs, and the artist's name opens the artist's page.

## Rules

- **The same releases** as in the lists per artist: any version counts as having an album, and records an artist only appears on are left out.
- **A release by two of your artists** is there once, with both names.
- **The genre is that of the artist**: the genres of the records you have by them. Discogs does not give the genre of a release in its list.
- **A release without a year** is only in the list when no decade is chosen.
- **A database from before** the app kept how many people have a release says to load the collection again.

## Not included

Hiding a release you do not want, and telling albums from singles.

## Open questions

- Without a limit, an artist with many well-known albums fills the top of the list. At most three per artist, with the rest on the artist's page?

## Done when

- [ ] The list holds what the lists per artist hold, each release once
- [ ] It can be narrowed to a decade and a genre, also together
- [ ] It opens quickly with a collection of a thousand artists
