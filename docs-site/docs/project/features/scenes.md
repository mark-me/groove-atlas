---
icon: lucide/users-round
---

# Scenes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Done | [#206](https://github.com/mark-me/groove-atlas/issues/206) | [Connections](connections.md) · [The people behind your records](people.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [Close to it](close-to-it.md) · [D5](../decisions.md#d5) |

## Why

The same studio musicians can be behind records by five different artists, and no sleeve says so. **Connections** shows who is tied to whom, one at a time, and its communities are of all years together. Neither shows a group of people that kept finding each other for a few years.

In the trial it found, without knowing them, the players behind Aretha Franklin, Wilson Pickett and Dusty Springfield around 1970, and those of Nancy Sinatra, Simon & Garfunkel and The Mamas & The Papas a little earlier.

## What you see

**Connections** gets a third tab: **Scenes**. Each scene has the three people who are on the most of its albums as its name, the years it is mostly from, the artists it plays with, and the covers of your records.

Opening one shows its people as tracks on a tape, as on **People**: a block for each record, at its year. The tape has the twelve who are on the most of its albums, and everyone is below it. So you see who was there from the start, and who came later. Below it are its records, with who of the scene is on each.

The page of a person and of a record say which scene they belong to, with a link. A record can be in more than one, the largest first.

## Rules

- **Two people are tied** when they are on two or more of your albums together, by two or more artists, within eight years.
- **A scene** is at least four such people, on three or more albums with at least three of them on each, by three or more artists.
- **A band is no scene.** When more than 60% of the albums are by one artist, it is left out. A group counts as who it is named after, so "The Miles Davis Quintet" is Miles Davis.
- **Someone is in one scene at most**, the one with their strongest ties. An album can be in more than one.
- **Who counts** plays or sings, with `plays` of `roles.py`: a producer alone does not, as they would tie a whole label together. Groups are no people, and "Various", "No Artist" and "Unknown Artist" are nobody.
- **What does not count**: a compilation by "Various", an album with more than forty players, and one without a year.
- **The years** are those that the middle half of its albums is from. A later record with the same people is there, on the tape.
- **The year of an album** is the earliest known, so not that of a later pressing.
- **The order** is the most albums first. All of them are on the page: a large collection has some ten.
- **Its address** has the id of its first person, so it goes on working as long as they are. That of anyone else in it leads there.
- **No scene, no tab.** A collection of a few hundred records often has none.
- **It has no name of its own.** Discogs does not know that a group of studio musicians was called something, so the app does not either.

## Not included

Naming a scene yourself, scenes on records you do not have, and a scene around a studio or a label.

## Open questions

- **Who is not named.** Discogs named two or more players on 958 of the 1,412 albums in the trial. A line of text above the scenes says that one can be missing for that reason. Is that enough?
- **A scene with a very long line of albums**: in the trial the largest had 47 albums over most of a decade of jazz. Is that one scene, or should the largest be divided once more? Look at it on the page first.

## Done when

- [x] A band on its own records is no scene, and its members on those of others can be, checked by a test
- [x] People who are together on records years apart are not tied, checked by a test
- [x] The same collection gives the same scenes, checked by a test
- [x] Every person and record on the page of a scene leads to its page, and those lead back
- [x] Without a scene there is no tab, and an old address of one says that it is gone
- [x] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [x] The user guide and its screenshots show it

## How it works {#how}

How a load finds them, and what it stores, is in the developer guide: [The scenes](../../developer/discogs-etl.md#scenes).

| Tried on 1,412 albums | |
| --------------------- | --- |
| Scenes | 10, with 201 people on 132 albums |
| Without the rule on one artist | 17: the others were bands with guests |
| With at most half by one artist | 9 |
| Within 4, 6, 8 or 12 years | 9, 9, 10 and 10 |
| With 15 to 140 albums left out | 80% to all of the scenes are still there |
| In a part of 600 albums | 2 to 5 |
| In a part of 300 albums | mostly none |
| Time | 0.2 seconds |

### Building it {#build}

Two pull requests, after **Close to it**:

1. **The tab and the page of a scene** ([#211](https://github.com/mark-me/groove-atlas/issues/211)): built.
2. **The scene on the pages of a person and a record** ([#212](https://github.com/mark-me/groove-atlas/issues/212)), with a link: built.
