---
icon: lucide/sparkles
---

# Did you know?

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.20.0](../roadmap.md#v0200) | Done | [#398](https://github.com/mark-me/groove-atlas/issues/398) | [A new first page](home-page.md) · [A record you may have forgotten](forgotten-record.md) · [The same song by others](same-song.md) · [Duos](duos.md) · [D1](../decisions.md#d1) |

## Why

The app knows things about your collection that you do not: that you have a song by eleven artists, or that two men played together for six of them. Each is on a page that you have to open with that question in mind. Nobody asks a question they do not have.

## What you see

On **Home**, one sentence about your own collection, with the covers it is about. **Show me** opens the page where it comes from. **Another one** gives another. Tomorrow there is a new one by itself.

A few from a real collection:

- You have "Night And Day" by eleven artists.
- "Philly" Joe Jones and Paul Chambers played together for six of your artists.
- 24 of your records come from CBS, Haarlem, all pressed between 1972 and 1989.
- Eight of your records are picture discs.

![A card that says that Philly Joe Jones and Paul Chambers played together for six of your artists, with the buttons Show me and Another one and four covers](../../images/sketches/did-you-know.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **It is about what you have**, never about what you miss or should buy.
- **It is always true, and can be checked**: **Show me** leads to the page that shows the same number.
- **Only what stands out** is a find. Each kind has its own lowest number:

| Kind | A find when |
| ---- | ----------- |
| A song | six artists or more have it, and it is on your records by three or more |
| A studio | four of your albums or more were recorded there |
| An instrument | it is on 4 to 15 of your albums: rare enough to be special. Singing and the like are none |
| A duo | they are on [Duos](duos.md) |
| Someone who plays on your records | on albums by six others or more, and no record under their own name |
| A pressing plant | six of your records or more, all with a year and from before 2000 |
| A special pressing | four of your records or more have the same thing out of the ordinary: a picture disc, a mistake, an etching or music on one side only, or a promo |

- **Someone in a band you have can be a find too**, as the sentence says "under their own name". Leaving out members of bands was tried, and left one of 28: nearly every jazz musician is in a group.
- **The same all day**, on every device. The day decides which it is, so nothing has to be kept.
- **Not the same kind two days in a row**, as long as there are others.
- **Another one** is of another kind, as long as there is one.
- **They come round again** when all have been there. New records change the list.
- **Without the load of v0.19.0** there are none about studios, plants and special pressings.
- **With fewer than ten finds** the card is not there. A small collection would see the same few.
- **Prices and value** are not in it: **Home** may be on a screen that others see.

## Not included

- **Facts from elsewhere**, about an artist or an album. The app knows only what Discogs says about your records.
- **Sentences written by a language model.** Each kind has a fixed sentence.
- **Keeping which you have seen.**
- **One line below the search**, without covers. It was tried, and is soon overlooked.

## Done when

- [x] Each kind has its lowest number, and gives the same number as the page it leads to, checked by a test
- [x] The find of a day is the same all day, and another the next day, checked by a test
- [x] One, two and many are written right for each kind, checked by a test
- [x] With too few finds, and with a database from before v0.19.0, **Home** works, checked by a test
- [x] **Home** does not become slower by it
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

No new load is needed. `analytics/did_you_know.py` takes the numbers from what the pages count themselves, so a find and its page cannot differ. All finds are made once for each load and kept in memory; the day is the place in their order. That takes a second or so, so the first visit to **Home** after a load does not wait for it: the page asks for the card once it is there.

On a collection of 1,412 albums there are 214, enough for seven months: 75 songs, 43 studios, 41 duos, 37 instruments, 10 people, 4 pressing plants and 4 special pressings. Each was compared with its page.
