---
icon: lucide/sparkles
---

# What you miss, in your own universe

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Planned | [#224](https://github.com/mark-me/groove-atlas/issues/224) | [Your collection as a universe](universe.md) · [Details of the albums you miss](album-details.md) · [A page for an album you miss](album-you-miss.md) · [Not for me](not-for-me.md) · [Close to it](close-to-it.md) |

## Why

**Discover** puts what most people have first. It does not say which of the albums you miss belongs with what you already love, and why.

## What you see

In an open galaxy, open circles are between your stars: albums you miss that belong there. Each is next to the albums of yours it is the most like.

Choosing one draws a line to those albums and shows a card: the title, the artist and the year, and for each of yours why, such as a player they share or their styles. The card leads to [the page of the album](album-you-miss.md), and has **Not for me**.

A switch turns them off. The overview of all galaxies has no open stars; the name of a galaxy says how many there are.

## Rules

- **Which albums**: those that you miss by an artist of your collection, as in **Discover**, and that have [their details](album-details.md). The page says for how many they are not there yet.
- **Where it goes**: to the galaxy, and the group in it, with which it has the strongest ties by people and by style, worked out as for an album of yours.
- **Which ones are shown**: at most twelve per galaxy, those that fit best with albums by *others*. How much it is like the other albums of the same artist does not count, as you know that already.
- **One per artist**, and a group counts as who it is named after.
- **Hidden is hidden**: what is **Not for me** is no open star, and the next one takes its place.
- **Any version counts** as having it ([D4](../decisions.md#d4)). One that you buy becomes a star with the next load.
- **An open circle** is what you do not have, as in [the other pictures](index.md#pictures), so the difference is not in the colour alone.
- **They move nothing**: your own stars are where they are without them.
- **The list** below the picture has them per galaxy, with what they belong with.

## Not included

Albums by artists you have nothing of, prices, and learning from what you hide.

## Open questions

- **Who is on it** follows from the tracks: Discogs has no other credits for an album you miss. In the trial that made hardly any difference. Is that so for rock too, where tracks name fewer people? Look at it on the page first.

## Done when

- [x] A missed album is as alike to yours as it would be when you had it, checked by a test
- [ ] Nothing that you have, or that is hidden with **Not for me**, is an open star, checked by a test
- [ ] Every open star says which albums of yours it belongs with, and why
- [ ] It says for how many albums the details are not there yet
- [x] The time and memory it adds to a load are measured
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

How the load finds their place is in the developer guide: [Where the albums you miss belong](../../developer/discogs-etl.md#open-stars).

The app cannot be tried on what it does not have yet, so 280 albums of the collection were left out, as if they were missed, with only what Discogs tells about a missed album.

| What is known of an album | In the right galaxy |
| ------------------------- | ------------------- |
| The artist, the styles, and who is on the tracks | 96% |
| All its credits | 97% |
| Only the styles | 83% |
| Only the artist | 78% |
| Going by where most albums of the artist are | 74% |

The right galaxy is the one the album had when nothing was left out, so it helped to make it: with albums that really are new it can be a little less. That someone will like what is shown is not measured, as only the owner can say so. With 7,000 missed albums it took 1.7 seconds and 530 MB, that of the universe included.

What the sketch found out about drawing it: an open star is at the free place nearest to the middle of the albums it belongs with, found by going around in circles 3 units apart. A place is free at 9.6 units from a star and 14 from another open one. For that the stars have to be 1.75 times as far apart as in the overview, which an open galaxy does anyway.

### Building it {#build}

Two pull requests:

1. **Find a place for them** ([#225](https://github.com/mark-me/groove-atlas/issues/225)), done: [Where the albums you miss belong](../../developer/discogs-etl.md#open-stars).
2. **Show them** ([#226](https://github.com/mark-me/groove-atlas/issues/226)), after **Not for me** and the open galaxy. What is hidden is left out when the page is made, and then the first twelve are taken.
