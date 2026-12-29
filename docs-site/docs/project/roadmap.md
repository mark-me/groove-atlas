---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.6.0 · The collection in figures {#v060}

What the collection is worth, how that changes and what your purchases add to it, and what is rare in it. It comes after the weekly load, as each load adds a point to the line.

- ✅ What the collection is worth · [Design](features/collection-value.md) · [#44](https://github.com/mark-me/groove-atlas/issues/44)
- ✅ Rare and wanted · [Design](features/rare-and-wanted.md) · [#45](https://github.com/mark-me/groove-atlas/issues/45)
- ✅ Discover as a radar · [Design](features/discover-radar.md) · [#102](https://github.com/mark-me/groove-atlas/issues/102)
- ✅ A load makes tables that no page reads · [#114](https://github.com/mark-me/groove-atlas/issues/114)

## v0.7.0 · Find your way {#v070}

Clearer what is where: fewer parts in the menu, less on a page, and a guide in the same order. The settings get a page of their own, so that a change no longer needs a file on the server and a restart.

- Five parts in the menu, each for one question, with tabs for what is below them · [Design](features/find-your-way.md) · [#130](https://github.com/mark-me/groove-atlas/issues/130)
- The page of an artist with tabs for what you miss and who is around · [Design](features/artist-page-in-parts.md) · [#131](https://github.com/mark-me/groove-atlas/issues/131)
- A user guide in the order of the menu, and Help that opens at the screen you are on · [Design](features/guide-that-follows.md) · [#132](https://github.com/mark-me/groove-atlas/issues/132)
- Settings on a page of the app, kept in a YAML file outside the container · [Design](features/settings.md) · [#133](https://github.com/mark-me/groove-atlas/issues/133)

## v0.8.0 · More about what you miss {#v080}

The app knows more of the albums that are not in your collection, lets you hear them and choose from them, and keeps what Discogs told it.

- The answers of Discogs are kept, so a new feature does not have to ask for everything again · [Design](features/keep-the-answers.md) · [#147](https://github.com/mark-me/groove-atlas/issues/147)
- Details of the best known albums you miss, and their own genre in Discover · [Design](features/album-details.md) · [#148](https://github.com/mark-me/groove-atlas/issues/148)
- A page for an album you miss, with its tracks and videos, and who on it you know · [Design](features/album-you-miss.md) · [#151](https://github.com/mark-me/groove-atlas/issues/151)
- Hide a release that is not for you · [Design](features/not-for-me.md) · [#152](https://github.com/mark-me/groove-atlas/issues/152)
- Your wantlist of Discogs in Discover · [Design](features/wantlist.md) · [#153](https://github.com/mark-me/groove-atlas/issues/153)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
