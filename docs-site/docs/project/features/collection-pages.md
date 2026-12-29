---
icon: lucide/radio
---

# A collection to wander through

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Done | [#175](https://github.com/mark-me/groove-atlas/issues/175) | [Artists](artists.md) · [Records](records.md) · [A menu that follows your questions](find-your-way.md) · [D1](../decisions.md#d1) |

## Why

Both pages open with five at random and the first ten by name, in boxes. With 1,500 records those ten are always the same, and the only other way in is one long list. Nothing on the pages says why a record is worth opening, or what the collection sounds like.

## What you see

Both tabs of **Collection** have the same three parts, with the search field above them.

- **Out of your collection today**: one record, or one artist, shown large. Next to a record are three ways on: someone who is on it and on how many others you have, what else you have from the same year, and what you miss by the artist. Next to an artist they are someone who is on their records and on those of others, a group they are in or share a member with, and what you miss by them. **Another one** picks another.
- **The tuner**: a radio dial. First you choose a genre, then the largest styles in it are the stations on the dial. **Down** and **Up** go to the next station, and **More styles** shows the smaller ones. It says how many records and artists you hear there, from which years, and which styles are often heard with it.
- **The covers**, or the faces, of that station, without boxes around them. **Show more** adds the next ones.

On **Artists**, the tuner also holds **the line-up** of the station: its artists as on the poster of a festival, a larger name for more records.

## Rules

- **Of today** means the same one all day, and another one the next. After **Another one** it is a random one.
- **A way on without an answer is left out**, such as nobody who plays on another record. A record or an artist with none of them is not chosen, unless all are like that.
- **The dial starts at Everything**: the whole collection, with its largest styles as stations.
- **A genre has at most eight stations** besides **All**, those with the most records. Styles with as many records are in the order of the alphabet. A smaller style that you choose is at the end of the dial.
- **The dial goes round**: after the last station comes the first.
- **The years** are those of the music, as in [Through the years](through-the-years.md).
- **A station within a genre** holds the records with that genre and that style. A record with several genres or styles is on each of their stations, so the numbers together can be more than the collection.
- **A record without a genre or style** is in **Everything**, and is found by searching.
- **Often heard with** names the two styles that share the most records with this one, within the genre.
- **On Artists the numbers count artists**, on **Records** they count records. Two copies of a record count as one.
- **The records of a station are in the order of their title**, its artists by how many of its records are by them.
- **The line-up** has at most thirteen names. Artists with as many records have a name of the same size. The first has a picture when nobody has as many. A station with fewer than three artists has no line-up, as its faces say the same.
- **The genre and the style are in the address**, so going back returns to the same station, and a station can be bookmarked.
- **Searching looks through the whole collection**, whichever station is on.
- **24 at a time**, so a large collection opens as fast as a small one. A picture is only fetched when it comes into view, which is why a phone needs no smaller number.
- **On a phone** the dial shows three stations: the one before, this one and the next.
- **Every station can be chosen with the keyboard**, says whether it is on, and works without JavaScript. The colour of a station is never the only sign. The needle does not move for who asked their device for less motion.
- **The lists of all artists and all records** go into these pages. Their addresses lead here.

## Not included

Arranging the records or saying where they stand ([D1](../decisions.md#d1)), choosing the order, playing the music of a station, and stations for a decade: **Figures** has the years.

## Open questions

None. It does not clash with [D1](../decisions.md#d1): the covers were there already, and what is new shows the music around them.

## Done when

- [x] Both tabs open with one of today, with only the ways on that have an answer, checked by a test
- [x] Every record with a genre can be reached through the tuner, checked by a test
- [x] The numbers of a station are those of what it shows, on both tabs, checked by a test
- [x] Searching finds a record that is not on the station
- [x] Going back returns to the same station
- [x] The old addresses of the lists still work, checked by a test
- [x] Both pages work on a screen of 360 pixels wide, and with only the keyboard
- [x] With 1,500 records a page opens within a tenth of a second, measured: 30 milliseconds more than before, for the one of today
- [x] The user guide and its screenshots show the new pages
