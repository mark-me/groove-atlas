---
icon: lucide/archive
---

# Keep the answers of Discogs

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../changelog.md#v090) | Released | [#147](https://github.com/mark-me/groove-atlas/issues/147) | [User guide](../../user/installation.md#storage) · [Loading a collection](loading.md) · [Details of the albums you miss](album-details.md) · [D6](../decisions.md#d6) |

## Why

A load kept only the fields that the app uses. A feature that needed another field had to ask Discogs for everything again, which takes hours. With the answers kept, the app can take that field from what it has.

## What you see

Nothing on the pages. In the data directory there is a second file, `answers.db`, next to `collection.db`.

It fills load by load. The answers about your records are in it after one load, as each load asks for all of those. Those about the artists come with new artists, and with the fifty lists that a load refreshes. It matters most for what is asked for only once, such as the [details of the albums you miss](album-details.md).

## Rules

- **Each answer a load gets** is kept as it came, with its address and the moment.
- **The last one per address** is kept. A new answer takes the place of the old one.
- **It is kept as it comes in**, so a load that stops halfway has lost none ([D6](../decisions.md#d6)). Only a power cut can cost the last few.
- **What changes at Discogs is still asked for**: prices, how many people have a release, and the list of your records. The answers are for what the app did not read before.
- **No secret is in it**: the login and the keys are not part of an answer that is kept, nor of its address. Your name at Discogs is, as it is in the address of your collection.
- **Only a real answer** is kept: an error of Discogs leaves the one before it.
- **The app does without it.** When the file is gone or damaged, the load starts a new one. When nothing can be kept, it says so in the log and goes on.
- **Only a load writes in it**, and no page reads it.
- **It is not in the backup.** Each backup would be so much larger, and the app does without it.
- **Pictures are not in it**, only their addresses.

## Not included

Reading the answers back: that comes with the first feature that needs it. Earlier versions of an answer, a page to look through them, and making the whole database again without Discogs.

## Open questions

- How large does the file get with a collection of a thousand records? The log of a load says so. It decides whether some kinds of answers are left out.

## Done when

- [x] Every answer of a load is in the file, checked by a test
- [x] A load that is stopped and goes on keeps what it had, and one without the file works
- [x] A test shows that no secret is in it
- [ ] The size and the time it adds to a load are measured, and are in the developer guide
- [x] The guide says what the file is, and that it can be removed
