---
icon: lucide/database-zap
---

# Loading from Discogs

A load copies the collection from the Discogs API into the database, and then derives what the pages need from it. The code is in `src/app_explorer/discogs_extractor/`.

## 🔄 The steps {#the-steps}

The task `tasks.discogs_etl` works on a copy, so the pages keep their data until the load is done:

```mermaid
flowchart TB
    Button(["Start or Continue"]) --> Running{{"Load running?"}}
    Running -->|yes| Show["Show its progress"]
    Running -->|no| Copy{{"Unfinished copy?"}}
    Copy -->|no| New["Back up the database,<br>then make the copy"]
    Copy -->|yes| Extract["Extract into the copy"]
    New --> Extract
    Extract --> Derive["Derive the rest"]
    Derive --> Replace["Copy replaces<br>the database"]
    Extract -.->|error or stop| Kept["Database unchanged,<br>copy stays"]
    Derive -.->|error or stop| Kept
```

`ManageDB` copies `collection.db` to `collection_load.db`, and in the end moves that to the place of the database, in one step. `ETLCollection` extracts and `DiscogsDerive` derives. After an error or a stop, the next load goes on in the unfinished copy.

The backup comes before the copy, as a load that finds a copy does not make one. A backup gets its name once it is whole, so half of one never looks like a backup. Only then does `Backups` in `utils/backups.py` remove the ones there are [too many of](../user/settings.md#backups).

`ManageDB.room` says whether the disk has room for both. Without it the load raises `NoRoomError` before it makes either, and the owner gets a message of its own. The settings page asks the same before it starts a load. A load that goes on has its copy already, so it is not asked.

The first load has no database to copy or back up, and starts with an empty one.

## ⏯️ Going on after a stop {#resume}

The copy says for itself what is in it, so a load can stop at any moment:

- **What this load has finished** is in the table `load_done`: `collection_value`, `release <id>` for each record, `artist <id>` for each artist that is new, `refresh <id>` for each list that was refreshed, `picture <id>` for each person who was asked for, and `album <type> <id>` for each album that was. A part that is in it is skipped, without asking Discogs. The list of records is always read again.
- **A release or an artist is complete** when it has its row in `release` or `artist`, as that is stored last. Without that row, what is there of it is removed and fetched again.

When the worker starts, and every minute after that, it looks for such a copy that no load is working on, and goes on with it by itself (`look_after_loads` in `tasks.py`). So a load also goes on when Redis was away, or when only its own process was killed. After five times without finishing it waits for its owner, as something cuts it off each time. The count is in `collection_load.times`, so it survives a restart. It also waits when the load ended with an error: `ManageDB` then puts a file `collection_load.failed` next to the copy, which says where it stopped, and removes it when the owner goes on. An error of Redis does not count, as Redis can be gone a moment before the app when everything stops.

When a load is done, or waits for its owner, `message.py` sends a message through ntfy. One that was interrupted and goes on by itself sends none (`ManageDB.was_interrupted`). A message that cannot be sent is logged without its address, as that is as good as a key, and changes nothing about the load.

Only one load runs at a time: it holds a lock on `collection_load.lock`, which the system lets go of when the process ends. A second one ends at once. A load also gets along what there was when it was asked for (`ManageDB.state`): the unfinished copy, or the database. When that has changed once its turn comes, another load has done its work, and it ends too. So choosing **Start** or **Continue** twice loads once.

So a stop costs at most the work on one artist. A record that Discogs could not give is not in `load_done`, and is tried again.

`ManageDB` makes the copy under the name `collection_load_new.db`, and gives it its real name once it is whole and has an empty `load_done`. A leftover without that table, or one that cannot be read, is replaced by a new copy. When another process has it open, the load fails and the leftover stays.

Each load runs in a new process of the worker (`worker_max_tasks_per_child`). After an internal error, DuckDB refuses to open the file again in the process where it happened.

## 🗓️ Starting by itself {#schedule}

The same look every minute starts the planned load, so no other process is needed for it. `next_load` in `schedule.py` turns `load_at` of `settings.yml` into the first moment after now, on the clock of the time zone `TZ`. When the owner changes it, the next look counts again from that moment on. The worker keeps that moment in its memory only: after a restart it counts from then on, so a moment that passed while the app was off is not made up for.

`start_if_planned` puts the load in the queue as **Load now** or **Continue** does, unless one runs or there is no access to Discogs. When Redis does not answer, the next look tries again, until two hours after the moment (`MAX_LATE`).

## 📥 Extracting

`schema.py` makes the tables first, and adds columns that an older database lacks, so each has its columns whatever the collection holds.

After the value of the collection, the load goes through the records one by one:

```mermaid
flowchart TB
    Item["Next record:<br>add to collection_items"] --> Finished{{"In load_done?"}}
    Finished -->|yes| Item
    Finished -->|no| Release{{"Row in release?"}}
    Release -->|no| FetchRelease["Fetch the record,<br>row in release last"]
    Release -->|yes| Artist{{"Artist without a<br>row in artist?"}}
    FetchRelease --> Artist
    FetchRelease -.->|Discogs cannot<br>give it| Item
    Artist -->|yes, each| FetchArtist["Fetch the artist,<br>row in artist last"]
    FetchArtist --> Stats["Add the market data"]
    Artist -->|no| Stats
    Stats --> Remember["Add to load_done"]
    Remember --> Item
    Item -->|none left| Wantlist["Read the<br>wantlist"]
    Wantlist --> Refresh["Refresh the<br>oldest lists"]
    Refresh --> Pictures["Fetch pictures<br>of people"]
    Pictures --> Albums["Fetch details of<br>missing albums"]
    Albums --> Derive(["Deriving"])
```

- **Collection:** `collection_items` is made anew in each load. A row with the value of the collection is added each time. After the last record, `keep_copies` adds the list to `collection_copies`. A load that goes on after a stop replaces what it had kept there, so each load is in it once.
- **Wantlist:** `wantlist` is replaced as a whole, once all its pages are in. When Discogs does not give one of them, the list of the load before stays.
- **Release:** when Discogs cannot give it, or gives something that is not JSON, the error is logged and the load goes on. Its market data is added in each load, with the price in the [chosen currency](../user/settings.md#currency), and its companies, such as the studios, and its formats are replaced. All of that is in the answer for the release that each load asks for, so a record from before something of it was kept gets it without a request more. The rest is skipped when the record is in the database already. Its artists are always looked at, so one that Discogs could not give before gets another chance.
- **Artist:** skipped when in the database already. Otherwise its profile, releases, images, aliases, groups, members and links are stored. When Discogs fails to give its releases, the artist gets no row, so the next load tries again. Discogs answers "not found" for the artists "Various", "Unknown Artist" and "No Artist", so they get no row, and a page shows "Various" or "Unknown artist" without a link. If it ever gives one of them, its releases are left out: there is no end to them.

### Refreshing the releases {#refresh}

After the records, `ETLCollection.refresh_releases` fetches the list of releases of 50 artists again (`LISTS_PER_LOAD`): artists with a record in the collection, those that were asked for longest ago first. `artist.dt_releases_asked` keeps that moment. In a database from before it was kept, the date of the releases counts, and an artist without any goes first.

- **A list is replaced in one transaction** (`DBStorage.replace_rows`), once all its pages are in. So a stop leaves the old list or the new one.
- **After a stop** the lists in `load_done` count for the 50, so the load does not do more, or the same one again.
- **An error 5xx or an answer that is not JSON** leaves the moment as it was, so the next load asks for that artist first. A "not found" does change it, or such artists would take the place of others in each load.
- **No connection** ends this step and skips the pictures and the albums. The load goes on with deriving, which does not need Discogs.

### Pictures of people {#pictures}

`ETLPictures` then fetches the images of 200 people (`PICTURES_PER_LOAD`) who are on two or more records of the collection and have no row in `artist`, those on the most records first. Which credits count follows from `roles.py`, as on the page **People**.

- **The images** go into `artist_images`, next to those of the artists. The person gets no row in `artist`, so no page of an artist either.
- **`picture_asked`** holds who was asked for, also when Discogs has no picture or does not know them. Its row comes after the images, so a stop in between only means asking again.
- **An error 5xx or an answer that is not JSON** gives no row, so the next load tries again.
- **After a stop** those in `load_done` count for the 200, as with the lists.

### Details of the albums you miss {#albums}

`ETLAlbums` then fetches the details of 500 albums (`ALBUMS_PER_LOAD`): of each artist the ten best known that are missing (`ALBUMS_PER_ARTIST`), what most people have first. What is missing follows from `sql_missing` in `app_explorer/missing.py`, as on the page **Discover**.

- **Its genres, styles, tracks, who is on them and its videos** go into the tables that start with `album_`, and the address of its cover into `album`. Something that came out in one version only is no album at Discogs, so there the details are those of the release. The two have numbers of their own, which is why each table has the `type` too.
- **Once for each album.** Its row in `album` comes last, so a stop in between only means asking again. `is_known` is false for one that Discogs does not have.
- **Any other error**, or an answer that is not JSON, gives no row, so the next load tries again.
- **After a stop** those in `load_done` count for the 500, as with the pictures.
- **It adds about nine minutes to a load**: 500 questions at one per second, and 27 seconds to choose and store them, measured with a made-up collection of 1,483 records by 737 artists. Such a collection has at most 7,370 albums to ask for, so it takes about fifteen loads.

So a later load fetches the details of what is new, and a part of the lists, the pictures and the albums.

### When Discogs does not answer {#no-answer}

When Discogs does not answer, `patience.py` asks again: for a quarter of an hour without a connection, and for half a minute after an error 5xx, as that can be about one record. The two are counted apart. Only then the load ends, or skips the record. It is for a load only; a page says at once that Discogs does not answer.

### Keeping the answers {#answers}

For as long as a load talks to Discogs, `keep_answers` in `answers.py` puts a fetcher around that of the client. It writes each answer to `answers.db` in the data folder: a SQLite file with one table, `answers`, that has the `address`, when it was answered (`dt_answered`) and the `content`, compressed with zlib. Nothing reads it yet.

- **What is kept** is each answer to a GET with status 200 that is JSON, in the place of the one before it at that address. What is under `/oauth/` is left out. The login goes in a header, so it is not in an address.
- **A stop loses nothing**: each answer is committed at once, in the write-ahead log of SQLite. That does not wait for the disk, so a power cut can cost the last few.
- **A damaged file** is replaced by a new one. After any other error, such as a full disk, the load keeps no more answers and goes on.
- **It takes about 2 ms per answer**, while Discogs gives one answer a second. A load of a collection of 1,483 records kept 5,060 answers in 9.8 seconds, and `answers.db` was then 25.9 MB. The log says at the end of a load how many answers it has kept, how long that took and how large the file is.

To read one:

```bash
uv run python -c "import sqlite3, sys, zlib; print(zlib.decompress(sqlite3.connect(sys.argv[1]).execute('SELECT content FROM answers WHERE address = ?', sys.argv[2:]).fetchone()[0]).decode())" /data/answers.db https://api.discogs.com/releases/249504
```

## 🧮 Deriving {#deriving}

In this order:

| Class | Makes |
| ----- | ----- |
| `DeriveArtist` | On `artist`: whether it is a group, a thumbnail and the number of records. The two tables for similarity |
| `DeriveSameArtist` | `same_artist`: [which names are of one artist](#same-artist). All below but the network read it, by way of `Albums` |
| `DeriveArtistNetwork` | The network behind [Connections](../user/connections.md#connections): `artist_vertex` and `artist_edge` |
| `DeriveAlike` | `album_close`: the albums [closest to each other](#alike), with why |
| `DeriveStyleMap` | `style_place` and `style_line`: [the map of styles](#styles) |
| `DeriveUniverse` | `album_place`, `galaxy` and `galaxy_line`: [the galaxies](#galaxies) the albums are in, for the page **Galaxies** |
| `DeriveOpenStars` | `open_star` and `open_star_next`: [where the albums you miss belong](#open-stars) in those galaxies |
| `DeriveScenes` | `scene`, `scene_person` and `scene_album`: [the scenes](#scenes), people who kept playing together |
| `DeriveFamilies` | `family`, `family_artist`, `family_person` and `family_tie`: [the families](#families), artists tied by members who went between them |
| `DeriveSongs` | `song` and `song_track`: [the songs](#songs) that are there by more than one artist |
| `DeriveStars` | `star`, `star_person`, `star_album` and `star_tie`: [the stars of the explorer](#stars), every artist with an album that one of yours is on |

### The names of one artist {#same-artist}

`same_artist.py` has the rules, without a database, and `DeriveSameArtist` reads and stores. `Albums`, which says who is on an album and who it is by, then counts all names of an artist as one id.

1. **The names of a person** in `artist_aliases` are one, from whichever side Discogs has them, also through a third name.
2. **The names of a group** are one as well. When exactly one person has such a name too, or it is named after one, the group counts as that person: "Palace" is Will Oldham. With two persons it is nobody's, so the members of a group never become one.
3. **The id they count as** is that of the name on the most albums of the collection, and the lowest with as many. A group counts as the person, unless Discogs says nothing of a person with that name: "The Easy Cure" is one more name of The Cure.

A page of another name stays, and finds the scene, the family and the career by `one_of`. The network and **People** go by name: there, another name is a line between two, as Discogs has a page for each.

### The network of artists {#network}

Why it is made this way, without the code, is in [The Lines Between Your Records](../graphs/index.md).

The points are the artists with a record in the collection, and those outside it who tie them together:

- who is a member, group or other name of at least two artists in the collection;
- who is a member or a group of one artist in the collection, and plays on a record of another;
- who plays on five records or more, of more than one artist (`MUSICIAN_RECORDS`).

"Various", "Unknown Artist" and "No Artist" are never a point, as they would tie artists that have nothing in common. Which ids are nobody is in `NOBODY` in `names.py`.

| `relation_type` | Two artists are tied when |
| --------------- | ------------------------- |
| `name` | One is another name of the other |
| `member` | One is or was a member of the other |
| `together` | A record of the collection is by both |
| `credit` | One is credited on a record of the other, unless they are a member or another name of it |

`app_explorer/roles.py` decides which credits count, here and for [People](../user/connections.md#people): playing, singing, arranging, conducting and producing do; writing, recording, mastering and design do not.

The same collection gives the same network.

### Albums that are close {#alike}

`alike.py` does the arithmetic, on albums that are numbers from 0. `Albums` in `albums.py` reads what it needs, and `DeriveAlike` stores the outcome. The idea behind it is in [How Alike Two Albums Are](../graphs/alike.md).

1. **Alike by people**: the cosine of who is on two albums, where someone on few albums counts for more. Those on one album only count in the length, so a large line-up counts for less per person. Who counts follows `roles.py`.
2. **Which styles are family**: how often two styles are together on an album, or with the same artist (that counts for 0.7), next to how often each is there. Below 0.12 they are not.
3. **Alike by style**: as with people, where a related style counts in part.
4. **Closest**: the average of the two. Ten per album, none by an artist of the album itself, and at most two by one other artist (`QTY_CLOSE`, `QTY_PER_ARTIST`). The page shows four, and [**Keep playing**](web-app.md#queries) chooses from all ten, as not every album has a video.

An album is a master release, or the release when it has none, with the styles and the people of all its pressings in the collection. `album_close` has a row per pressing and place, and leads to the pressing that was added first. Its `people`, `styles` and `related` are the reason that the page gives.

It was tried on a collection of 1,412 albums. How well does style alone tell pairs of albums by one artist from other pairs, with what is related taken from the albums only? Without related styles 0.79, with them 0.84, and with styles related at random 0.79, where 0.5 is a guess. That collection takes three to six seconds.

### The galaxies {#galaxies}

```mermaid
flowchart LR
    Alike["Alike by people<br>and by style"] --> Ties["The 15 strongest ties<br>of each album, added"]
    Ties --> Galaxies["Galaxies"] --> Groups["Groups"] --> Outsiders["Outsiders"]
    Galaxies --> Lines["Lines between them"]
```

`universe.py` divides, without a database, and `DeriveUniverse` reads and stores. The idea is in [From Alike to Galaxies](../graphs/galaxies.md).

1. **Ties**: each album keeps its 15 strongest of each kind. Both kinds are scaled to an average of 1 and added.
2. **Galaxies**: the Leiden method of igraph, at the resolution that comes closest to ten. A galaxy has at least one seventieth of the albums. A smaller one joins another as a whole. With fewer than two, all albums are in one.
3. **Groups**: the same within each galaxy of sixty albums or more, in the most groups up to five, of at least eight albums.
4. **Outsiders** share someone or a related style with at most 10% of their group.
5. **Lines**: when half of the ties between two galaxies, by who plays, go through one album, that album gets a line to each it is tied to. At most eight albums have them.

**A load moves nothing.** It works in a copy of the last database, so it finds the last division in `album_place` and only looks for a place for the new albums and the loose ones (`add_new`). `is_new` stays with an album until everything is divided again, which happens when more than 5% of the albums have it. A galaxy then keeps the number of the last one it shares the most albums with (`keep_numbers`).

| Measured | 1,412 albums | 4,000 albums |
| -------- | ------------ | ------------ |
| What it adds to a load, with everything divided again | 1.4 seconds | 5 seconds |
| Memory | 380 MB | 700 MB |

The 4,000 were drawn from the 1,412, with repeats. The memory is that of the whole process.

### Where the albums you miss belong {#open-stars}

`open_stars.py` works it out, and `DeriveOpenStars` reads and stores. It runs after the galaxies and moves nothing of them. [The galaxies](../user/galaxies.md#open-stars) show it.

1. **Which albums**: what is missed by an artist of the collection ([D4](../project/decisions.md#d4)) and has [its details](#albums). Who is on it follows from its tracks, as Discogs has no other credits for an album.
2. **How alike** each is to every album of the collection, as it would be if it were there. What is rare is that of the collection, so a missed album changes nothing for the others.
3. **The galaxy** is the one it has the strongest ties with, and then the group in it, as for a new album.
4. **Which are kept**: per galaxy the 36 (`KEPT`) that fit best with four albums by other artists, one per artist. The page shows twelve. What is hidden with **Not for me** is kept too, so it can be brought back without a load.

`open_star_next` has those four albums, with the people and the styles they share.

| Measured with 6,791 missed albums, next to 1,412 of the collection | |
| --- | --- |
| Time | 3 seconds |
| Memory | 340 MB, as much as the galaxies |

The missed albums are real, and so many that all of ten per artist are there. Their styles and people were made up from other albums by the same artist. They are compared 500 at a time (`AT_ONCE`), or the memory would grow with their number: 10 GB when all that is missed is compared at once.

### The map of styles {#styles}

`style_map.py` places them, and `DeriveStyleMap` reads and stores. How much two styles are family is that of [Albums that are close](#alike), and the idea of the map is in [Places on a Map](../graphs/maps.md#springs).

1. **On the map** is a style on three or more albums (`ALBUMS`), with a line to the three it is the closest to (`CLOSEST`).
2. **The first map** is drawn by springs, with the Kamada-Kawai method of igraph: the closer the family, the shorter the line. Styles that are not tied to the largest part are in rows below it.
3. **After that** each style starts where the last load left it, and a new one in the middle of its family. With a place for less than half of the styles (`KNOWN`), the map is drawn anew.
4. **The names** are moved off each other, those on the most albums the least.

| Measured on 1,412 albums | |
| ------------------------ | --- |
| Styles | 186, of which 102 are on the map |
| Lines | 152 |
| Family closer on the map than two that are not | 0.92 of the pairs, and 0.86 in the made-up collection of the screenshots; 0.5 is a guess |
| Time | 1.3 seconds for the first map, 0.2 when nothing moves |

### The scenes {#scenes}

`scenes.py` finds them, without a database, and `DeriveScenes` reads and stores. The idea is in [People and time](../graphs/people.md#scenes), the rules in [the design](../project/features/scenes.md).

1. **Ties** (`pairs`): two people who play or sing on two or more albums together, by two or more artists, within eight years. The weight is the number of those albums. An album without a year, by nobody in particular, or with more than forty players does not count.
2. **Dividing**: the Leiden method of [igraph](https://python.igraph.org), always with the same dice, so the same collection gives the same scenes.
3. **What stays**: at least four people, on three or more albums with three or more of them on each, by three or more artists, of whom none has more than 60% of the albums.

A group counts as who it is named after (`leader`), so a band that changes its name with each record is still one artist, and [all names of someone](#same-artist) are one person. A scene has the id of who is on the most of its albums, so its address changes when someone else gets ahead; the old one then leads on, as that person is still in it.

With 1,412 albums it takes 3 seconds, nearly all of it for reading the credits.

### The families {#families}

`families.py` finds them and `family_map.py` draws them, both without a database, and `DeriveFamilies` reads and stores. The rules are in [the design](../project/features/band-families.md).

1. **Ties** (`Albums.members_playing`): per person the artists they are a member of and play with on an album, by `plays`, and themselves for who has albums of their own. A group counts as its `leader`. Who has two or more artists ties them.
2. **Dividing**: what hangs together is a family. One with more than twelve artists goes through the same Leiden method as the scenes, with the number of people who tie two artists as the weight.
3. **The map**: sixteen ways to draw it, each also turned on its side, with everyone moved apart until nobody is over another. The one with the fewest lines that cross or run behind someone stays. The size of a cover and of a letter are those of `static/css/families.css`.

A family has the id of the artist with the most albums, and that of another artist in it leads there. With 1,412 albums it takes a second or two.

### The songs {#songs}

`songs.py` has the rules, without a database, and `DeriveSongs` reads and stores. The rules are in [the design](../project/features/same-song.md).

1. **The title**: tracks go together by their title without brackets, as `compare.py` folds it. That is what the search of **In the shop** uses too. What is no song, such as "Intro", is left out.
2. **The writers**: those of the track, or else those named with the whole record. They are compared by their last names, as Discogs has "Rodgers & Hart" as someone else than each of them.
3. **The songs**: albums that share a writer are one song. With one song of that title, the albums without a writer go below it; with several, they are a page by themselves.
4. **By others**: only a song that two albums by different artists have is kept.

### The stars of the explorer {#stars}

`DeriveStars` makes them from `artist_masters` and the credits of your records, so it asks nothing of Discogs. `star_places.py` has the rules for where a star is, without a database. What they mean is in [the design](../project/features/explorer.md).

1. **Who can be on an album** is in `star_person`: your artists, each with their star, and who plays on your records.
2. **The albums** are in `star_album`, each at one star: that of the first of your artists it is by, or else of the name that Discogs has for it. An album by others comes without the number of its artist, so the number of a star is made of its name.
3. **The ties** are in `star_tie`: who is on an album at the star of someone else. Who `plays` on it is that, whatever else they did.
4. **The places**: your own artists by their galaxy on **Home**, all others in the direction of those they are tied to. A star that was there keeps its place, and its number. So the explorer and its logbook find everyone back after a load.

Two loads of the same collection give exactly the same: what differs is chosen by the smallest, never by any, and what looks like chance follows from the number of the star. With 1,412 albums there are 133,000 stars, 416,000 albums and 441,000 ties, which takes about 6 seconds and 53 MB. The albums are made in parts (`AT_ONCE`), as all at once took 2.5 GB of memory; now 300 MB is enough for DuckDB.

## 🌍 Asking Wikidata {#places}

`ETLPlaces` in `extractor_places.py` and [`ETLKinds`](#kinds) come last, after everything of Discogs, and only when the owner has [turned it on](../user/settings.md#places) ([D11](../project/decisions.md#d11)). `start_ETL` gets that as `with_wikidata`; without it, the load empties `artist_place`, `album_kind` and `label_album`. [`ETLLabels`](#labels) is the one that comes first. What they share is in `ETLWikidata`, in `extractor_wikidata.py`: the question in parts, the new try, and what happens without an answer. `ask_all` asks the places and the albums one by one, as the step `wikidata` of [the progress](web-app.md#progress). The labels come before the first step, so they are not in it.

- **What is asked**: one SPARQL question for 150 artists (`AT_ONCE`), by their number at Discogs. It goes by POST to `query.wikidata.org`, with the name and version of the app as `User-Agent`, as Wikidata refuses a program without one.
- **Whom**: the artists with a record in the collection who have no row in `artist_place`, or one of more than 182 days ago (`ASK_AGAIN`).
- **What counts** (`place_of`): where a group was formed, else where someone was born. A place needs coordinates and a name in English, and is no country. Without one, only the country is kept.
- **When Wikidata does not answer**, or with something else than the rows it should, `process` asks once more after ten seconds, and `ask_all` then stops. The load ends well, with `wikidata_missing` in its result, and the page of the settings says so. What was stored before that stays.

### Which albums are studio albums {#kinds}

`ETLKinds` in `extractor_kinds.py` asks what the artists perform that has the number of a master at Discogs, and what Wikidata calls it. It does so for 50 artists at once, only for those with three albums or more in the collection (`ALBUMS_SOME`), and again after the same 182 days. When the places get no answer, it does not ask at all.

`kinds_of` makes one kind of that: a word for something else, such as a live album or a compilation, counts before "studio album" and "album". The numbers are filled in by people, and a few have a text in them. Those are skipped.

### What a label released {#labels}

`ETLLabels` in `extractor_label.py` asks what is on the labels in `labels.yml`, one label at once, and removes what was fetched of the others. It comes before everything of Discogs, so `ETLAlbums` in the same load can get the details, with the covers. When `labels.yml` cannot be used, nothing is asked and nothing removed.

- **The question** gives a row for each kind, each date and each artist of a work, and `albums_of` puts those together. Only studio albums are kept, by `kind_of`.
- **How well known** an album is, is the number of articles about it, as Wikidata does not say how many people have it.
- **The details**: `ETLAlbums` begins with the fifty best known of each label (`ALBUMS_PER_LABEL`), at most half of what it does in a load (`FOR_LABELS`). They go before those of the artists, or a collection with many artists would have to wait months for these covers.

`app_explorer/world.py` puts a place on the map, and knows which country Discogs means by a name. The outline of the countries is `static/world.json`, made from [Natural Earth](https://www.naturalearthdata.com) by `docs-site/world_outline.py`; only a change of the borders asks for a new one.
