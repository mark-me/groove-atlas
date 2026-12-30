---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.9.0 · More about what you miss {#v090}

The app knows more of the albums that are not in your collection, lets you hear them and choose from them, and keeps what Discogs told it.

- The answers of Discogs are kept, so a new feature does not have to ask for everything again · [Design](features/keep-the-answers.md) · [#147](https://github.com/mark-me/groove-atlas/issues/147)
- ✅ Details of the best known albums you miss, and their own genre in Discover · [Design](features/album-details.md) · [#148](https://github.com/mark-me/groove-atlas/issues/148)
- ✅ A page for an album you miss, with its tracks and videos, and who on it you know · [Design](features/album-you-miss.md) · [#151](https://github.com/mark-me/groove-atlas/issues/151)
- ✅ Hide a release that is not for you · [Design](features/not-for-me.md) · [#152](https://github.com/mark-me/groove-atlas/issues/152)
- ✅ Your wantlist of Discogs in Discover · [Design](features/wantlist.md) · [#153](https://github.com/mark-me/groove-atlas/issues/153)
- ✅ **Discover** opens with an album worth finding and why it suits you, and lets you look through what you miss one at a time · [Design](features/discover-page.md) · [#181](https://github.com/mark-me/groove-atlas/issues/181)
- ✅ An artist has the same similar artists each time you open the page · [#194](https://github.com/mark-me/groove-atlas/issues/194)
- ✅ The settings and the load get a module of their own, apart from the pages of the collection · [#171](https://github.com/mark-me/groove-atlas/issues/171)
- ✅ Covers look the same on every page, from one style · [#195](https://github.com/mark-me/groove-atlas/issues/195)

## v0.10.0 · Insights from the network {#v0100}

What the people and the styles of your records say about them together.

- The page of a record leads to the albums closest to it, by who is on them and by style, and says why · [Design](features/close-to-it.md) · [#205](https://github.com/mark-me/groove-atlas/issues/205)
- The first page shows your albums as a universe, in galaxies of what belongs together, instead of the artists by genre · [Design](features/universe.md) · [#202](https://github.com/mark-me/groove-atlas/issues/202)
- **Connections** shows scenes: people who kept playing together on records by several artists · [Design](features/scenes.md) · [#206](https://github.com/mark-me/groove-atlas/issues/206)
- The way from one artist to another shows the albums they met on, and **Everyone at once** makes room for the galaxies and the scenes · [Design](features/along-albums.md) · [#216](https://github.com/mark-me/groove-atlas/issues/216)
- Artists with many styles get the similar artists they should have · [#201](https://github.com/mark-me/groove-atlas/issues/201)
- "Unknown Artist" no longer counts as one musician · [#204](https://github.com/mark-me/groove-atlas/issues/204)

## v0.11.0 · Further into the universe {#v0110}

The galaxies, scenes and styles of v0.10.0 lead on: to what you miss, to someone's years, and to your own.

- **Connections** has a map of your styles: the closer two are, the more they share albums and artists · [Design](features/style-map.md) · [#221](https://github.com/mark-me/groove-atlas/issues/221)
- The page of an artist or a person shows through which galaxies they moved, and when · [Design](features/career.md) · [#222](https://github.com/mark-me/groove-atlas/issues/222)
- The universe goes back through the years, and says what changed since you began · [Design](features/growth.md) · [#223](https://github.com/mark-me/groove-atlas/issues/223)
- Albums you miss are open stars in your universe, next to those of yours they belong with, and it says why · [Design](features/open-stars.md) · [#224](https://github.com/mark-me/groove-atlas/issues/224)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
