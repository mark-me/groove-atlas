---
icon: lucide/disc-2
---

# One record, one chance

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.21.0](../roadmap.md#v0210) | Planned | [#437](https://github.com/mark-me/groove-atlas/issues/437) | [White spots](white-spots.md) · [A new page for Discover](discover-page.md) · [Nearly complete](nearly-complete.md) · [Details of the albums you miss](album-details.md) · [Your wantlist in Discover](wantlist.md) · [Not for me](not-for-me.md) |

## Why

Of most artists in a collection there is one album: 427 of them in a collection of 1,412 albums. Most stay alone, and some deserve a second. [Nearly complete](nearly-complete.md) is about the artists you have a lot of, and **Discover** puts what most people have first. Neither says for whom a second record is the next step.

## What you see

**Discover** gets a tab **Where next?**, between **What you miss** and **In the shop**. It opens with **One record, one chance**: your one album small, the one to look for large, and why.

![Artists in two columns. Each has the cover of the one album there is, a larger one to look for, and reasons such as "You know Carole King, Jeff Barry on it"](../../images/sketches/one-record.webp){ loading=lazy }

On a phone they are below each other:

![The same on a phone, one artist below the other](../../images/sketches/one-record-phone.webp){ loading=lazy width=300 }

The pictures are of a working trial with a real collection. The covers are blurred.

## Rules

- **Who is in it**: artists with one album in your collection, whichever pressings of it ([D4](../decisions.md#d4)). All names of an artist count together, and a group counts as who it is named after. So Jimi Hendrix and The Jimi Hendrix Experience are two albums by one.
- **Which album**: the one on your wantlist, or else the one that most people have.
- **No single, and no collection of old songs.** Discogs does not say which those are, so it goes by the number of tracks, five at least, and by words in the title such as "best of", "greatest" and "anthology". What is on your wantlist is there whatever it is.
- **Why** is next to it, and only what is true:

| Reason | Says |
| ------ | ---- |
| It is on your wantlist | "On your wantlist" |
| You gave yours four stars or five at Discogs | "You gave yours 5 stars" |
| The title of yours says that it is a collection of old songs | "Yours is a collection of their songs" |
| People on it are on records of yours by others | "You know Carole King, Jeff Barry on it" |
| More people have it than yours | "13,280 people have it, and 3,084 have yours" |

- **Without a reason** an artist is not in it.
- **The order**: the most reasons first, then what is on your wantlist, and then who has people on it of whom you have the most records.
- **Ten artists** are shown, and a line opens the others, fifty in all.
- **An album by two of these artists** is there once. The other gets the next one.
- **Only albums with [their details](album-details.md)**, or on your wantlist, as the number of tracks and the people come from those. The page says of how many artists there are none yet. Each load fetches more.
- **Not for me** takes an album away, and the next one of the artist comes in its place.

## Not included

- **What people think of an album.** Discogs gives a rating for each pressing, not for an album, and a load does not ask for it of what you miss. How many people have it is what there is.
- **Studio albums only.** The app asks Wikidata about artists of whom you have three albums or more ([D11](../decisions.md#d11)). For these it would be some four hundred artists more in a load, so a live album can be suggested.
- **Artists of whom you have no album**: that is for [Explore from your own records](explorer.md).

## Done when

- [ ] An artist with one album under all their names is in it, and one with two is not, checked by a test
- [ ] The album is the one on the wantlist, or else the best known that is no single and no collection of old songs, checked by a test
- [ ] Each reason is there when it is true, and the most reasons go first, checked by a test
- [ ] **Not for me** gives the next album of the artist, checked by a test
- [ ] Without any details of missed albums the page says why it is empty, checked by a test
- [ ] It works with the keyboard, and fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

There is a working version of this and of [White spots](white-spots.md), with tests and both guides, made on the code of v0.20.0. It is not in this repository: the owner has it, as a patch. Start from that. The two are one pull request, as they share the page.

| Part | Does |
| ---- | ---- |
| `analytics/second_record.py` | Who has one album, which second one, and why |
| `analytics/white_spots.py` | The white spots |
| `templates/discover/next.html`, `static/css/next.css` | The page, with the rows of **Nearly complete** |
| `/where_next` in `app.py`, and the tab in `navigation.py` | The address |

- **No new load and no new table.** It reads what a load stores, and keeps the answer until something changes.
- **Choose the album first, and only then ask who is on it.** Asking for all albums with details took 5 seconds, and this 1.3.
- **The best known album, and not the one with the most people you know.** That gave albums full of session players: a late one instead of "Thriller".

What it found in a collection of 1,412 albums, with the details of 1,473 missed ones: of the 427 artists, 173 had an album with details, and 152 a reason to get one.
