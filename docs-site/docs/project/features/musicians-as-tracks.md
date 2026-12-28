---
icon: lucide/audio-lines
---

# Musicians as tracks on a tape

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.5.0](../roadmap.md#v050) | Planned | [#100](https://github.com/mark-me/groove-atlas/issues/100) | [The people behind your records](people.md) · [Pictures of the people on your records](people-pictures.md) · [D5](../decisions.md#d5) · [What the pictures share](index.md#pictures) |

## Why

**People** is a table with a name, a number and a role. It does not show when someone was busy, or who met whom on which record.

## What you see

Above the list of **People**: a track per musician, as on a multitrack tape, with their picture, their name and what they mostly do. Each block on it is one of your records, at its year. Choosing a block marks everyone on that record, and shows its title with a link to its page. A name opens the page of the person.

## Rules

- **Who and which records** are those of the list: records of others, by the roles that count ([D5](../decisions.md#d5)).
- **The first twelve** of the list have a track. With a search, those are the first twelve that were found.
- **The year** is that of the music where it is known, and otherwise that of the pressing, as with [Through the years](through-the-years.md).
- **Several records in a year** share the width of that year, and none hides another.
- **A record without a year** has no block. The number behind the name counts it.
- **Everyone** is in the list below, with its pages.

## Not included

What someone did on records you do not have.

## Done when

- [ ] The blocks of a track are the records of the person's page, checked by a test
- [ ] Choosing a record marks all those on it, also with the keyboard
- [ ] It can be read on a phone
