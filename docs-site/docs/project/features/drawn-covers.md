---
icon: lucide/image
---

# A drawn cover

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Planned | [#268](https://github.com/mark-me/groove-atlas/issues/268) | [The look of the app](look.md) · [Details of the albums you miss](album-details.md) |

## Why

An album without a cover has the same grey record as every other one. In a row of covers they cannot be told apart.

## What you see

A drawing in the style of the fifties: rings, boomerangs, a starburst or waves. The colours go by the genre, and the rest by the number of the album. So an album has the same cover each time and on every page, and two next to each other differ.

## Rules

- **Only when Discogs has no cover.** One that is there but cannot be fetched is not replaced.
- **It does not pretend to be the real one**: there is no title on it, and the name stays below it.
- **What you miss** keeps its dashed line around the cover.
- **A genre without colours of its own**, or an album of which the genre is not known, gets those of the app.
- **A screen reader** hears nothing about it, as with other covers next to a name.
- **It is made by the app** from the genre and the number, and not stored.

## Not included

Faces for people without a picture, a cover of your own, and drawings by artificial intelligence.

## Open questions

- **Is it worth its place in v0.12.0?** In the collection it was planned for, none of the 1,483 records is without a cover, so it would only show with albums you miss. Of all versions in the lists of its artists 1.8 percent has none.

## Done when

- [ ] The same album has the same cover on each page and after a load, checked by a test
- [ ] Every place that showed the grey record shows the drawn cover, checked by a test
- [ ] It has no text and no address that comes from Discogs in it, checked by a test
