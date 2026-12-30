---
icon: lucide/route
---

# The career of an artist or a person

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Done | [#222](https://github.com/mark-me/groove-atlas/issues/222) | [Your collection as a universe](universe.md) · [Scenes](scenes.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [A new page for a person](person-page.md) |

## Why

The page of a person has their records by year. It does not say that a bass player went back and forth between singers and small jazz groups for thirty years.

## What you see

The page of an artist and that of a person get a part **Through the galaxies**: a track for each galaxy they played in, with a block for each album of yours they are on, at its year. A track is named after whom they played with there, such as "PJ Harvey, John Parish", with the galaxy in small letters below it. So you see at once who stayed in one corner, who went from one to the next, and who went back and forth.

Choosing a block shows a card with:

- **What they did** on that album, such as "Drums, Percussion".
- **Why it is in that galaxy**: who is on many other albums there, and which styles it shares, with how many.
- A link to the record.

The galaxy below the name of a track opens it, with their albums lit up. The [scene](scenes.md) they belong to is at the top of the page.

## Rules

- **Who has it**: someone on five or more albums with a year, with two or more of them in each of two galaxies. Everyone else has no such part.
- **The order** of the tracks is that of the middle year of their albums, so a move runs from the top left to the bottom right.
- **The albums by one artist stay together**, in the galaxy that has most of them. A band whose albums have different styles at Discogs is one job, not two. The card of an album that is in another galaxy says that it is here with the others by that artist.
- **Someone's own albums** are where they are, as those show how their own music changed. A group that is named after them counts as their own.
- **A track is named after artists**, never after its galaxy: that has the names of two artists who need not have anything to do with this person. When most of it is their own, it starts with "Their own albums".
- **The reason** names at most two people, each on three or more others there, and two styles. The person it is about is no reason, and neither is a group named after them. When nothing is left, the card says that Discogs says too little about the album.
- **Without a role** at Discogs, the card says that they made the album.
- **A galaxy with one album** has a track too, once there are two real ones.
- **Which albums count** is as in [the universe](universe.md): what they made, and where they play, sing, arrange, conduct or produce ([D5](../decisions.md#d5)). Albums with more than forty people do not count.
- **An album is there once**, at the earliest year that is known. One without a year is not on it, and the page says how many that are.
- **It is about your records.** The page says so: an empty stretch is one you have no album of, not one in which nothing was made.
- **It draws no conclusion**, such as "moved from this to that". In the trial that was right hardly more often than by chance.
- **After everything is divided again**, the tracks follow the new galaxies.

## Not included

Albums you do not have, the career of a band next to those of its members, and comparing two people.

## Open questions

None.

## Done when

- [x] Each galaxy has a track, in the order of the years, checked by a test
- [x] Who is on too few albums, or in one galaxy, has no such part on their page, checked by a test
- [x] The albums by one artist are on one track, except someone's own, checked by a test
- [x] Every block says what they did, and why it is there or that it is not known
- [x] Every block leads to a record, and every track to its galaxy
- [x] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [x] The guides and the screenshots show it

## How it works {#how}

How the albums are divided over the tracks is in the developer guide: [Someone's career](../../developer/web-app.md#career).

| Tried on 1,412 albums | |
| --------------------- | --- |
| People and artists with a career | 54, of whom 25 have a record of their own in the collection |
| In three galaxies or more | 12 |
| Without keeping the albums by one artist together | 75, of whom 51 had one artist on two tracks |
| Albums on the tracks | 547, all with what they did, and 538 with a reason |
| "Moved", as a sentence | tried on those 75: 20, and 14 with the years shuffled. So it is not in the design |

The owner found out why the albums by one artist have to stay together. A drummer of Nick Cave & The Bad Seeds seemed to have a tie with Tindersticks and PJ Harvey. They are on none of those albums: three of the band were in the galaxy with that name, only because Discogs calls them Indie Rock.
