---
icon: lucide/database-zap
---

# Loading from Discogs

A load copies the collection from the Discogs API into the database, and then derives what the pages need from it. The code is in `src/app_explorer/discogs_extractor/`.

## 🔄 The steps

The task `tasks.discogs_etl` works on a copy, so the pages keep their data until the load is done:

1. `ManageDB` copies `collection.db` to `collection_load.db`, and makes a backup.
2. `ETLCollection` extracts the collection into the copy.
3. `DiscogsDerive` adds the derived data.
4. `ManageDB` moves the copy to the place of the database, in one step.

When a step fails or the worker stops, the database stays as it was, and the next load goes on in the unfinished copy.

## ⏯️ Going on after a stop {#resume}

The copy says for itself what is in it, so a load can stop at any moment:

- **What this load has finished** is in the table `load_done`: `collection_value`, and `release <id>` for each record. A part that is in it is skipped, without asking Discogs. The list of records is always read again.
- **A release or an artist is complete** when it has its row in `release` or `artist`, as that is stored last. Without that row, what is there of it is removed and fetched again.

So a stop costs at most the work on one artist. A record that Discogs could not give is not in `load_done`, and is tried again.

`ManageDB` makes the copy under the name `collection_load_new.db`, and gives it its real name once it is whole and has an empty `load_done`. A leftover without that table, or one that cannot be read, is replaced by a new copy. When another process has it open, the load fails and the leftover stays.

Each load runs in a new process of the worker (`worker_max_tasks_per_child`). After an internal error, DuckDB refuses to open the file again in the process where it happened.

## 📥 Extracting

`schema.py` makes the tables first, and adds columns that an older database lacks, so each has its columns whatever the collection holds.

```mermaid
flowchart TB
    Collection["ETLCollection<br>value and items of the collection"]
    Release["ETLRelease<br>per item: the record"]
    Artist["ETLArtist<br>per artist on the record"]
    Collection --> Release --> Artist
```

- **Collection:** `collection_items` is made anew in each load. A row with the value of the collection is added each time.
- **Release:** when Discogs cannot give it, the error is logged and the load goes on. Its market data is added in each load; the rest is skipped when the record is in the database already. Its artists are always looked at, so one that Discogs could not give before gets another chance.
- **Artist:** skipped when in the database already. Otherwise its profile, releases, images, aliases, groups, members and links are stored. The releases of "Various" are left out: there is no end to them.

So a second load only fetches the details of what is new.

`ETLRelease` extends `ETLMaster`, which holds the parts that records and master releases share. Loading master releases themselves is not finished: `ETLMaster.master` is empty, and nothing starts it.

## 🧮 Deriving {#deriving}

In this order, as the ties between artists use the roles:

| Class | Makes |
| ----- | ----- |
| `DeriveRelease` | `role`: the roles in the credits, and which count as a tie between artists |
| `DeriveArtist` | On `artist`: whether it is a group, a thumbnail and the number of records. The tables `artist_relations`, `group_membership` and the two for similarity |
| `DeriveArtistNetwork` | The network behind [Connections](../user/exploring.md#connections): `artist_vertex`, `artist_edge` and `artist_community` |

### The network of artists {#network}

The points are the artists with a record in the collection, and those outside it who tie them together:

- who is a member, group or other name of at least two artists in the collection;
- who plays on five records or more, of more than one artist (`MUSICIAN_RECORDS`).

"Various" is never a point, as it would tie artists that have nothing in common.

| `relation_type` | Two artists are tied when |
| --------------- | ------------------------- |
| `name` | One is another name of the other |
| `member` | One is or was a member of the other |
| `together` | A record of the collection is by both |
| `credit` | One is credited on a record of the other, unless they are a member or another name of it |

`roles.py` decides which credits count: playing, singing, arranging, conducting and producing do; writing, recording, mastering and design do not.

[igraph](https://python.igraph.org) then divides the artists into communities, with more ties inside than to others, using the fast greedy method. A community is named after its three most central artists, those in the collection first. igraph also works out where each artist is drawn, as doing that in the browser would hold up the page. With 1,100 artists the network takes about six seconds. The same collection gives the same network.
