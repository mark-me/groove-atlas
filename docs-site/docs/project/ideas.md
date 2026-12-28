---
icon: lucide/lightbulb
---

# Ideas

What may come one day, and is not planned in a release yet.

Most of these use what a load already stores, and no page shows. Where one needs more, it says so.

## Discovering music

- **The best known you do not have**: one list over all your artists, where **Not in your collection** is now per artist. It could be narrowed to a genre or a decade.
- **Nearly complete**: the artists of whom you miss only one or two releases, with what is missing. Singles are in that list too, so it first needs a way to tell them from albums.
- **Also appears on**: the releases an artist only appears on, as a guest or on a compilation. They are loaded, and left out of **Not in your collection** on purpose; they could have a list of their own.
- **The people behind your records**: who plays, produces or arranges on several of your records, and on which. The credits are stored per record and per track. Such a person has no page when none of your records is by them, so this asks for a new kind of page.
- **Not for me**: hide a release from **Not in your collection**. It would be the first thing the app keeps that does not come from Discogs, so it needs a place that a load leaves alone.

## Looking at the collection

- **Genres and styles**: a page that counts your records and artists per genre and style. The queries are there, in `Genre_Styles`; no page uses them.
- **Labels**: a page per label, with your records on it in the order of their catalogue number.
- **Through the years**: your records by the year they came out, next to the year you added them. It shows which period you collect, and when that changed.
- **What the collection is worth**: a line over time. Each load adds the lowest, middle and highest value that Discogs estimates. The amounts are stored as text with their currency, so they have to be turned into numbers first.
- **Rare and wanted**: your records that few people have and many want, with the lowest price for which one is for sale. Those numbers are added at each load too.

## Listening

- **From record to record**: start with a record and get the next one, tied to it by someone who plays on both. It uses the ties of [Connections](features/connections.md), and says each time what the tie is.
- **Play what is there**: the videos of a record or an artist one after the other, where a video now opens elsewhere by itself.

## Loading

- **Details of albums**: load the master releases themselves, so the app knows more of an album that is not in your collection. The code for it is started, in `ETLMaster`.
- **Keep the answers of Discogs**: store each answer as it came, with its address and the moment, in a DuckDB file next to `collection.db`. A load keeps only the fields that the app uses, so a feature that needs another field has to fetch everything again, which takes hours. From the stored answers the database could be built again without Discogs. It is best done before a feature that needs new fields, such as the details of albums. How large the file gets has to be measured.

    A data lake or Delta Lake is more than this needs. Those are for many writers, and for several programs that read the same files; here one worker writes and one app reads. A load already works in a copy and goes on after a stop ([D6](decisions.md#d6)). It would not load faster either, as the time goes into the number of requests that Discogs allows.

- **Refresh the releases of an artist**: the list of what an artist made is as old as the first load of that artist, so a new album never shows up. A load could fetch again what is older than, say, a year, a part at a time.
- **Load by itself**: once a week, for instance. The [design](features/loading.md) leaves this out for now. It makes most sense together with the refresh above.
- **Say when a load is done**: a message to a phone, for example through ntfy, as a first load takes hours.

## Together with other apps

- **To Sleeve & Shelf**: a link from a record to its place there. Groove Atlas then still does not know where a record stands ([D1](decisions.md#d1)); it only knows the way to the app that does.
