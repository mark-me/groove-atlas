---
icon: lucide/moon-star
---

# An evening of records

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.15.0](../roadmap.md#v0150) | Done | [#342](https://github.com/mark-me/groove-atlas/issues/342) | [User guide](../../user/discover.md) · [Close to it](close-to-it.md) · [Connections along albums](along-albums.md) · [Keep playing](keep-playing.md) · [A new page for Discover](discover-page.md) |

## Why

The app knows which of your records are close to each other, and does not yet help to choose what to play. A start and an end are enough to make an evening of it: from Miles Davis to Portishead, along records you have.

**Find the way to…** looks for the shortest way between two artists, and goes along who played with whom. [Keep playing](keep-playing.md) has no end to go to.

## What you see

**Discover** has a second tab: **An evening**. You choose the artist to start with and the one to end with. Below that are seven records from your shelf in a row, each with what it has of the one before: someone who is on both, or a style they share.

![Seven records in a row, from an album by Miles Davis to one by Portishead, and above each what it has of the one before](../../images/sketches/an-evening.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Only records you have**, and not those by various artists. The first is by the artist you start with, and the last by the one you end with. Any album of theirs can be it.
- **Each is close to the one before**, by [Close to it](close-to-it.md): the ten closest of an album count, and the tie works both ways. A step needs a reason that can be said, so someone on both or a shared style.
- **Someone on both comes before a style**, and the closest before what is further away. Of all evenings it takes the one that is the best as a whole.
- **No artist is there twice**, also not under a group named after the same leader.
- **Seven records**, about five hours. When that does not work it tries six, eight, five and nine, in that order, and the page says how many it became.
- **The same two artists give the same evening**, until a load brings something new. The other way around can be another evening.
- **Nothing found**: the page says why, and offers to choose someone else. Most often an artist has only records that nothing is close to.
- **Before you choose**, there is an evening of today, between two of your artists with many albums. So the page is never empty, and you see what it does.
- **The artists are in the address**, so you can keep an evening or go back to it.
- **Choosing an artist** works as in **Find the way to…**, also when several share a name.
- **A record opens its page**, with its television.
- **On a phone** the records are below each other.
- **The tabs of Discover** are **What you miss**, with what is there now at the address it has, and **An evening**. The menu opens the first.
- **Too few records**, or a collection from before **Close to it**: the tab is not there.

## Not included

- **A place at Find the way to…**, which was the other variant: who looks for an evening of records does not look in the network.
- **Another evening** between the same two, and taking out one record. A good addition when it turns out to be missed.
- **Choosing how many records**, or for how many minutes.
- **Playing the evening** on the television by itself.
- **Records you do not have.**

## Done when

- [x] **Discover** has the tab **An evening**, which goes from one artist to the other in seven records, checked by a test
- [x] Every record says what it has of the one before, and no artist is there twice, checked by a test
- [x] When seven does not work it takes another number, and when nothing works it says why, checked by tests
- [x] It answers within a second or so with a real collection
- [x] The two artists are in the address
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it is built {#how}

- **No new load is needed** for who has `album_close` with ten albums, from v0.14.0. With the four of before it finds fewer evenings.
- **The search** goes step by step, and keeps the best 1,500 beginnings at each step. A beginning from where the end can no longer be reached is dropped at once.

| Tried with 120 pairs of artists, at random out of 735 | |
| ----------------------------------------------------- | --- |
| Seven records | 98 |
| Eight or nine | 11 |
| Nothing | 11, all with an artist that no tie leads to |
| Steps by someone on both | 56%, the others by a style |
| Time | 0.01 seconds as a rule, 0.2 at most. The first after a load or a start takes about 2 more, to read the collection |

With the ties in one direction only, as the mock-up had it, 17 of 30 pairs worked.
