---
icon: lucide/disc-album
---

# Details of the albums you miss

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Planned | [#148](https://github.com/mark-me/groove-atlas/issues/148) | [The best known you do not have](best-known.md) · [Discover as a radar](discover-radar.md) · [Keep the answers of Discogs](keep-the-answers.md) |

## Why

Of an album you do not have, the app knows only what is in a list of Discogs: its title, its year and how many people have it. So the genre in **Discover** is that of the records you have by the artist. Who has one jazz record by someone finds all their other work under jazz too.

## What you see

In **Discover**, choosing a genre gives the albums that are of that genre themselves, in the list and in the radar.

## Rules

- **The ten best known** that you miss of each artist in your collection get their details: the genres, the styles, the tracks and the videos.
- **Not all of them**: a collection of 46 records already leads to 11,000 albums, which would add hours to a load.
- **Spread over the loads**: each load does a fixed number, the best known first, as with the [pictures of people](people-pictures.md).
- **Once per album.** One that has its details is not asked for again.
- **A release that came out in one version only** has no album at Discogs. Its details are those of the release.
- **An album without details** keeps the genre of the artist, as now. **Discover** says for how many that is.
- **A stop costs at most one album**, and the next load goes on where it was.
- **An album you buy** leaves **Discover** as before. Its details stay, and do no harm.

## Not included

Showing the tracks and videos: that is for [the page of an album you miss](album-you-miss.md). Albums beyond the ten best known of an artist.

## Done when

- [ ] A load fetches the details, best known first, and goes on after a stop, checked by a test
- [ ] The time it adds to a load is measured, and the number per load follows from it
- [ ] Discover and the radar use the genre of the album, and say for how many it is not known
- [ ] The code that was started for this, in `ETLMaster`, is finished or gone
