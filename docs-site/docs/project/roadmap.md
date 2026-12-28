---
icon: lucide/map
---

# Roadmap

What comes next, per release. Each line links to its design and its issue; ✅ marks a line on the main branch. What has been released is in the [changelog](changelog.md), ideas not planned yet are under [ideas](ideas.md).

## v0.2.0 · Ready for a real collection {#v020}

Loading a whole collection works with a real account, and only you can start it. The app brings its own help, and says which version it is.

- ✅ The user guide in the app, of the version you run · [Design](features/help.md) · [#21](https://github.com/mark-me/groove-atlas/issues/21)
- ✅ A clearer menu, and the version at the foot of each page · [Design](features/menu.md) · [#30](https://github.com/mark-me/groove-atlas/issues/30)
- ✅ A page to log in, and a way to log out · [Design](features/login.md) · [#55](https://github.com/mark-me/groove-atlas/issues/55)
- ✅ No About page any more · [Design](features/menu.md) · [#57](https://github.com/mark-me/groove-atlas/issues/57)
- ✅ A loading page that shows how far the load is · [Design](features/loading-page.md) · [#59](https://github.com/mark-me/groove-atlas/issues/59)

Known issues:

- ✅ The old key and secret of Discogs are in the public history · [#18](https://github.com/mark-me/groove-atlas/issues/18)
- [Loading was never tested with a real account](known-issues.md#loading) · [#19](https://github.com/mark-me/groove-atlas/issues/19)
- ✅ A page elsewhere can start a load · [#20](https://github.com/mark-me/groove-atlas/issues/20)
- ✅ A short failure of the network ends a load · [#52](https://github.com/mark-me/groove-atlas/issues/52)
- ✅ An answer of Discogs that cannot be read ends a load · [#62](https://github.com/mark-me/groove-atlas/issues/62)
- ✅ An artist can stay without releases after one bad answer of Discogs · [#69](https://github.com/mark-me/groove-atlas/issues/69)
- ✅ The first request after a restart of Redis fails · [#24](https://github.com/mark-me/groove-atlas/issues/24)
- ✅ A load that stops early can skip the backup · [#33](https://github.com/mark-me/groove-atlas/issues/33)
- ✅ The loading page is silent or stuck in two cases · [#64](https://github.com/mark-me/groove-atlas/issues/64)
- ✅ A compilation shows "None" as its artist · [#77](https://github.com/mark-me/groove-atlas/issues/77)
- ✅ The picture of an artist does not fit on a phone · [#48](https://github.com/mark-me/groove-atlas/issues/48)
- ✅ A load waits for its owner after a restart of the server · [#51](https://github.com/mark-me/groove-atlas/issues/51)
- ✅ An interrupted load does not always go on by itself, or goes on twice · [#63](https://github.com/mark-me/groove-atlas/issues/63)
- ✅ Choosing Start twice while the app starts loads the collection twice · [#68](https://github.com/mark-me/groove-atlas/issues/68)
- ✅ An interrupted load can go on forever, or stop going on · [#70](https://github.com/mark-me/groove-atlas/issues/70)
- ✅ Advice of DuckDB about speed fills the log · [#78](https://github.com/mark-me/groove-atlas/issues/78)

## v0.3.0 · More to discover {#v030}

What a load already fetches and no page shows. It needs no new load.

- The best known you do not have · [Design](features/best-known.md) · [#37](https://github.com/mark-me/groove-atlas/issues/37)
- Also appears on · [Design](features/also-appears-on.md) · [#38](https://github.com/mark-me/groove-atlas/issues/38)
- The people behind your records · [Design](features/people.md) · [#39](https://github.com/mark-me/groove-atlas/issues/39)

## v0.4.0 · A collection that keeps up {#v040}

New records and new releases show up without you thinking of it, and the app says when something went wrong.

- Say when a load is done · [Design](features/load-message.md) · [#40](https://github.com/mark-me/groove-atlas/issues/40)
- Refresh the releases of an artist · [Design](features/refresh-artists.md) · [#41](https://github.com/mark-me/groove-atlas/issues/41)
- Load by itself · [Design](features/scheduled-load.md) · [#42](https://github.com/mark-me/groove-atlas/issues/42)

## v0.5.0 · The collection in figures {#v050}

How the collection grew, and what it is worth. It comes after the weekly load, as each load adds a point to the line.

- Through the years · [Design](features/through-the-years.md) · [#43](https://github.com/mark-me/groove-atlas/issues/43)
- What the collection is worth · [Design](features/collection-value.md) · [#44](https://github.com/mark-me/groove-atlas/issues/44)
- Rare and wanted · [Design](features/rare-and-wanted.md) · [#45](https://github.com/mark-me/groove-atlas/issues/45)

## Ruled out

What the [decisions](decisions.md) rule out on purpose, among others: keeping track of where records stand ([D1](decisions.md#d1)), changing anything at Discogs ([D2](decisions.md#d2)), accounts for several people ([D3](decisions.md#d3)) and ties made by "Various" ([D5](decisions.md#d5)).
