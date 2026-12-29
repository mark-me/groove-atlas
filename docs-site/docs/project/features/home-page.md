---
icon: lucide/house
---

# A new first page

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Done | [#183](https://github.com/mark-me/groove-atlas/issues/183) | [Your collection as a starry sky](starry-sky.md) · [A collection to wander through](collection-pages.md) · [A menu that follows your questions](find-your-way.md) |

## Why

The starry sky opens the app, and below it is a list of links that says the same as the menu, and the same every day. Nothing there comes from your collection. One of its lines, "Five records at random", is no longer true with [the new pages of the collection](collection-pages.md). In the sky itself, a dotted line does not say who it ties, or why.

## What you see

- **The sky** over the full width of the window, with the search field in it. Pointing at a dotted line says which two artists it ties and by what, such as "Ida Marlowe and Copper Sky: together on 3 of your records".
- **Where to today?**: four cards below it, each with something from your collection and a way on:

| Card | Shows | Leads to |
| ---- | ----- | -------- |
| **Out of your collection** | The record of today, with its year and since when you have it | The record, and all your records |
| **Worth finding** | An album you miss, and how many records you have by the artist | The album, and everything you miss |
| **On many of your records** | Someone who plays on several, on how many and by how many artists | Their page, and who played with whom |
| **In figures** | The year that most of your music is from, and how many records that is | That year in **Figures**, and all the figures |

## Rules

- **The sky** keeps its [rules](starry-sky.md): the stars, the lines, and **As a list** below it.
- **A line** still is the strongest tie between two galaxies, eight in all at most. It says on how many of your records the two are together, or that one is a member of the other when there is no such record.
- **Choosing a line** opens **Network** with the way between the two, which names the records. As with a star, pointing close to it is enough, and a star comes before a line. On a phone the first tap says what it is, and the next opens it.
- **The lines are in As a list too**, under **Who ties the genres**, for the keyboard and for who does not see the picture.
- **The text below the sky** says that a line ties two artists of different genres who made music together, that these are only the strongest, and that **Connections** has them all.
- **Searching** works as now: what it finds takes the place of the sky, and of the cards. The search field stays where it is while you type.
- **No name of a genre and no star is behind the search field**, so each can be read and chosen.
- **The sky is wider than it is high**, so with many artists the cards are not far below it.
- **Of today** means the same all day, and another the next. The record is the one that **Records** opens with.
- **Worth finding** is one of the fifty [best known you do not have](best-known.md). Once [Discover](discover-page.md) has its own album of today, it is that one.
- **On many of your records** is one of the first twelve of [People](people.md).
- **In figures** follows [Through the years](through-the-years.md). When two years have as many records, it is the first.
- **A card without an answer is left out**, and the others fill the row.
- **Every part of the menu** can still be reached without the cards: the menu is above the page.
- **On a phone** the cards are below each other.
- **Without a sky**, the banner takes its place, with the search field below it.
- **Without a collection**, the app opens the settings, as now.

## Not included

Choosing which cards are shown or in which order, and a button for another one: the pages behind the cards have that.

## Open questions

None. It came after [the new pages of the collection](collection-pages.md), which make the record of today.

## Done when

- [x] Every card shows something true of the collection, and is left out without an answer, checked by a test
- [x] The record of today is the same here and on **Records**, checked by a test
- [x] Searching works as before, also from an address with a text in it
- [x] The search field hides no star and no name, on a computer and on a phone
- [x] Every line says who it ties and by what, with the right number of records, checked by a test
- [x] It works on a screen of 360 pixels wide, and with only the keyboard
- [x] With 1,500 records it opens as fast as it does now, measured: in 10 milliseconds, against 78 before. The first time after a load or on a new day takes about a quarter of a second more than it did
- [x] The user guide and its screenshot show the new page
