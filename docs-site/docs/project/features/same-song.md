---
icon: lucide/music
---

# The same song by others

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.17.0](../roadmap.md#v0170) | Done | [#365](https://github.com/mark-me/groove-atlas/issues/365) | [A new page for a record](record-page.md) · [An evening of records](an-evening.md) · [D1](../decisions.md#d1) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

Hearing the same song by someone else is one of the best reasons to take a second record off the shelf. No page of the app is about songs: it knows albums, artists and people. That you have "Summertime" by 22 artists is nowhere to be seen.

## What you see

- **On the page of a record**, behind a track that you also have by others: **on 19 more**, the number of your albums by others that have it. Choose it to open the song.
- **The page of a song**: its title, who wrote it, and a list of your versions from old to new. Each has the year, the cover, the artist and the album, the place on the record and the length, and a button for its video when there is one.
- **Songs**, a tab of **Discover**: a field to search for a title, and below it the songs that you have by the most artists.

![The page of My Funny Valentine: a list of fourteen albums from old to new, each with its year, cover, artist and place on the record. Four have a known writer, the others are below The same title](../../images/sketches/same-song.webp){ loading=lazy }

![The tracks of Porgy & Bess by Ella Fitzgerald and Louis Armstrong, with on 19 more behind Summertime](../../images/sketches/same-song-tracks.webp){ loading=lazy }

The pictures are mock-ups with a real collection, and their covers are blurred.

## Rules

- **The same song** is the same title, and a writer in common. "My Girl" by Otis Redding is that of Smokey Robinson; another song with that title is another song, with a page of its own.
- **The same title** leaves out what is in brackets, such as "(Live)", and does not mind capitals, accents and punctuation.
- **Writers are compared by their last names.** At Discogs "Rodgers & Hart" is someone else than Richard Rodgers and Lorenz Hart, and "George & Ira Gershwin" than either of them. The page names each writer once: not "Rodgers & Hart, Lorenz Hart and Richard Rodgers", as the picture still does.
- **When Discogs does not say who wrote a track**, a writer that is named with the whole record counts too. Without that it is below the others, under **The same title**, with the reason. It is not left out: most often it is the same song.
- **When a title has several songs**, versions without a writer are with none of them, but on a page of their own.
- **By two artists at least.** A group and its leader are one artist, as elsewhere in the app, and so are the names of one person. An artist who has it on five live albums is no reason for a page.
- **Any version of an album** is one ([D4](../decisions.md#d4)), and an album is there once, also with two takes of the song.
- **From old to new** goes by the year of the album. That can be long after the recording, as with a live album that came out later. The page says so.
- **Records by various artists** are not in it: a load does not keep who plays which track there.
- **A track without versions by others** has nothing behind it. Other albums by the same artist do not count there; the page of the song does show them.
- **What is no song** is left out: "Untitled", "Intro", "Medley" and the like, and a heading between the tracks.
- **A writer makes no tie.** This is about songs and leaves the network as it is ([D5](../decisions.md#d5)).

## Not included

- **Versions that you do not have.** The app has no tracks of most of those, and it is about [your collection](../decisions.md#d1).
- **An evening of one song.** The videos open one by one.
- **A line of years with covers.** It was tried: it is nicer to look at, but takes a click for each version, and gets full with many from the same years.
- **Who sampled whom.**

## Done when

- [x] A song has all albums that have it, by the rules above, checked by a test
- [x] Two songs with one title have a page each, checked by a test
- [x] A pair of writers and each of them by themselves are the same writers, checked by a test
- [x] What has only the title in common is apart, and says why, checked by a test
- [x] The page of a record leads to its songs, and **Songs** finds a title
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

A load has everything already: the tracks in `release_tracks` and who wrote them in `release_track_artists`. Working it out at the end of a load, with the other things that are derived, keeps the page of a record fast. It then comes with the next load.

| Tried on 1,412 albums, before it was built | |
| --------------------- | --- |
| Songs by two artists or more | 2,052 |
| By three or more | 714 |
| Of those, with two artists or more who share a writer | 339 |
| Of those, without any writer | 263 |
| Titles by three artists or more that turned out to be several songs | 26 |
| Albums with at least one song by others | 986 |

Before writers were compared by last name, 42 titles were divided, among them "My Funny Valentine" and "All The Things You Are", which are one song each.

As built, it finds 945 songs in that collection, in three seconds, and 801 albums have one by others. The first number above is higher, as it also counted titles that only one artist has, on an album by two, and different songs with the same title.
