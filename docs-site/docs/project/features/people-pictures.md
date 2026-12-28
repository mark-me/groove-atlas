---
icon: lucide/image
---

# Pictures of the people on your records

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.5.0](../roadmap.md#v050) | Planned | [#95](https://github.com/mark-me/groove-atlas/issues/95) | [The people behind your records](people.md) · [Refresh the releases of an artist](refresh-artists.md) · [D6](../decisions.md#d6) |

## Why

A face says more than a name in a long list. The app has a picture of the artists of your records, but of hardly anyone else on them, so **People** is a list of names only.

## What you see

A small round picture before each name in **People** and with the people on the page of a record, and a large one on the page of a person. They come in over several loads, those on the most of your records first.

## Rules

- **For whom**: everyone in the list of **People**, so who is on two or more of your records by others.
- **A part at a time**: up to a fixed number of people per load, so a load does not take hours again. It takes one question to Discogs per person.
- **Until then**, the small picture that Discogs gives with a member, a group or another name counts, if there is one. Otherwise there is a standard one.
- **Which picture** is as with [artists](artists.md): the primary one, or another when there is no primary one.
- **Someone without a picture at Discogs** is remembered, or they would be asked for in every load.
- **After a stop**, the load does not fetch again what it has ([D6](../decisions.md#d6)). When Discogs does not answer during this step, the load finishes without the rest.
- **A person stays a person**: a picture does not make someone an artist of your collection, with a page or a list of releases of their own.

## Not included

The profile and the releases of a person, and refreshing a picture that is there.

## Open questions

- How many people per load? The proposal is 200: a few minutes more for each load.
- Does Discogs give a small picture with the credits of a record? Then most of the pictures in the lists need no question of their own.

## Done when

- [ ] The list of **People**, the page of a person and the page of a record show the pictures that are there
- [ ] A later load fetches a part of those that are missing, and a test stops it halfway without losing any or asking twice
- [ ] Someone without a picture at Discogs has a standard one, and is not asked for in every load
