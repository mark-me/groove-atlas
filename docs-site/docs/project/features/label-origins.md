---
icon: lucide/map-pin
---

# Where the artists of a label come from

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../roadmap.md#v0130) | Planned | [#315](https://github.com/mark-me/groove-atlas/issues/315) | [Places](places.md) · [The page of a label](label-page.md) · [D11](../decisions.md#d11) |

## Why

Many a label is known for a city. The map shows where your artists come from, and the page of a label who made its records, but neither says which places a label drew its artists from.

## What you see

On the page of a label, a part **Where its artists come from**: the places with the most of its artists, each with their names. A place leads to the map, with that place chosen.

## Rules

- **Only when the places are on**, and a load has fetched them. Otherwise the part is left out, without a line about the setting: [the map](places.md) has that.
- **The artists** are those with an album of their own on the label in your collection, as at the top of the page. "Various" is nobody.
- **Born or formed**, not "from", with the rules of [the map](places.md): a group does not get the place of its leader.
- **The most first**, and at most eight places. The page says how many artists are from elsewhere.
- **Only a country known**: the artist counts for that country, which has no link, as it has no dot on the map.
- **Not known**: one line says of how many artists.
- **It needs something to say**: a label with one album does not have it, nor one with fewer than two artists whose place or country is known.
- **Nothing new is asked** of Wikidata or Discogs.

## Not included

- **A small map** on the page of the label: the list says it, and the map is one step away.
- **Where the label itself is from**, which a load does not store.
- **The map for one label only.**

## Done when

- [ ] The page of a label has the places of its artists, and a place opens the map with that place chosen
- [ ] Without the setting, or before a load has the places, the part is not there, checked by a test
- [ ] An artist with only a country, and one with nothing known, do what the rules say, checked by a test
- [ ] It works with the keyboard and on a screen of 360 pixels wide
- [ ] The user guide describes it
