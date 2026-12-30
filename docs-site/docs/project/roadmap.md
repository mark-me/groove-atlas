---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.12.0 · A look of its own {#v0120}

The app gets the look of its pictures everywhere, and says more clearly what it shows and why.

- ✅ The app has a look of its own, from the age of the atom and the space race: the ground, the buttons, the panels and the headings · [Design](features/look.md) · [#260](https://github.com/mark-me/groove-atlas/issues/260)
- ✅ The settings are in three tabs: loading, Discogs and the password · [Design](features/settings-tabs.md) · [#263](https://github.com/mark-me/groove-atlas/issues/263)
- ✅ **Connections** says why it opens on an artist, and offers others to start from · [Design](features/connections-start.md) · [#264](https://github.com/mark-me/groove-atlas/issues/264)
- A record has two years, that of its music and that of its pressing: the app always says which, and **Figures** shows both · [Design](features/two-years.md) · [#265](https://github.com/mark-me/groove-atlas/issues/265)
- **Another one** in **Records** puts the record back in its sleeve, and takes out the next · [Design](features/sleeve.md) · [#269](https://github.com/mark-me/groove-atlas/issues/269)

Fixes for [known issues](known-issues.md):

- ✅ The percentage and the time left of a load are about the whole load · [#256](https://github.com/mark-me/groove-atlas/issues/256)
- ✅ Every page says that the data comes from Discogs · [#279](https://github.com/mark-me/groove-atlas/issues/279)
- The covers of a year in **Figures** show the year they were chosen by · [#258](https://github.com/mark-me/groove-atlas/issues/258)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
