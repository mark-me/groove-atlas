---
icon: lucide/audio-lines
---

# Musicians as tracks on a tape

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.5.0](../roadmap.md#v050) | Done | [#100](https://github.com/mark-me/groove-atlas/issues/100) | [User guide](../../user/exploring.md#people) · [The people behind your records](people.md) · [Pictures of the people on your records](people-pictures.md) · [D5](../decisions.md#d5) · [What the pictures share](index.md#pictures) |

## Why

**People** was a table with a name, a number and a role. It did not show when someone was busy, or who met whom on which record.

## What you see

Above the list of **People**: a track per musician, as on a multitrack tape, with their picture, their name and what they mostly do. Each block on it is one of your records, at its year. Choosing a block marks everyone on that record, and shows its title with a link to its page. A name opens the page of the person.

## Rules

- **Who and which records** are those of the list: records of others, by the roles that count ([D5](../decisions.md#d5)).
- **The first twelve** of the list have a track. With a search, those are the first twelve that were found.
- **The year** is that of the music where it is known, and otherwise that of the pressing, as with [Through the years](through-the-years.md).
- **Several records in a year** are next to each other, and none hides another. A year without any is narrow, but there.
- **A record has the same place on each track**, so those who are on it together are above each other.
- **With many records** the tape moves sideways and the names stay in view.
- **With the keyboard** the tape is one stop. The arrows go along a track and to the next one, and Enter chooses.
- **A record without a year** has no block. The number in the list counts it, and the page says how many there are.
- **Everyone** is in the list below, with its pages.

## Not included

What someone did on records you do not have.

## Done when

- [x] The blocks of a track are the records of the person's page, checked by a test
- [x] Choosing a record marks all those on it, also with the keyboard
- [x] It can be read on a phone
