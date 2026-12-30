---
icon: lucide/telescope
---

# The best known you do not have

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.3.0](../changelog.md#v030) | Released | [#37](https://github.com/mark-me/groove-atlas/issues/37) | [User guide](../../user/discover.md) · [Not in your collection](not-in-your-collection.md) · [D4](../decisions.md#d4) |

## Why

**Not in your collection** is a list per artist. To find the albums you may have overlooked, you now have to open every artist.

## What you see

**Discover** in the menu: one list over all your artists, the best known first, with the cover, the title, the artist and the year. You can narrow it to a decade, or to a genre. Each release opens at Discogs, and the artist's name opens the artist's page.

## Rules

- **The same releases** as in the lists per artist: any version counts as having an album, and records an artist only appears on are left out.
- **At most three per artist**, or one artist with many well-known albums fills the top. They are the best known three of the decade and genre you chose. **More than 3 per artist** shows all.
- **A release by two of your artists** is there once, with both names. It counts for both, and is there when it is in the first three of one of them.
- **The genre is that of the artist**: the genres of the records you have by them. Discogs does not give the genre of a release in its list.
- **A release without a year** is only in the list when no decade is chosen.
- **A database from before** the app kept how many people have a release says that the best known are not all first, until each list has been [refreshed](refresh-artists.md).

Since v0.9.0, it is a part of [the new page of Discover](discover-page.md), with covers and buttons in the place of the list and the form. An album with [details](album-details.md) goes by its own genre.

## Not included

Hiding a release you do not want, and telling albums from singles.

## Done when

- [x] The list can show what the lists per artist hold, each release once
- [x] It can be narrowed to a decade and a genre, also together
- [x] It opens quickly with a collection of a thousand artists
