---
icon: lucide/disc-3
---

# Which side?

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../roadmap.md#v0240) | Planned | [#456](https://github.com/mark-me/groove-atlas/issues/456) | [How long do you have?](how-long.md) · [A new page for a record](record-page.md) · [The same song by others](same-song.md) · [Who plays on this side](on-this-side.md) · [D1](../decisions.md#d1) |

## Why

You do not play a record, you play a side. [How long do you have?](how-long.md) has one side as a choice, but only goes by the time. What is on that side is what you choose it for: one long piece to sink into, or songs you know.

## What you see

In **How long?**, **One side** gives one side at a time instead of three records. Above it you choose what it should be: **One long piece**, **Songs you know by others**, **Short songs** or **Anything**. You see the side as a record, whose it is, why it is this one, how long it takes and what is on it. **Another side** gives the next.

![Side A of Is That All There Is? by Peggy Lee as a record with a ring for each track, and next to it why it is this one, the tracks with their lengths, and the button Another side](../../images/sketches/which-side.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its cover is blurred.

## Rules

- **The kinds**:

| Kind | What it is | Sides | The reason |
| ---- | ---------- | ----- | ---------- |
| One long piece | One or two tracks, of which one takes ten minutes or more | 55 | "The whole side is one piece", or "Blue Train takes 10:40 of it" |
| Songs you know by others | Three tracks or more, and six in ten, are on albums by others too | 133 | "You have 3 of its 5 songs by others too" |
| Short songs | Seven tracks or more | 240 | "8 songs in 21 minutes" |
| Anything | Any side | 1,525 | "5 songs, 19 minutes" |

- **A side is of vinyl**, and takes between 10 and 31 minutes. Shorter is a single, and longer most often a mistake at Discogs.
- **It no longer has to fit twenty minutes.** How long it takes is there with each side. In the tried collection 642 sides take longer than that, and could not come up before.
- **Only with every length**, as all of **How long?**. 1,133 sides in the tried collection have a track without one.
- **Your own pressing**, as there.
- **Another side** is of another record, by someone else when there is one. None comes back until you have had them all.
- **A kind without any side** is not there to choose. It opens with the first that is.
- **The side is in the address**, with its record. So you can go back to it, and the page is the same when you reload it.
- **A track that others have** says on how many more albums, with a link to [the song](same-song.md).
- **The name of the record leads to it**, where the side can be turned and its videos are.

## Not included

- **Keeping which side you played.** See [D1](../decisions.md#d1) and [A record you may have forgotten](forgotten-record.md).
- **"Another band on the other side".** It was tried. Too often it only meant that Discogs names everyone on the one side, and nobody on the other.
- **Shelves with many sides at once**, one for each kind. That was tried too: you put on one side, so one is enough.
- **Adding a side to a [set](sets.md)**, which goes by the track.

## Done when

- [ ] Each kind has only sides that are it, checked by a test
- [ ] The reason says what is true of that side, checked by a test
- [ ] **Another side** gives one of another record, and none twice until all were there, checked by a test
- [ ] A kind that no side fits is not there to choose, checked by a test
- [ ] The other times of **How long?** work as before, checked by a test
- [ ] The side is in the address, checked by a test
- [ ] It works without JavaScript and with the keyboard, and fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

No new load is needed. `HowLong` has the sides of each album with their lengths already. The songs by others are in `song_track`, by the place of a track (`qty_others`).

- **`side_of` and the rings are in `turntable.py`.** Draw the record with what the page of a record uses, without the arm.
- **The address** keeps `time=side`, and gets the kind, the release and the side. An address without them leads to one at random. `without=` has those that were there, as it does now.
- **The other times** stay as they are, with three records.
- **What [How long do you have?](how-long.md) says of one side** changes with this: update that page and the user guide.
