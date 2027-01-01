---
icon: lucide/pen-line
---

# Who wrote your music

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../roadmap.md#v0240) | Planned | [#455](https://github.com/mark-me/groove-atlas/issues/455) | [The same song by others](same-song.md) · [The people behind the sound and the look](makers.md) · [A new page for a person](person-page.md) · [Search from every page](search-everywhere.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

The app knows who plays on your records, and who made their sound and their look. Who wrote the songs is on [the page of a song](same-song.md) only, and leads nowhere. In one collection George Gershwin was recorded by 50 artists and Cole Porter by 30, and nothing says so. Someone who likes a song often likes what else its writer made.

## What you see

**Songs**, under **Play**, gets a choice at the top: **By title**, as it is now, and **By writer**. That has a card for each writer, as a shelf of songbooks: the name, the songs of theirs you have by the most artists, by how many artists of yours, and four covers. A field searches for a name.

![Twelve cards, each with the name of a writer, three of their songs and how many more, by how many artists, and four small covers](../../images/sketches/writers.webp){ loading=lazy }

Choosing one leads to the page that person has already, which gets a part **Songs they wrote**. Each song has its title, on how many of your albums it is and between which years, and the covers of those from old to new.

![The songs of Cole Porter on the records of a collection: a row for each song with its title, the years and the covers of the albums that have it](../../images/sketches/writer-songs.webp){ loading=lazy }

On the page of a song, the names of its writers become links. That is the other way in, with [the search](search-everywhere.md).

The pictures are mock-ups with a real collection, and their covers are blurred.

## Rules

### Who is a writer

- **It lists, it does not tie.** [D5](../decisions.md#d5) stays as it is: writing puts nobody in the network, in a scene or in a galaxy.
- **Who wrote the music or the words**, as `wrote` in `roles.py` has it for the songs. Who wrote what a track borrows from did not write it.
- **"Traditional" is nobody**, as "Various" is. A writer without a number at Discogs is left out too: 86 names in the tried collection.
- **All names of someone are one person**, as elsewhere.
- **A pair at Discogs is two people when that is certain.** "Rodgers & Hart" has a number of its own, next to those of Richard Rodgers and Lorenz Hart. Its songs are then with both, and it has no card. It is certain when each of the two is also named by themselves with a song that the pair has too. Otherwise it stays one name, such as "Lennon-McCartney" in the tried collection.

### By writer

- **How many artists** are those of your albums with their songs, without the writer and the groups they are in.
- **In the list is who was recorded by two other artists or more**, the one with the most first, then the one with the most songs. It shows 60, as the songs do.
- **Searching finds the others too**, from one song.
- **Three songs on a card**: those by the most artists. The covers are of four different artists.
- **Two cards can look alike**, such as those of Richard Rodgers and Lorenz Hart. They wrote together, so that is right.

### The songs they wrote

- **Someone without records of their own** has all their songs there, and is a person: a writer who plays on nothing gets a page too, as who works behind the desk has. Without a picture, as a load fetches none.
- **Someone you have records by** has only the songs that others recorded, under **Their songs by others**. The 115 songs that Nick Cave wrote for his own records are those records.
- **The title** is that of [the same song](same-song.md): without what is in brackets, and not minding capitals and accents.
- **The title leads to the page of the song** when there is one, and else to the record.
- **Only versions of which Discogs says who wrote them.** The page of the song has the others, under **The same title**. So "Summertime" has 9 albums here, and more there.
- **When it is only known for the whole record** that they wrote something on it, a line says on how many albums. There is no song to name.
- **Songs by the most artists come first**, then by title. It shows twelve, and a button shows the rest.
- **The years are of the albums**, as on the page of a song, and not when the song was written.

## Not included

- **A writer in the network**, or as a way in [the explorer](explorer.md).
- **When a song was written**, and the first version of it. Discogs does not know.
- **Songs that you do not have.**
- **Publishers**, and who translated the words.
- **A page for each writer of "Traditional".**
- **The same by artist**, so a card for each singer with the songs by this writer. It was tried: here the songs are what it is about.

## Done when

- [ ] A writer is there for each song that Discogs says they wrote, and a song with two writers is with both, checked by a test
- [ ] An album counts once, whichever pressings there are, and an artist under two names or with their own group is one, checked by a test
- [ ] A pair such as "Rodgers & Hart" is with both, and one such as "Hayes & Porter" stays a pair without a song they share by name, checked by a test
- [ ] "Traditional" is no writer, checked by a test
- [ ] An artist of yours has the part on their own page, with only the songs that others recorded, checked by a test
- [ ] The network, the scenes and the galaxies are the same as before, checked by a test
- [ ] It works without JavaScript and with the keyboard, and fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

No new load is needed. `release_track_artists` says who wrote a track, by its position, and `release_credits` who wrote something on the record. A new part of `analytics/` reads them, next to `songs.py`.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Tracks, and those with a known writer | 18,254 and 5,758 |
| Writers of a track | 2,964 |
| Recorded by two other artists or more | 723, of whom 92 are an artist of yours too |
| By five or more, by ten or more | 160 and 51 |
| Writers that are only named with a whole record | 291 |
| Songs | 7,845, of which 1,030 by several artists |

- **Keep the answer until the next load**, with `keep`. Working it all out took 2.8 seconds in a trial that was not made to be fast, so look at the time: the page has to be there at once. When it stays too slow it belongs at the end of a load, next to `derive_songs`. With [New after an update, without a load](new-without-a-load.md), in the same release, that takes no load either.
- **Take the tracks of an album from all its pressings together**, and count the album once.
- **Do not split a pair by the last name alone.** That made Cole Porter a writer of "Soul Man", by way of "Hayes & Porter", and gave songs by George Gershwin to Don George. "Courtney Taylor-Taylor" is one person. The song in common solved all of these, and left 10 pairs that are two people.
- **In "George & Ira Gershwin"** the first one has the last name of the second.
- **The part on the page** is as **Behind the sound and the look** of [the makers](makers.md), in the same two places: `person.html` and the page of an artist.
