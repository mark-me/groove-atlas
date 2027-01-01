---
icon: lucide/scan-search
---

# White spots

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.21.0](../roadmap.md#v0210) | Planned | [#438](https://github.com/mark-me/groove-atlas/issues/438) | [One record, one chance](one-record.md) · [A map of styles](style-map.md) · [Close to it](close-to-it.md) · [A new page for Discover](discover-page.md) · [Details of the albums you miss](album-details.md) · [Not for me](not-for-me.md) |

## Why

You have shelves of Hard Bop, and not one album of Free Jazz. **Discover** goes by artist, so it does not say so, and [the map of styles](style-map.md) leaves out what is on fewer than three of your albums. What is close to what you love, and hardly there, is a good place to go on.

## What you see

The second part of the tab **Where next?**, below [One record, one chance](one-record.md): styles you hardly have, what of yours is close to them, and albums to begin with.

![White spots, such as Jangle Pop: only on 1 album of yours, close to Indie Rock (154) and Alternative Rock (218), with three covers of albums to begin with](../../images/sketches/white-spots.webp){ loading=lazy }

On a phone there are two covers next to each other:

![The same on a phone](../../images/sketches/white-spots-phone.webp){ loading=lazy width=300 }

They are on [the map of styles](style-map.md) too, in **Connections**, so you see what each relates to. An open circle is a white spot, with a dashed line to the styles it is close to. Choosing one lights those up, and below the map are the albums to begin with:

![The map of styles with open circles between the dots. Free Jazz is chosen, with lines to Post Bop and Modal, and below the map three albums to begin with](../../images/sketches/white-spots-map.webp){ loading=lazy }

The pictures are of a working trial with a real collection. The covers are blurred.

## Rules

- **Hardly** is on two of your albums at most, or on none.
- **Something to begin with**: at least two albums you miss have the style. They are by artists you have, as everything in **Discover**.
- **A lot** is one in a hundred of your albums, and five at least. In a collection of 1,412 that is 14.
- **Close** is a style of which you have a lot, and that is on the same album as this one: on two at least, and on a third of all that have it. At most three are named, each with the number of your albums.
- **It counts over your albums and those you miss together.** One or two albums of yours say too little about what a style is close to.
- **No sound, no spot**: names such as Interview, Soundtrack, Ballad and Holiday are at Discogs a style, and say nothing of how the music sounds. They are no white spot, and nothing is close to them.
- **The order**: the styles of which the most albums also have one you have a lot of. A style on only a few albums comes later, as that can be chance.
- **Three albums** for each, the best known, one per artist first. An album is in one spot.
- **Six spots** are shown, and a line opens the others, 24 in all.
- **A style you have** opens your records of it.
- **On the map** are the same spots, 24 at most, each at the free place nearest to the middle of what it is close to. No style moves for them, and no name is over another. One without room is only in the list.
- **See it on the map** is with each spot in the list. It is not there when there is no map, as with fewer than four styles on three albums.
- **All of them as a list**, below the map, has the white spots too, with what they are close to.
- **Only albums with [their details](album-details.md)**, as the styles come from those. Each load fetches more.
- **Not for me** and **Look for it** are with each album.

## Not included

- **Styles nobody in your collection plays**: the app knows only what your artists made. Going further is for [Explore from your own records](explorer.md).
- **Genres, countries and decades** as white spots.

## Done when

- [ ] A style on two of your albums at most, next to one you have a lot of, is a white spot, and one on three is not, checked by a test
- [ ] What Discogs calls a style and is no sound, such as Interview, is left out, checked by a test
- [ ] An album is in one spot, and one artist does not fill a spot when there are others, checked by a test
- [ ] The white spots are on the map of styles without a name over another, and choosing one shows its albums and lights up what it is close to, checked by a test
- [ ] Without any details of missed albums the page says why it is empty, checked by a test
- [ ] It works with the keyboard, and fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

It is in the working version of [One record, one chance](one-record.md#how), and in the same pull request.

- **Not by the kinship of the map of styles.** That goes by your own albums alone, and a style on one of them is then close to whatever else is on that one: Smooth Jazz came out next to Big Band, and Klezmer next to Lo-Fi. With the missed albums in the count that is gone.
- **The place on the map** is found when the page is asked for, by `spots_on_map` in `analytics/styles.py`. The load knows nothing of the white spots.
- **It takes 0.3 seconds**, and is kept until something changes.

What it found in a collection of 1,412 albums, with the details of 1,473 missed ones: 26 white spots, among them Free Jazz (none, next to Post Bop and Modal), Krautrock (none, next to Experimental), Celtic (none, next to Folk Rock and Punk) and Honky Tonk (none, next to Country).
