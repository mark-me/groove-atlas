---
icon: lucide/user-round
---

# A new page for a person

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Done | [#184](https://github.com/mark-me/groove-atlas/issues/184) | [The people behind your records](people.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [Everything an artist made](artist-work.md) · [D5](../decisions.md#d5) |

## Why

The page of someone who plays on your records is a picture next to a list in a box. It does not say what they mostly do, and it ends there: nothing leads to who they play with.

## What you see

- **The opener** of [the new pages of the collection](collection-pages.md): the picture, on how many of your records by others they are, what they mostly do, between which years, and the groups they are also in. Its buttons lead to **Connections** and to Discogs.
- **On your records by others**: the covers of those records, with what they did, the title, the artist and the year below each.
- **With their own groups**: the same for the records of a group they are in, or under another name of theirs.
- **Often together with**: the people who are on the most of these records with them, with their picture and on how many.

## Rules

- **Which records and which roles** are those of the page now, with the rules of [the people behind your records](people.md) and [D5](../decisions.md#d5).
- **What they mostly do** names at most three roles, those on the most records first. Every role on a record is with its cover.
- **The years** are those of the music on the page, as on [the tape](musicians-as-tracks.md), and not those of the pressings. A record without a year does not count for them, and comes last in its part.
- **The covers** are in the order of the year. **Show more** adds the next ones after 24, on a phone after 12.
- **Also in** names the groups that Discogs gives them and that you have a record of, each with a link, and how many records you have of them together. It says nothing about when.
- **Often together with** counts all records on the page, their own groups included. It has at most six people, who are on two or more of them.
- **A part without anything is left out**, such as someone who is only on the records of their own group.
- **Someone who is an artist in your collection** keeps one page, that of the artist, as now.
- **Someone without a picture** gets the standard one, until [a load has fetched it](people-pictures.md).

## Not included

What they did outside your collection, a text about them, and **Often together with** on the page of an artist.

## Open questions

None. It comes after [the new pages of the collection](collection-pages.md), which make the opener.

## Done when

- [x] Every record and every role of the page now is on the new one, checked by a test
- [x] **Often together with** has the right people and numbers, checked by a test
- [x] Someone with one record, without a year or without a picture has a page without empty parts, checked by a test
- [x] It works on a screen of 360 pixels wide, and with only the keyboard
- [x] The user guide shows the new page
