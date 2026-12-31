---
icon: lucide/users-round
---

# The line-up of a band

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Done | [#320](https://github.com/mark-me/groove-atlas/issues/320) | [User guide](../../user/collection.md#who-played) · [An artist as a solar system](solar-system.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [The page of an artist in parts](artist-page-in-parts.md) · [D5](../decisions.md#d5) |

## Why

The page of a band has its members, and not who played when. Yet that is often what makes one album different from the next.

## What you see

The page of a band has a part **Who played when**. Its albums stand next to each other in the order of the music, with the members below. A filled block means that someone plays on that album. Choosing one says what they play there, and leads to the record.

![The albums of a band from 1984 to 2024 next to each other, and below them a row for each member with a yellow block at the albums they play on](../../images/sketches/line-up.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Who plays on an album** follows from its credits, with [D5](../decisions.md#d5). Only producing it does not count here. All your pressings of the album count together, as one can have more credits than another.
- **Members** are those that Discogs gives the band. Who is on none of these albums is named below the picture. Guests are on the page of the record.
- **An album without credits for any member** is hatched, and the text says that Discogs does not have them. An empty block next to filled ones means that they are not in the credits, and the page does not say that someone had left.
- **Only albums, no singles**: a record with five tracks or more. Among the records of the band in the picture, every single has at most four and every album at least seven.
- **A compilation is left out** when Wikidata calls it one, for who has [that turned on](nearly-complete.md#rules). Otherwise it is there, as the app cannot tell.
- **An album is there once** ([D4](../decisions.md#d4)), at the year of the music. One without a year comes last.
- **The order of the members** is that of their first album here, and then by how many they are on.
- **Someone you can open** is a link, to their page as an artist or a person.
- **It needs something to say**: at least three albums with credits for a member, and at least two different line-ups. Otherwise the part is left out. Before leaving out singles, 37 bands of the tried collection have that.
- **Many members**: the twelve on the most albums are shown, and a button shows the others. An orchestra can have over a hundred.
- **On a small screen** the picture moves sideways, and the names stay in sight.
- **For who does not see it**, it is a table, with the album and the instruments in words. The colour is never the only sign.

## Not included

- **The family tree**, which was the other variant. Of 26 bands with five albums or more, 16 would have an empty one: the other groups of a member are only known when that member has records in the collection. And Discogs does not say which group came first.
- **When someone joined or left**, which Discogs does not say.
- **The same for someone alone** with a changing band.

## How it is built {#how}

- **No new load is needed.** It uses `artist_members`, the credits of a record and of its tracks, `plays` in `roles.py`, and `release_tracks`. A line without a position is a heading, and no track.
- **It is a part of the page of an artist**, after the solar system, with a **?** of its own.

## Done when

- [x] The page of a band has the part by the rules above, checked by a test
- [x] An album without credits is hatched, a single is not there, and two pressings are one album, checked by a test
- [x] A band with one line-up, and one with fewer than three albums with credits, do not have it, checked by a test
- [x] It works with the keyboard, as a table for a screen reader, and on a screen of 360 pixels wide
- [x] The user guide describes it, and the **?** opens that
