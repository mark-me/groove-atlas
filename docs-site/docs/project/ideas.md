---
icon: lucide/lightbulb
---

# Ideas

What may come one day, and is not planned in a release yet.

Most of these use what a load already stores, and no page shows. Where one needs more, it says so.

## Discovering music

- **Nearly complete**: the artists of whom you miss only one or two releases, with what is missing. Singles are in that list too, so it first needs a way to tell them from albums.
- **Not for me**: hide a release from **Not in your collection**. It would be the first thing the app keeps that does not come from Discogs, so it needs a place that a load leaves alone.

## Looking at the collection

- **Genres and styles**: a page that counts your records and artists per genre and style. The queries are there, in `Genre_Styles`; no page uses them.
- **A map of the world**: how many of your records were pressed in each country. The country of each pressing is loaded. It comes close to what [D1](decisions.md#d1) rules out, a page that only repeats what Discogs shows, so that decision comes first.
- **Labels**: a page per label, with your records on it in the order of their catalogue number.

## Listening

- **From record to record**: start with a record and get the next one, tied to it by someone who plays on both. It uses the ties of [Connections](features/connections.md), and says each time what the tie is.
- **Play what is there**: the videos of a record or an artist one after the other, where a video now opens elsewhere by itself.

## Loading

- **Details of albums**: load the master releases themselves, so the app knows more of an album that is not in your collection. The code for it is started, in `ETLMaster`.
- **Keep the answers of Discogs**: store each answer as it came, with its address and the moment, in a DuckDB file next to `collection.db`. A load keeps only the fields that the app uses, so a feature that needs another field has to fetch everything again, which takes hours. From the stored answers the database could be built again without Discogs. It is best done before a feature that needs new fields, such as the details of albums. How large the file gets has to be measured.

    A data lake or Delta Lake is more than this needs. Those are for many writers, and for several programs that read the same files; here one worker writes and one app reads. A load already works in a copy and goes on after a stop ([D6](decisions.md#d6)). It would not load faster either, as the time goes into the number of requests that Discogs allows.

## Together with other apps

- **To Sleeve & Shelf**: a link from a record to its place there. Groove Atlas then still does not know where a record stands ([D1](decisions.md#d1)); it only knows the way to the app that does.
