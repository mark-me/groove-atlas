---
icon: lucide/archive
---

# Keep the answers of Discogs

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../roadmap.md#v090) | Planned | [#147](https://github.com/mark-me/groove-atlas/issues/147) | [Loading a collection](loading.md) · [Details of the albums you miss](album-details.md) · [D6](../decisions.md#d6) |

## Why

A load keeps only the fields that the app uses. A feature that needs another field has to ask Discogs for everything again, which takes hours. With the answers kept, the app can take that field from what it has.

## What you see

Nothing on the pages. In the data directory there is a second file, `answers.db`, next to `collection.db`. After an update that needs more from Discogs, the next load is shorter, as it finds most of it there.

## Rules

- **Each answer a load gets** is kept as it came, with its address and the moment.
- **The last one per address** is kept. A new answer takes the place of the old one.
- **It is kept as it comes in**, so a load that stops halfway has lost none ([D6](../decisions.md#d6)).
- **What changes at Discogs is still asked for**: prices, how many people have a release, and the list of your records. The answers are for what the app did not read before.
- **No secret is in it**: the login and the keys are not part of an answer that is kept, nor of its address.
- **The app does without it.** When the file is gone or cannot be read, the load says so in the log, starts a new one and goes on.
- **Only a load writes in it**, and no page reads it.
- **Pictures are not in it**, only their addresses.

## Not included

Earlier versions of an answer, a page to look through them, and making the whole database again without Discogs. That last one can follow, once the answers are there.

## Open questions

- How large does the file get with a collection of a thousand records? To be measured first, as it decides whether the answers are compressed, and whether some kinds are left out.
- Does it belong in the backup? It can be fetched again, but that takes hours.

## Done when

- [ ] Every answer of a load is in the file, checked by a test
- [ ] A load that is stopped and goes on keeps what it had, and one without the file works
- [ ] A test shows that no secret is in it
- [ ] The size and the time it adds to a load are measured, and are in the developer guide
- [ ] The guide says what the file is, and that it can be removed
