---
icon: lucide/disc-album
---

# A new page for a record

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Done | [#177](https://github.com/mark-me/groove-atlas/issues/177) | [Records](records.md) · [A collection to wander through](collection-pages.md) · [The people behind your records](people.md) · [D1](../decisions.md#d1) · [D5](../decisions.md#d5) |

## Why

The page of a record is a large cover next to a list that folds open, one part at a time. It opens at the artist, whose name you knew already. Who plays on it, the tracks and the videos stay hidden until you look for them, and nothing leads to another record.

## What you see

The opener of [the new page of the collection](collection-pages.md) goes on here, with everything below it in view:

- **The opener**: the cover with the record coming out of it, the title, the artists, the year, the format, and the label with its catalogue number. Then its genres and styles, since when you have it, how many people have it and want it, a button for its videos and one that opens it at Discogs.
- **Who plays on it, and where else you hear them**: each person with their picture and what they do, and next to it the covers of your other records they are on.
- **The turntable**: one side of the record, with a ring for each track that is wider when the track is longer. The tracks of that side are next to it. Choosing one, in the list or on the record, moves the arm to it and offers its video. **Turn to side B** shows the other side.
- **Sounds like it, from your collection**: other records of yours that share its styles.
- **You miss by** the artist: the best known albums you do not have.

## Rules

- **A part without anything is left out**, and so is a fact that Discogs does not have.
- **A genre or style** leads to its station on the tuner. Coming from a station, there is a way back to it.
- **The people** are those of the page now, with the roles of [D5](../decisions.md#d5). Who is on most of your other records comes first. The page shows eight of them, on a phone four, and a button shows them all.
- **Their other records** leave out those by the artist of this page, as they would be the same for every member. At most four covers are shown, with the number of the rest, which leads to the page of the person.
- **A side** follows from the position that Discogs gives a track, such as `A1`. A record with more than two sides has a button for each. When no track has a side, as on a CD, there is one disc and nothing to turn. The discs of a set of CDs turn as sides do.
- **The name of a part**, such as a suite, is in the list between the tracks, without a ring.
- **Without JavaScript** every side and everyone on the record is shown.
- **Without the length of every track of a side**, its rings are equally wide, and the page says that the lengths are not known.
- **A side with more than 20 tracks** has only the list, as its rings would be too thin to choose.
- **A video belongs to a track** when the title of the track is in the title of the video. The videos that belong to no track are in a list below the turntable, so none gets lost. When two tracks fit, the longest title wins.
- **A video** opens on the site where it is hosted, as now.
- **Sounds like it** has at most six records by other artists: first those that share the most styles, then those closest in year. A record without styles has none.
- **You miss by** follows [the best known you do not have](best-known.md), for the first artist of the record, with at most three. "Various" has none.
- **With two copies**, the page says since when you have the first one, and that there are two.
- **The turntable stands still** for who asked their device for less motion. The list holds everything the picture does, and works with the keyboard.
- **A record that Discogs could not give** says "Not found", as now.

## Not included

Playing a video on the page itself, prices, where the record stands ([D1](../decisions.md#d1)), and who plays on which track: the load keeps the people per record.

## Open questions

None. The opener is shared with [the new pages of the collection](collection-pages.md), so that feature came first.

## Done when

- [x] Everything of the page now can be seen without folding anything open
- [x] The people have their other records next to them, without those by the same artist, checked by a test
- [x] The tracks are on the right side, for a record, a set of two and a CD, checked by a test
- [x] Every video is on the page once, with its track or in the list, checked by a test
- [x] Every track can be chosen with the keyboard, and the list is complete without the picture
- [x] A record without lengths, videos, styles or people has a page without empty parts, checked by a test
- [x] It works on a screen of 360 pixels wide
- [x] The user guide and its screenshot show the new page
