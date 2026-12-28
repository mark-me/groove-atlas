---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.2.0 · Ready for a real collection {#v020}

Loading a whole collection works with a real account, and only you can start it. The app brings its own help, and says which version it is.

- ✅ The user guide in the app, of the version you run · [Design](features/help.md) · [#21](https://github.com/mark-me/groove-atlas/issues/21)
- ✅ A clearer menu, and the version at the foot of each page · [Design](features/menu.md) · [#30](https://github.com/mark-me/groove-atlas/issues/30)

Known issues:

- ✅ The old key and secret of Discogs are in the public history · [#18](https://github.com/mark-me/groove-atlas/issues/18)
- [Loading was never tested with a real account](known-issues.md#loading) · [#19](https://github.com/mark-me/groove-atlas/issues/19)
- ✅ A page elsewhere can start a load · [#20](https://github.com/mark-me/groove-atlas/issues/20)
- ✅ The first request after a restart of Redis fails · [#24](https://github.com/mark-me/groove-atlas/issues/24)
- [A load that stops early can skip the backup](known-issues.md#loading) · [#33](https://github.com/mark-me/groove-atlas/issues/33)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
