---
icon: lucide/globe
---

# Where your music comes from

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../roadmap.md#v0130) | Done | [#306](https://github.com/mark-me/groove-atlas/issues/306) | [A map of styles](style-map.md) · [Settings in tabs](settings-tabs.md) · [D11](../decisions.md#d11) |

## Why

The app shows who played with whom, and which styles are family. It does not say where any of it is from: that half of a shelf comes from Detroit and Chicago, or that nearly all of it was made on two coasts. Discogs has no field for it, only a text about the artist.

## What you see

**Connections** has a tab **Places**: a map of the world with a dot where your artists come from, larger with more of them. The land is plain, with a thin line between the countries. Dots that would overlap are one, until you zoom in. Buttons lead to the world, Europe and North America, and a field finds an artist or a place.

Choosing a place turns it coral. Next to the map is then who comes from there, whether they were **born** or **formed** there, and which records of theirs you have.

**Where they were pressed** is a second layer. It lights up the countries that your records were pressed in, and draws lines from the chosen place to the countries where its records were made: born in Chicago, pressed in the Netherlands.

The page of an artist says it too, such as "Born in Chicago", with a link to the map.

## Rules

- **Off until you turn it on.** The places come from Wikidata, so its server gets the Discogs numbers of your artists. The settings say so next to the switch, under **Loading**. Until then the tab has one sentence about it, with a link to that switch.
- **Only what Wikidata says.** An artist is found by their number at Discogs, never by name, so nobody is mistaken for a namesake.
- **Born is not the same as from.** Miles Davis was born in Alton, and is mostly thought of as from New York. So the page always says **born** for a person and **formed** for a group.
- **A group without a place** does not get that of its leader.
- **Only a country known**: the artist is in a list below the map, by country, and has no dot. A dot in the middle of a country would say something that is not true. This is also so when the place that Wikidata gives is a country.
- **Nothing known**: a second list has them, with why.
- **A place is as precise as Wikidata has it**, such as a part of a city. The country is always next to it.
- **The pressing** has its country from Discogs. "Europe", "Worldwide" and two countries together are no country: the page says how many records that are.
- **An artist** is one with a record of their own in your collection, not everyone who plays on one.
- **As a list** below the map is every place, by country, with its artists.
- **The chosen place and the layer** are in the address.
- **The source is named** below the map. Wikidata asks for nothing (CC0), and saying it is fair.

## Not included

- **A map from outside**, with streets and tiles: it would tell another company which places you look at. The outline of the countries comes with the app.
- **Where records were recorded**, which neither source has in a form that can be used.
- **A map of what you miss.**
- **Land drawn in dots**: that was tried in the sketch, and the owner found plain land better.
- **A map of the pressings alone**: [D1](../decisions.md#d1) rules out what Discogs shows already.

## How it is built {#how}

Tried on 2026-12-31 with the 735 artists of a collection:

| | Artists | With a place | With at least a country |
| --- | --- | --- | --- |
| People | 410 | 392 | 399 |
| Groups | 325 | 199 | 271 |
| Together | 735 | 591 (80%) | 670 (91%) |

- **One question for 150 artists**, at `query.wikidata.org`: five questions, together some fifteen seconds.
- **What is asked**: the item with that Discogs number (`P1953`), its place of birth (`P19`) or of formation (`P740`), the coordinates of that place (`P625`), and the country of origin (`P495`) or citizenship (`P27`) when there is no place.
- **It says who asks**: Wikidata refuses a program without a name. The app gives its own name, version and the address of its repository, and nothing about the owner.
- **A last step of the load**, after everything of Discogs. When Wikidata does not answer, the load ends well and says so, and the next one asks again ([D6](../decisions.md#d6)).
- **Kept in a table of its own**, with the day it was asked. Who has an answer is asked again after half a year, and a new artist with the next load.
- **The outline** is that of Natural Earth, in the public domain, made into one file of the app: 258 kB, or 96 kB as it is sent when that is compressed. Miller's projection keeps the shape of a country when you zoom in.
- **Turning it off** hides the places at once, and the next load removes them.

## Done when

- [x] Without the switch nothing is ever asked of Wikidata, checked by a test
- [x] What is sent is the numbers of the artists and the name of the app, checked by a test
- [x] A load ends well when Wikidata refuses, is slow or gives nonsense, checked by a test
- [x] Every artist is on the map or in one of the two lists, checked by a test
- [x] The map works with the keyboard, with a finger and on a screen of 360 pixels wide
- [x] The user guide says what Wikidata gets to know
