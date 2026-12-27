---
icon: lucide/database-zap
---

# Loading from Discogs

A load copies the collection from the Discogs API into the database, and then derives what the pages need from it. The code is in `src/app_explorer/discogs_extractor/`.

!!! warning
    This is how the load is meant to run. It stops at its first step; [Known Issues](../project/known-issues.md#loading) lists each place where it fails.

## 🔄 The steps

The task `tasks.discogs_etl` works on a copy, so the pages keep their data until the load is done:

1. `ManageDB` copies `collection.db` to `collection_load.db`, and makes a backup.
2. `ETLCollection` extracts the collection into the copy.
3. `DiscogsDerive` adds the derived data.
4. `ManageDB` puts the copy in place of the database.

## 📥 Extracting

```mermaid
flowchart TB
    Collection["ETLCollection<br>value and items of the collection"]
    Release["ETLRelease<br>per item: the record"]
    Artist["ETLArtist<br>per artist on the record"]
    Collection --> Release --> Artist
```

- **Collection:** `collection_items` is made anew in each load. A row with the value of the collection is added each time.
- **Release:** its market data is added in each load; the rest is skipped when the record is in the database already.
- **Artist:** skipped when in the database already. Otherwise its profile, releases, images, aliases, groups, members and links are stored.

So a second load only fetches the details of what is new.

`ETLRelease` extends `ETLMaster`, which holds the parts that records and master releases share. Loading master releases themselves is not finished: `ETLMaster.master` is empty, and nothing starts it.

## 🧮 Deriving {#deriving}

| Class | Makes |
| ----- | ----- |
| `DeriveArtist` | On `artist`: whether it is a group, a thumbnail and the number of records; the table `artist_relations` |
| `DeriveRelease` | `role`: the roles in the credits, and which count as a tie between artists |
| `DeriveArtistNetwork` | A graph of artists, divided into communities with [igraph](https://python.igraph.org) |

`DeriveArtist` also has methods that make `group_membership` and the similarity tables. The artist pages need those tables, but no step of the load calls the methods.

No page uses the network.
