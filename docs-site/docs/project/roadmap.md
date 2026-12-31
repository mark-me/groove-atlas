---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.13.0 · Where it comes from {#v0130}

The app says where your music comes from: the places, the labels and the people behind them. And it explains itself where you are looking.

- ✅ A map of where your artists come from, with a layer for where their records were pressed; the places come from Wikidata, when you turn it on · [Design](features/places.md) · [#306](https://github.com/mark-me/groove-atlas/issues/306)
- ✅ A label has a page: who made its sound and its look, who plays on it, and which labels are near · [Design](features/label-page.md) · [#307](https://github.com/mark-me/groove-atlas/issues/307)
- ✅ The people behind the sound and the look are named on a record, and have a page of their own · [Design](features/makers.md) · [#314](https://github.com/mark-me/groove-atlas/issues/314)
- ✅ The page of a label says where its artists come from, with a link to the map · [Design](features/label-origins.md) · [#315](https://github.com/mark-me/groove-atlas/issues/315)
- ✅ A **?** at a part of a page opens what the user guide says about it, on the page itself · [Design](features/help-on-the-page.md) · [#295](https://github.com/mark-me/groove-atlas/issues/295)
- ✅ A page with nothing to show says why, with a small picture and what you can do · [Design](features/nothing-to-show.md) · [#308](https://github.com/mark-me/groove-atlas/issues/308)

## v0.14.0 · Go on from here {#v0140}

From what you have to what is next: what to look for, what to play, and who was there. These are still choices. Each design has mock-ups of two variants, and where needed asks for a trial. What is not chosen leaves the release.

- Of which artists your collection is nearly complete, counting studio albums · [Design](features/nearly-complete.md) · [#317](https://github.com/mark-me/groove-atlas/issues/317)
- What a label released that you do not have · [Design](features/label-missing.md) · [#318](https://github.com/mark-me/groove-atlas/issues/318)
- Records or videos that play one after the other · [Design](features/keep-playing.md) · [#319](https://github.com/mark-me/groove-atlas/issues/319)
- A band through the years, as a line-up or a family tree · [Design](features/line-up.md) · [#320](https://github.com/mark-me/groove-atlas/issues/320)

## Not planned yet {#not-planned}

The [known issues](known-issues.md) without a release:

- A Pillow version that does not crash on a crafted image, for the script that makes the screenshots; waits for a Pillow release with the fix · [#144](https://github.com/mark-me/groove-atlas/issues/144)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
