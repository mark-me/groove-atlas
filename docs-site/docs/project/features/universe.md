---
icon: lucide/orbit
---

# Your collection as a universe

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Done | [#202](https://github.com/mark-me/groove-atlas/issues/202) | [Your collection as a starry sky](starry-sky.md) · [A new first page](home-page.md) · [Close to it](close-to-it.md) · [Scenes](scenes.md) · [Connections](connections.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

It was tried on a real collection of 1,412 albums, with a sketch of the page: see [What was tried](#tried). It takes the place of the starry sky on the first page, and of its list of artists by genre: two pictures of the same collection ask for a choice nobody needs, and **Artists** can filter by genre.

## Why

The sky puts every artist in one genre: the one that most of their records have. In the collection it was tried on, 74% of the artists are then in Rock or Jazz. That says little about a collection, for three reasons:

- **A genre belongs to an album**, not to an artist. An artist who went from bop to electric jazz is in one place, for all of it.
- **Styles say more than genres**, and the sky does not use them.
- **Who plays on an album** says what belongs together just as well, and the sky only draws a few lines for it.

## What you see

- **Every album is a star.** The stars are in about ten galaxies: albums that share people, or styles that often go together. A galaxy is named after its artists, such as "Around Miles Davis & Chet Baker", with its styles and its number of albums below.
- **Choosing a galaxy** flies into it. It falls apart in up to five groups, each with its styles, its two main artists and its number of albums. The most typical albums are in the middle of a group.
- **Outsiders** are faint stars in a ring around the group they are closest to. An album that fits nowhere floats between the galaxies.
- **Lighting up an artist**, by typing a name, colours all their albums and dims the rest, with the number in each galaxy. That shows at once who is in one corner and who is all over the place.
- **Choosing a star** shows a card with the album, and what is [close to it](close-to-it.md). Choosing one of those goes there, so you can walk on from album to album. From the overview it opens the galaxy of that album first.
- **A few bundles of thin lines** run between the galaxies. Each is one album that ties two of them nearly by itself: it leaves that album as one line, and fans out to every album it shares a player with. Choosing a bundle lights up its albums and dims the rest, with a card that names each of them and through whom.

## Rules

- **An album is a star once**, however many pressings you have ([D4](../decisions.md#d4)). It is the master release, or the release when there is no master. The star leads to the page of the pressing that was added first.
- **Who is on it** follows [D5](../decisions.md#d5), with `roles.py`: playing, singing, arranging, conducting and producing. "Various", "No Artist" and "Unknown Artist" are nobody.
- **The colours** follow [what the pictures share](index.md#pictures): yellow for what you have, coral for what is chosen or lit up. A galaxy has no colour of its own: its place and its name say which it is.
- **An outsider** is related to at most 10% of its group. The card says so. When Discogs has no style for the album, the card says that too, as that is nearly always the reason.
- **A small group stays whole.** One that is too small to stand alone joins another in one piece, so the five albums of one band are never spread over three groups.
- **A load moves nothing** that was there. A new album goes to the galaxy and the group it has the strongest ties with. Only when more than 5% of the albums are new since the last division, everything is divided again.
- **The numbers stay**: also then, a galaxy keeps the number of the one it shares the most albums with, so its address goes on working.
- **A bundle** is there when at least half of the ties between two galaxies go through one album, by who plays on it. An artist with themselves is no tie. There are at most eight, those with the most ties first.
- **One line is one tie**, from the album to one other. So all lines are as thick, and how many there are says how strong it is.
- **Choosing a bundle opens nothing.** A line belongs to two galaxies, so it is not clear which one it would be. The albums on its card lead to their place. Escape, the cross, or choosing an empty place ends it.
- **Galaxies that are tied** are next to each other where that fits, so the lines are short and hardly cross.
- **On a phone** there are no lines, as they would run over several screens. What ties the galaxies is in the list, there and on a wide screen, and choosing it shows the same card.
- **The open galaxy, the album and the artist** are in the address, so going back returns to them.
- **As a list** below it has every album by galaxy and group, the outsiders and the loose ones included.
- **On a phone** the galaxies are below each other, and the groups of an open one too where they do not fit side by side.
- **A small collection**: with fewer than two galaxies, all albums are in one, without a name. Up to about forty albums a third of them can be loose.
- **A database from before this** has no galaxies until the next load. The first page then shows the banner, as it does without artists, and says that a load makes them.
- **The search** on the first page and the cards of today stay as they are.

## Not included

Covers in place of stars, moving stars around, changing what is in which galaxy by hand, and albums you do not have: who is on those is not loaded.

## What was tried {#tried}

| Dividing by | Galaxies | Fit nowhere |
| ----------- | -------- | ----------- |
| Style alone | 12, one with 484 of the 1,412 albums | 142 |
| People alone | 12 | 381 |
| Both, in the sketch | 10, of 26 to 235 albums | 29 |
| Both, as it is built | 10, of 26 to 235 albums | 29 |

The owner recognised those ten as corners of the collection. What is built gives ten as well, but not all the same: nine tenths of the division is as it was. Country and old blues have a galaxy of their own in it, and pop and the sixties share one. What else came out of it:

- **Styles as points in the network** do not work: a style as common as Alternative Rock ties hundreds of albums, so everything is close to everything. As a measure of how alike two albums are, they do.
- **Related styles** make it better. Without them Electric Blues is as far from Blues Rock as from Synth-pop. Of the twenty outsiders with a style, seven were left. As a check: how well does style alone tell pairs of albums by one artist from other pairs, with what is related taken from the albums only? That went from 0.79 to 0.84, where 0.5 is a guess. Styles made related at random gave 0.79.
- **Moving a small group album by album** pulled bands apart. As a whole it does not.
- **Dividing again moves a lot.** With 15 albums added, 0.85 to 0.94 of the division stays, 1 being all of it. Leaving out one name, "Unknown Artist", made nine galaxies of ten. Starting from the last division, holding on to the resolution, and smaller steps in it did not solve that. Leaving everything where it is does: 1.00 with 15 albums added, and 0.99 or more with 70.
- **The most tied albums** as a list are mostly jazz with large line-ups: it follows how many players Discogs names. What ties two galaxies is of more use. Of the 45 pairs of galaxies, 14 had such an album.
- **Musicians to discover** and **surprising ties** gave little: mostly producers, and other names of the same artist. They would need players and producers apart.

### Where it falls short {#gaps}

- **Albums without a style** at Discogs were 60 of the 67 outsiders in the sketch.
- **Small worlds** get a group at best, not a galaxy. In the sketch a few Latin albums were spread over hard bop and pop. As it is built eight are a group together, but in the galaxy of bop.
- **Labels that differ and music that does not**: "Bop" and "Bop, Hard Bop" are two groups.
- **The place of a star** within its group says nothing but how typical it is. The place of a galaxy only follows the lines, not how alike the galaxies are.
- **Names by style** can miss the point, as when nearly all of a group is one artist.

## Open questions

Each with what the trial suggests.

- **An album without a style**: use its genre? Try it first. It gives those albums a place, but a coarse one.
- **Is it opened again after a week?** The sketch is there to find out.

## Done when

- [x] Every album of the collection is in the picture once, and in the list, checked by a test
- [x] The same collection gives the same galaxies, and a load with one new record leaves all others where they were, checked by a test
- [x] A small group is never pulled apart, checked by a test
- [x] The album of a bundle has at least half of the ties between its two galaxies, and a line to each of them, checked by a test
- [x] Choosing a bundle lights up its albums and no others, and opens nothing
- [x] It works without records, with one, with forty and with four thousand
- [x] No name is over a star or another name, on a wide screen and on one of 360 pixels
- [x] Everything can be reached with the keyboard, and nothing moves for who asked their device for less motion
- [x] The first page opens about as fast as with the starry sky. Measured with 1,412 albums: 0.13 s in the browser, and it was 0.11 s; the first time after a load 1.0 s, and it was 0.9 s
- [x] The user guide and its screenshots show it

## How it works {#how}

How a load divides the albums, and what it stores, is in the developer guide: [The galaxies](../../developer/discogs-etl.md#galaxies).

### Building it {#build}

In this order, each a pull request that works by itself:

1. **Derive it** ([#208](https://github.com/mark-me/groove-atlas/issues/208)): built. The tables `album_place`, `galaxy` and `galaxy_line` are there after a load, and the picture reads them.
2. **The picture**, with the lines ([#209](https://github.com/mark-me/groove-atlas/issues/209)): built, see [Web App](../../developer/web-app.md).
3. **An open galaxy**, with the card and an artist lit up ([#210](https://github.com/mark-me/groove-atlas/issues/210)): built. The server draws it as a universe of its groups, so the places that the sketch gave an open galaxy are not used.

What the sketch found out about drawing it:

- **A group** is a sunflower: star `k` at a distance of `6.44 × √(k + 0.3)` and an angle of `k × 137.5°`, with a radius of 4. Its own radius is `6.44 × √n + 9`. The outsiders are spread over a ring 5 outside that.
- **Groups in a galaxy, and galaxies in the sky**, are packed the largest first: each goes to the first free place on a spiral from the middle, stretched to the shape of the screen.
- **The order of the galaxies** is the best of 150 at random in the sketch, and of 60 as it is built, always the same ones: of those at most 7% smaller than the largest that fits, the one with the shortest lines, where a crossing counts for 250 units. It took a second in the browser, so it is worked out once and kept, not on every visit.
- **A bundle** is a set of curves (cubic Béziers) from one star, with the same two control points at 0.3 and 0.72 of the way to the middle of its ends. It tries nine bends, up to half its length to either side, and takes the one that crosses the fewest names, groups and other bundles.
- **The lines of a bundle** are faint as a group, not one by one: where they overlap they would otherwise be brighter.
- **An open galaxy needs places of its own**, with room for a name below each group: 32 units on a wide screen, 84 on a phone, and a width of at least 84 and 124. With the places of the overview the names were over the stars.
- **Names are HTML over the picture**, not text in it, so they stay the same size while it zooms. Their place follows from the zoom.
- **Pointing** takes the star nearest to it within 18 pixels, as a star is small.
- **All data** of the sketch, with the reasons of **Close to it**, was 84 kB compressed. The reasons can also be fetched when a card opens.
- **More than a thousand links** are too many to tab through. `one_stop.js` makes one stop of them, as in **Figures**; the galaxies are buttons.
