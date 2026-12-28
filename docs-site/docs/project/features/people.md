---
icon: lucide/mic-vocal
---

# The people behind your records

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.3.0](../roadmap.md#v030) | Planned | [#39](https://github.com/mark-me/groove-atlas/issues/39) | [Connections](connections.md) · [D5](../decisions.md#d5) |

## Why

The same drummer or producer can be on ten of your records without you knowing it. The credits are loaded, but someone without a record of their own in your collection has no page.

## What you see

**People** in the menu: who plays, sings, arranges, conducts or produces on several of your records, those on the most records first, with a search field. A person's page lists those records, and what they did on each. The page of a record names its people, each with a link.

## Rules

- **What counts** is what makes a tie in Connections: writing, recording, mastering and design do not ([D5](../decisions.md#d5)).
- **Several is two or more** records that are not under the person's own name.
- **Credits of a whole record and of single tracks** both count; a record counts once.
- **Someone who is an artist in your collection** has one page: the artist's page gets the list as an extra part.
- **A name without an artist at Discogs** is left out, as two people can have it.

## Not included

What the person did outside your collection: a load fetches that only for the artists of your records.

## Open questions

- Do the members of a band count for the records of that band? They would fill the top of the list. The proposal is to leave them out, and to count their work for others.

## Done when

- [ ] The list and the pages follow the roles of D5, checked by a test
- [ ] An artist of the collection has one page, not two
- [ ] A record's page leads to its people
