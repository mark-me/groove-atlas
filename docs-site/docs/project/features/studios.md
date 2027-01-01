---
icon: lucide/mic
---

# Where a record was recorded

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.19.0](../roadmap.md#v0190) | Done | [#389](https://github.com/mark-me/groove-atlas/issues/389) | [Where your music comes from](places.md) · [A new page for a record](record-page.md) · [The people behind the sound and the look](makers.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

Fourteen albums of one collection were made in the same room in Englewood Cliffs, and ten in a hall by the Wall in Berlin. A studio has a sound, and people choose records by it. The app names who recorded a record, but not where.

## What you see

- **On the page of a record**: where it was recorded, and where it was mixed. Each name leads to the page of that studio.
- **The page of a studio**: your albums that were recorded there, in the order of the music, and below them those that were only mixed there.
- **Made in the same room**, on **Places**: a card for each of the studios with the most of your albums, with covers, and how many more were only mixed there.

![Six cards of studios, the first Van Gelder Studio in Englewood Cliffs with 14 albums, and below them the page of that studio with its albums from 1960 on](../../images/sketches/studios.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Recorded there** is what Discogs calls "Recorded At", "Engineered At", "Produced At", "Overdubbed At" and "Tracking At". **Mixed there** is "Mixed At" and "Remixed At". Mastering is not in it: that is seldom why a record sounds as a room.
- **A hall counts too.** Discogs makes no difference between a studio and Carnegie Hall, and the page does not guess.
- **A studio is what Discogs makes it.** Van Gelder is there twice, as he moved from Hackensack to Englewood Cliffs. "Metropolis Studios" and "Metropolis Audio" are two as well, and the app does not make them one.
- **An album can have several**, and is then with each of them. The page does not say which track is from where.
- **An album counts once** ([D4](../decisions.md#d4)), and has the studios of all your pressings.
- **On Places** are the studios with two albums or more, those with the most albums first. Twelve are shown, each with up to five covers, and a button shows the others. A studio with one album is found from the page of a record.
- **It says what is missing.** For more than half of the albums Discogs has no studio. The page gives the number.
- **It makes no ties**: having used the same room is no playing together ([D5](../decisions.md#d5)).
- **Before the next load** the parts are not there, and **Places** says that the next load brings them.
- **It does not need Wikidata**, so it is also there when the places of the artists are turned off.

## Not included

- **The studios on the map.** Of the 702 in the tried collection, 64 have a place at Wikidata, and those have 141 of the 1,412 albums. The map would mostly show what is missing.
- **The studios as lines through the years.** It was tried: most have only a few albums, and then a line says little.
- **When it was recorded.** Some notes of Discogs say so, in free text: a day was found for 112 of 1,483 records.
- **Albums you do not have.**

## Done when

- [x] A load stores the studios of each record, and one that is stopped and goes on has them all, checked by a test
- [x] Recorded and only mixed are apart, and an album counts once for each studio, checked by a test
- [x] With a database from before this load, the pages work and say what to do, checked by a test
- [x] The page of a record leads to its studios
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

Discogs gives it with each release, under `companies`. A load asks for all your releases anyway, so it takes no request more, and the first load after the update has everything. They are in `release_companies`, with the release, the number and name of the company, and what it did. Each load replaces them, also for a record that it has already. [The pressing plants](plants.md) come from the same table.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Albums with where they were recorded | 548 |
| Studios and halls | 702 |
| With two albums or more | 176 |
| With three or more | 68 |
