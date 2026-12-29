---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.8.0 · A collection to wander through {#v080}

The pages of your artists and records open with something to explore, also when there are many. The first page, the network and the page of a person follow in the same style.

- ✅ **Artists** and **Records** open with one of today and a tuner on genre and style · [Design](features/collection-pages.md) · [#175](https://github.com/mark-me/groove-atlas/issues/175)
- ✅ The page of a record shows at once who plays on it and where else you hear them, with its tracks on a turntable · [Design](features/record-page.md) · [#177](https://github.com/mark-me/groove-atlas/issues/177)
- ✅ The page of an artist shows everything they made in covers, decade by decade, what you have and what you miss together · [Design](features/artist-work.md) · [#179](https://github.com/mark-me/groove-atlas/issues/179)
- ✅ The first page has the search field in the sky, and four ways on from your own collection · [Design](features/home-page.md) · [#183](https://github.com/mark-me/groove-atlas/issues/183)
- ✅ The page of a person shows their records in covers, and who they are often together with · [Design](features/person-page.md) · [#184](https://github.com/mark-me/groove-atlas/issues/184)
- ✅ **Network** shows one artist with who they are tied to, and you walk on from there · [Design](features/network-page.md) · [#185](https://github.com/mark-me/groove-atlas/issues/185)

## v0.9.0 · More about what you miss {#v090}

The app knows more of the albums that are not in your collection, lets you hear them and choose from them, and keeps what Discogs told it.

- The answers of Discogs are kept, so a new feature does not have to ask for everything again · [Design](features/keep-the-answers.md) · [#147](https://github.com/mark-me/groove-atlas/issues/147)
- Details of the best known albums you miss, and their own genre in Discover · [Design](features/album-details.md) · [#148](https://github.com/mark-me/groove-atlas/issues/148)
- A page for an album you miss, with its tracks and videos, and who on it you know · [Design](features/album-you-miss.md) · [#151](https://github.com/mark-me/groove-atlas/issues/151)
- Hide a release that is not for you · [Design](features/not-for-me.md) · [#152](https://github.com/mark-me/groove-atlas/issues/152)
- Your wantlist of Discogs in Discover · [Design](features/wantlist.md) · [#153](https://github.com/mark-me/groove-atlas/issues/153)
- **Discover** opens with an album worth finding and why it suits you, and lets you look through what you miss one at a time · [Design](features/discover-page.md) · [#181](https://github.com/mark-me/groove-atlas/issues/181)
- An artist has the same similar artists each time you open the page · [#194](https://github.com/mark-me/groove-atlas/issues/194)
- The settings and the load get a module of their own, apart from the pages of the collection · [#171](https://github.com/mark-me/groove-atlas/issues/171)
- Covers look the same on every page, from one style · [#195](https://github.com/mark-me/groove-atlas/issues/195)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
