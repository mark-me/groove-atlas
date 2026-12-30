---
icon: lucide/users-round
---

# Scenes

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Planned | [#206](https://github.com/mark-me/groove-atlas/issues/206) | [Connections](connections.md) · [The people behind your records](people.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [Close to it](close-to-it.md) · [D5](../decisions.md#d5) |

## Why

The same studio musicians can be behind records by five different artists, and no sleeve says so. **Connections** shows who is tied to whom, one at a time, and its communities are of all years together. Neither shows a group of people that kept finding each other for a few years.

In the trial it found, without knowing them, the players behind Aretha Franklin, Wilson Pickett and Dusty Springfield around 1970, and those of Nancy Sinatra, Simon & Garfunkel and The Mamas & The Papas a little earlier.

## What you see

**Connections** gets a third tab: **Scenes**. Each scene has the three people who are on the most of its albums as its name, the years it is mostly from, the artists it plays with, and the covers of your records.

Opening one shows its people as tracks on a tape, as on **People**: a block for each record, at its year. So you see who was there from the start, and who came later. Below it are its records, with who of the scene is on each.

The page of a person and of a record say which scene they belong to, with a link.

## Rules

- **Two people are tied** when they are on two or more of your albums together, by two or more artists, within eight years.
- **A scene** is at least four such people, on three or more albums with at least three of them on each, by three or more artists.
- **A band is no scene.** When more than 60% of the albums are by one artist, it is left out. A group counts as who it is named after, so "The Miles Davis Quintet" is Miles Davis.
- **Someone is in one scene at most**, the one with their strongest ties. An album can be in more than one.
- **Who counts** plays or sings, with `plays` of `roles.py`: a producer alone does not, as they would tie a whole label together. Groups are no people, and "Various", "No Artist" and "Unknown Artist" are nobody.
- **What does not count**: a compilation by "Various", an album with more than forty players, and one without a year.
- **The years** are those that the middle half of its albums is from. A later record with the same people is there, on the tape.
- **The year of an album** is the earliest known, so not that of a later pressing.
- **The order** is the most albums first. All of them are on the page: a large collection has some ten.
- **Its address** has the id of its first person, so it goes on working as long as they are.
- **No scene, no tab.** A collection of a few hundred records often has none.
- **It has no name of its own.** Discogs does not know that a group of studio musicians was called something, so the app does not either.

## Not included

Naming a scene yourself, scenes on records you do not have, and a scene around a studio or a label.

## Open questions

- **Who is not named.** Discogs named two or more players on 958 of the 1,412 albums in the trial. The page has to say that a scene can be missing for that reason. Is a line of text enough?
- **A scene with a very long line of albums**: in the trial the largest had 47 albums over most of a decade of jazz. Is that one scene, or should the largest be divided once more? Look at it on the page first.

## Done when

- [ ] A band on its own records is no scene, and its members on those of others can be, checked by a test
- [ ] People who are together on records years apart are not tied, checked by a test
- [ ] The same collection gives the same scenes, checked by a test
- [ ] Every person and record on the page of a scene leads to its page, and those lead back
- [ ] Without a scene there is no tab, and an old address of one says that it is gone
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The user guide and its screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

The people are the points of a network, tied as the rules say, by the number of albums together. The Leiden method of igraph divides it. What is too small, or mostly by one artist, is left out.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Scenes | 10, with 201 people on 132 albums |
| Without the rule on one artist | 17: the others were bands with guests |
| With at most half by one artist | 9 |
| Within 4, 6, 8 or 12 years | 9, 9, 10 and 10 |
| With 15 to 140 albums left out | 80% to all of the scenes are still there |
| In a part of 600 albums | 2 to 5 |
| In a part of 300 albums | mostly none |
| Time | 0.2 seconds |

### The code {#code}

Tested in the trial, for `src/app_explorer/discogs_extractor/scenes.py`. `LINE_UP` and `leader` are in `alike.py` already.

??? example "scenes.py"

    ```python
    """Finds scenes: people who keep playing together, on records by several artists."""

    import random
    from collections import Counter, defaultdict
    from itertools import combinations

    import igraph as ig

    from .alike import LINE_UP

    # Two people are tied when they are on so many albums together, by so many artists, within so many years
    TOGETHER, ARTISTS, YEARS = 2, 2, 8
    # A scene has so many people, and so many albums with so many of them on it, by so many artists
    PEOPLE, ALBUMS, OF_THEM, BY = 4, 3, 3, 3
    # With more of its albums by one artist than this, it is their band
    ONE_ARTIST = 0.6


    def pairs(players: dict, leaders: dict, years: dict) -> dict:
        """Who plays together, and on how many albums within the years that is.

        Args:
            players (dict): Per album who plays on it: people, no groups.
            leaders (dict): Per album the artists it is by, as `leader` gives them.
            years (dict): Per album its year. One without a year does not count.
        """
        on = defaultdict(list)
        for album in sorted(players, key=lambda a: (years.get(a) or 0, a)):
            if years.get(album) and leaders.get(album) and len(players[album]) <= LINE_UP:
                for pair in combinations(sorted(players[album]), 2):
                    on[pair].append(album)
        found = {}
        for pair, albums in on.items():
            for first in albums if len(albums) >= TOGETHER else ():
                near = [a for a in albums if 0 <= years[a] - years[first] <= YEARS]
                if len(near) >= TOGETHER and len(set().union(*(leaders[a] for a in near))) >= ARTISTS:
                    found[pair] = max(found.get(pair, 0), len(near))
        return found


    def scenes(players: dict, leaders: dict, years: dict) -> list:
        """The scenes, those with the most albums first.

        Returns:
            list: Each with its `people`, those on the most of its albums first, its `albums` by year,
                and its `artists` with their number of albums.
        """
        tied = pairs(players, leaders, years)
        ids = sorted({person for pair in tied for person in pair})
        if not ids:
            return []
        place = {person: i for i, person in enumerate(ids)}
        graph = ig.Graph(n=len(ids), edges=[(place[a], place[b]) for a, b in tied])
        ig.set_random_number_generator(random.Random(1))
        try:
            parts = graph.community_leiden(objective_function="modularity", weights=list(tied.values()), n_iterations=10)
        finally:
            ig.set_random_number_generator(random)
        found = []
        for part in parts:
            core = {ids[i] for i in part}
            albums = [
                a for a in players
                if len(players[a] & core) >= OF_THEM and years.get(a) and leaders.get(a) and len(players[a]) <= LINE_UP
            ]
            artists = Counter(x for a in albums for x in leaders[a])
            if len(core) < PEOPLE or len(albums) < ALBUMS or len(artists) < BY:
                continue
            if max(artists.values()) > ONE_ARTIST * len(albums):
                continue
            often = Counter(p for a in albums for p in players[a] & core)
            found.append({
                "people": sorted(often, key=lambda p: (-often[p], p)),
                "albums": sorted(albums, key=lambda a: (years[a], a)),
                "artists": artists,
            })
        return sorted(found, key=lambda s: (-len(s["albums"]), s["people"][0]))
    ```

- **`players`** has per album who plays or sings, the artists of the album included, without groups: whoever has members in `artist_members`, is a group in `artist_groups`, or has `artist.is_group`.
- **`leaders`** has per album its artists, each through `leader`.

`Albums` in `albums.py` gives both, and the years.

### Building it {#build}

Two pull requests, after **Close to it**:

1. **The tab and the page of a scene.** A class `DeriveScenes`, run by `DiscogsDerive.start`, fills `scene` (`id_scene`: the id of its first person, `qty_albums`, `year_from`, `year_to`), `scene_person` (`id_scene`, `id_artist`, `place`, `qty_albums`) and `scene_album` (`id_scene`, `id_release`, `place`). `tape` in `analytics/tape.py` draws the tracks, as it does for **People**.
2. **The scene on the pages of a person and a record**, with a link.
