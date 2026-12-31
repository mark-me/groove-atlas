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
- ✅ The steps of a load read as steps: numbered, with a check for what is done · [Design](features/loading-page.md) · [#285](https://github.com/mark-me/groove-atlas/issues/285)
- ✅ A record has two years, that of its music and that of its pressing: the app always says which, and **Figures** shows both · [Design](features/two-years.md) · [#265](https://github.com/mark-me/groove-atlas/issues/265)
- ✅ **Another one** in **Records** puts the record back in its sleeve, and takes out the next · [Design](features/sleeve.md) · [#269](https://github.com/mark-me/groove-atlas/issues/269)
- ✅ **Figures** goes into **Collection**: one part of the menu for all that is about what you have · [Design](features/collection-menu.md) · [#270](https://github.com/mark-me/groove-atlas/issues/270)
- ✅ An album that you have more than once has one cover, which says how many pressings you have · [Design](features/one-cover.md) · [#271](https://github.com/mark-me/groove-atlas/issues/271)
- ✅ **People** says what its picture shows, and its search finds everyone, also who is not in the list, with why · [Design](features/people-explained.md) · [#274](https://github.com/mark-me/groove-atlas/issues/274)
- ✅ The pages about the graphs tell a story, from a sleeve to an insight, and show how a graph is built · [Read it](../graphs/index.md) · [#292](https://github.com/mark-me/groove-atlas/issues/292)
- ✅ They do so with six records that people know, from Miles Davis to the Beastie Boys · [Read it](../graphs/index.md) · [#296](https://github.com/mark-me/groove-atlas/issues/296)
- ✅ A video plays on the page itself, on a television that takes the place of the turntable · [Design](features/television.md) · [#289](https://github.com/mark-me/groove-atlas/issues/289)

Fixes for [known issues](known-issues.md):

- ✅ The percentage and the time left of a load are about the whole load · [#256](https://github.com/mark-me/groove-atlas/issues/256)
- ✅ Every page says that the data comes from Discogs · [#279](https://github.com/mark-me/groove-atlas/issues/279)
- ✅ The covers of a year in **Figures** show the year they were chosen by · [#258](https://github.com/mark-me/groove-atlas/issues/258)

## v0.13.0 · Theme to be chosen {#v0130}

- A **?** at a part of a page opens what the user guide says about it, on the page itself · [Design](features/help-on-the-page.md) · [#295](https://github.com/mark-me/groove-atlas/issues/295)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
