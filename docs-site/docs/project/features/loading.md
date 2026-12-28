---
icon: lucide/database-zap
---

# Loading a collection

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.1.0](../changelog.md#v010) | Released | — | [User guide](../../user/connect-discogs.md) · [Loading from Discogs](../../developer/discogs-etl.md) · [D2](../decisions.md#d2) · [D6](../decisions.md#d6) |

## Why

The pages need more than Discogs gives at once: every record, its artists, and all that those artists released. Fetching that takes hours, so it is done once and kept.

## What you see

The settings page connects the app to Discogs, starts a load and [shows how far it is](loading-page.md). The [user guide](../../user/connect-discogs.md) describes it.

## Rules

- **The old collection stays** on the pages until the new one is complete, also when a load fails.
- **After an interruption**, such as a restart of the computer or the app, a load goes on by itself, with the artist where it was. When it is cut off again and again, it waits after five times.
- **After an error**, the load waits: the button says **Continue**. By itself it would run into the same error again and again.
- **A later load** fetches only the details of records and artists that are new. The market data of each record is added every time, and the oldest lists of what an artist released are [refreshed](refresh-artists.md). A part of the [pictures of people](people-pictures.md) that are missing comes in as well.
- **A record that is gone** from the collection at Discogs is gone from the lists after the next load.
- **A record that Discogs cannot give** is skipped. It is in the lists, but has no page. The next load tries again.
- **When Discogs does not answer**, the load tries again for about a quarter of an hour before it stops with an error.
- **Only the app's own page** starts a load; a page elsewhere cannot.
- **One load at a time**: starting a second one shows the first.
- **Before each new load** the database is copied to a backup.

## Not included

Choosing a part of the collection to load. Starting each week by itself is [a feature of its own](scheduled-load.md).
