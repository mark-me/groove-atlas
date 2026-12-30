---
icon: lucide/search-check
---

# Who turns up on records by others

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Planned | [#274](https://github.com/mark-me/groove-atlas/issues/274) | [The people behind your records](people.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) |

## Why

The tape on **People** is full of blocks, and only after choosing one does it show what it is for. And who searches for a singer they have fifty records of can read that nobody has that name: the list is about records by others, and those are all their own.

## What you see

- **A title that says what it is**: Who turns up on records by different artists.
- **The tape begins with an example**: one album is chosen, with its cover and who of the twelve are on it together. So you see that blocks above each other are the same album.
- **The search finds everyone** on your records. Who is not in the list is below it, with the reason and a link: "Ida Marlowe is on 12 of your records: 11 of their own or their groups, 1 by someone else."

## Rules

- **The example** is the album that most of the twelve are on together, and of those the oldest. When no two are on one album, nothing is chosen, and the sentence of before is there.
- **Choosing another block** replaces the example, as now.
- **Who is in the list** does not change: on two or more records by others, with what counts in [D5](../decisions.md#d5).
- **The reason** is one of three: only on their own records, on one by others, or only for work that does not count, such as writing.
- **The search shows who is in the list first**, and at most ten of the others.
- **The link** goes to the page of the person or the artist. Who has none is named without one.
- **What is said is "their"**, as Discogs does not say how someone wants to be called.

## Not included

Counting songwriters: that is what [D5](../decisions.md#d5) rules out. More than twelve tracks on the tape.

## Done when

- [ ] A search for an artist who is only on their own records says so, checked by a test, and so for the other two reasons
- [ ] The page opens with an album on which two or more of the twelve are, checked by a test
- [ ] It works without scripts, with the keyboard and on a screen of 360 pixels wide
- [ ] The guide explains the tape with the same example
