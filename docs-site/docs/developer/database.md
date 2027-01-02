---
icon: lucide/database
---

# Database

One DuckDB file, `collection.db`. The tables a load fills are in `discogs_extractor/schema.py`, without keys or constraints. The relations below are the ones the queries use.

## 💿 Records

```mermaid
erDiagram
    collection_items ||--|| release : "id_release"
    release ||--o{ release_artists : ""
    release ||--o{ release_credits : ""
    release ||--o{ release_labels : ""
    release ||--o{ release_formats : ""
    release ||--o{ release_genres : ""
    release ||--o{ release_styles : ""
    release ||--o{ release_tracks : ""
    release ||--o{ release_track_artists : ""
    release ||--o{ release_videos : ""
    release ||--o{ release_companies : ""
    release ||--o{ release_stats : "one per load"
```

`collection_value` stands apart: one row per load, with the number of records and their lowest, median and highest value.

`collection_copies` keeps which copies there were at each load, with the moment each was added, as `collection_items` only has those of the last one. Its `dt_loaded` is that of the same load in `collection_value`.

`release_formats` has what is special about a pressing: `terms` are the fixed terms of Discogs, in one text, and `about` its free text, in which the colour and the weight are. `app_explorer/vinyl.py` reads both. They are empty in a row from before they were kept.

`release_companies` has who did something for a record and is no artist, such as a studio. `role` is what Discogs calls it, for example "Recorded At" or "Pressed By", and `id_company` is a number among the labels of Discogs.

`release_stats.currency` is the one of the price. It is empty for a record that is not for sale, and in rows from before it was kept: those are in the currency of the account at Discogs.

`load_version` stands apart, with one row: the version of the app that began the last load. One that goes on after a stop keeps the version it began with.

`load_done` stands apart too, with what the last load has finished: see [Going on after a stop](discogs-etl.md#resume).

## 🎤 Artists

```mermaid
erDiagram
    artist ||--o{ release_artists : "id_artist"
    artist ||--o{ artist_images : ""
    artist ||--o{ artist_urls : ""
    artist ||--o{ artist_masters : ""
    artist ||--o{ artist_aliases : "id_alias"
    artist ||--o{ artist_members : "id_member"
    artist ||--o{ artist_groups : "id_group"
```

In `artist_aliases`, `artist_members` and `artist_groups`, `id_artist` is the artist the row was found with, and the other id is who it points at.

`artist.dt_releases_asked` is when Discogs last answered for `artist_masters`, also when it had nothing. A load goes by it to choose [which lists to refresh](discogs-etl.md#refresh). From when a list itself is, is in `artist_masters.dt_loaded`.

`artist_place` has where an artist comes from, for [who turned that on](discogs-etl.md#places): `how` is `born` or `formed`, `id_place` the number of the place at Wikidata, and `country` a code of two letters. An artist of whom only the country is known has that alone, and one of whom nothing is known has a row with `dt_asked` only, so they are not asked for in each load.

`album_kind` has what kind of album a master of an artist is, by [the same switch](discogs-etl.md#kinds): `studio`, `compilation`, `live`, `soundtrack`, `remix`, `video`, `single`, `ep` or `other`. An artist without an album at Wikidata has a row with `dt_asked` only.

`label_album` has the studio albums of [the labels that are turned on](discogs-etl.md#labels), a row for each artist of each. `qty_articles` is how many languages of Wikipedia have an article about it. A label without an album at Wikidata has a row with `dt_asked` only.

`artist_images` also has the images of people on the records who have no row in `artist`. `picture_asked` holds [who was asked for](discogs-etl.md#pictures), so someone without a picture is not asked for in every load.

`wantlist` has the versions on the wantlist of the account at the last load. `id_master` is empty for one without an album at Discogs. `name_artist` has all who it is by in one text, for the albums by artists who are in no other table. `year` and `url_thumb` are those of the version. `sql_wanted` in `app_explorer/missing.py` makes it the albums that are wanted.

`album` has [what is missing and was asked for](discogs-etl.md#albums), with its details in `album_genres`, `album_styles`, `album_tracks`, `album_track_artists` and `album_videos`. Their `type` and `id_album` together are the `type` and `id_master` of `artist_masters`. **Discover** reads `album_genres`, and [the page of an album](../user/discover.md#album) all of them. Its `url_cover` is empty for what was fetched before that column was there; the page then has the small picture of `artist_masters`.

## 🧮 Derived tables

| Table | Holds | Used by |
| ----- | ----- | ------- |
| `artist_similarity_genres`, `artist_similarity_styles` | How alike two artists are, by shared genres and styles | **Similar artists** |
| `same_artist` | The names that count as another name of the same artist (`id_one`), which is the one on the most albums. Not those that count as themselves | [The rules](discogs-etl.md#same-artist) for who plays with whom |
| `artist_vertex` | The artists in the network, with the number of their records | **Connections** |
| `artist_edge` | The ties between them: a row per kind and record, the lower id first | **Connections** |
| `album_close` | Per record the albums that are the closest to it, with the people and styles they share | **Close to it**, **Keep playing** and **An evening** |
| `album_place` | Per album its galaxy, its group, and its place in that from the middle. `id_album` is the master, or minus the release without one; a loose one has no galaxy | [The galaxies](../user/galaxies.md#galaxies) |
| `galaxy` | The galaxies, and with an `id_group` their groups: artists, styles, years and size | [The galaxies](../user/galaxies.md#galaxies) |
| `galaxy_line` | The lines from an album that ties two galaxies, one per album at the other end | [The galaxies](../user/galaxies.md#galaxies) |
| `open_star` | The missed albums that fit best in each galaxy, with their group. `type` and `id_album` as in `album`, `place` 0 fits best | [The galaxies](../user/galaxies.md#open-stars) |
| `open_star_next` | Per open star the albums of the collection it belongs with (`id_other`, as in `album_place`), with the people and styles they share | As `open_star` |
| `style_place` | Where each style is on the map, and the number of its albums | [Styles](../user/connections.md#styles) |
| `style_line` | The styles that are the closest family, and how much | [Styles](../user/connections.md#styles) |
| `scene` | The scenes, with their size and the years of the middle half of their albums. `id_scene` is the id of their first person | [Scenes](../user/connections.md#scenes) |
| `scene_person` | Who is in a scene, those on the most of its albums first | [Scenes](../user/connections.md#scenes) |
| `scene_album` | The albums of a scene by year, each with who of it is on that | [Scenes](../user/connections.md#scenes) |
| `family` | The band families, with their number of albums and the size of the map. `id_family` is the id of their first artist | [Families](../user/connections.md#families) |
| `family_artist` | The artists of a family, those with the most albums first, with their albums by year and their place on the map | [Families](../user/connections.md#families) |
| `family_person` | Who ties artists of a family, and where they are on the map | [Families](../user/connections.md#families) |
| `family_tie` | On which albums of an artist a person of the family plays | [Families](../user/connections.md#families) |
| `song` | The songs by more than one artist, with who wrote them (a name on each line), and the title as it is compared. `key` is what their address has | [Songs](../user/play.md#songs) |
| `song_track` | The tracks that are one of those songs, on every pressing. `place` is that among the tracks of the release, `is_shown` the one that stands for its album | [Songs](../user/play.md#songs) |
| `star` | The artists in the explorer, yours first (`nth`): with how many records of theirs you have, how many of your artists they are tied to, their year, their genre and their place. `id_star` follows from the name | The explorer |
| `star_person` | Who can be on an album there, with the star that is their own. Of who only plays on your records that is none | The explorer |
| `star_album` | The albums there, each at one star, by the `type` and the id at Discogs | The explorer |
| `star_tie` | Who is on an album at the star of someone else, and as what (`kind`) | The explorer |

How they are made is in [Loading from Discogs](discogs-etl.md#deriving).

## 🔌 Connections

`DBStorage` shares one connection pool per file within a process. When it sees that a load has put a new file in place, it closes the old one and opens the new one. While a page still reads the old one everyone gets that, as DuckDB has one database per path in a process: opened again, it would be the old one under the new name.

It opens each file with the optimizer `join_filter_pushdown` of DuckDB off. With it, a query with several joins can end now and then in an internal error, as one thread reads a filter while another changes it.
