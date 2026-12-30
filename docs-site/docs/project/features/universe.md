---
icon: lucide/orbit
---

# Your collection as a universe

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Planned | [#202](https://github.com/mark-me/groove-atlas/issues/202) | [Your collection as a starry sky](starry-sky.md) · [A new first page](home-page.md) · [Close to it](close-to-it.md) · [Scenes](scenes.md) · [Connections](connections.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

It was tried on a real collection of 1,412 albums, with a sketch of the page: see [What was tried](#tried). It takes the place of the starry sky on the first page.

## Why

The sky puts every artist in one genre: the one that most of their records have. In the collection it was tried on, 74% of the artists are then in Rock or Jazz. That says little about a collection, for three reasons:

- **A genre belongs to an album**, not to an artist. An artist who went from bop to electric jazz is in one place, for all of it.
- **Styles say more than genres**, and the sky does not use them.
- **Who plays on an album** says what belongs together just as well, and the sky only draws a few lines for it.

## What you see

- **Every album is a star.** The stars are in about ten galaxies: albums that share people, or styles that often go together. A galaxy is named after its artists, such as "Around Miles Davis & Chet Baker", with its styles and its number of albums below.
- **Choosing a galaxy** flies into it. It falls apart in up to five groups, each with its styles, its two main artists and its number of albums. The most typical albums are in the middle of a group.
- **Outsiders** are faint stars in a ring around the group they are closest to. An album that fits nowhere floats between the galaxies.
- **Lighting up an artist**, by typing a name, colours all their albums and dims the rest, with the number in each galaxy. That shows at once who is in one corner and who is all over the place.
- **Choosing a star** in an open galaxy shows a card with the album, and what is [close to it](close-to-it.md). Choosing one of those goes there, so you can walk on from album to album.
- **A few bundles of thin lines** run between the galaxies. Each is one album that ties two of them nearly by itself: it leaves that album as one line, and fans out to every album it shares a player with. Choosing a bundle lights up its albums and dims the rest, with a card that names each of them and through whom.

## Rules

- **An album is a star once**, however many pressings you have ([D4](../decisions.md#d4)). It is the master release, or the release when there is no master. The star leads to the page of the pressing that was added first.
- **Who is on it** follows [D5](../decisions.md#d5), with `roles.py`: playing, singing, arranging, conducting and producing. "Various", "No Artist" and "Unknown Artist" are nobody.
- **The colours** follow [what the pictures share](index.md#pictures): yellow for what you have, coral for what is chosen or lit up. A galaxy has no colour of its own: its place and its name say which it is.
- **An outsider** is related to at most 10% of its group. The card says so. When Discogs has no style for the album, the card says that too, as that is nearly always the reason.
- **A small group stays whole.** One that is too small to stand alone joins another in one piece, so the five albums of one band are never spread over three groups.
- **A load moves nothing** that was there. A new album goes to the galaxy and the group it has the strongest ties with. Only when more than 5% of the albums are new since the last division, everything is divided again.
- **The numbers stay**: also then, a galaxy keeps the number of the one it shares the most albums with, so its address goes on working.
- **A bundle** is there when at least half of the ties between two galaxies go through one album, by who plays on it. An artist with themselves is no tie. There are at most eight, those with the most ties first.
- **One line is one tie**, from the album to one other. So all lines are as thick, and how many there are says how strong it is.
- **Choosing a bundle opens nothing.** A line belongs to two galaxies, so it is not clear which one it would be. The albums on its card lead to their place. Escape, the cross, or choosing an empty place ends it.
- **Galaxies that are tied** are next to each other where that fits, so the lines are short and hardly cross.
- **On a phone** there are no lines, as they would run over several screens. What ties the galaxies is in the list, there and on a wide screen, and choosing it shows the same card.
- **The open galaxy and the artist** are in the address, so going back returns to them.
- **As a list** below it has every album by galaxy and group, the outsiders and the loose ones included.
- **On a phone** the galaxies are below each other, and the groups of an open one too where they do not fit side by side.
- **A small collection**: with fewer than two galaxies, all albums are in one, without a name. Up to about forty albums a third of them can be loose.
- **A database from before this** has no galaxies until the next load. The first page then shows the banner, as it does without artists, and says that a load makes them.
- **The search** on the first page and the cards of today stay as they are.

## Not included

Covers in place of stars, moving stars around, changing what is in which galaxy by hand, and albums you do not have: who is on those is not loaded.

## What was tried {#tried}

| Dividing by | Galaxies | Fit nowhere |
| ----------- | -------- | ----------- |
| Style alone | 12, one with 484 of the 1,412 albums | 142 |
| People alone | 12 | 381 |
| Both, in the sketch | 10, of 26 to 235 albums | 29 |
| Both, with the code below | 10, of 26 to 191 albums | 29 |

The owner recognised those ten as corners of the collection. The code below gives ten as well, but not all the same: nine tenths of the division is as it was. Country and old blues have a galaxy of their own in it, and pop and the sixties share one. What else came out of it:

- **Styles as points in the network** do not work: a style as common as Alternative Rock ties hundreds of albums, so everything is close to everything. As a measure of how alike two albums are, they do.
- **Related styles** make it better. Without them Electric Blues is as far from Blues Rock as from Synth-pop. Of the twenty outsiders with a style, seven were left. As a check: how well does style alone tell pairs of albums by one artist from other pairs, with what is related taken from the albums only? That went from 0.79 to 0.84, where 0.5 is a guess. Styles made related at random gave 0.79.
- **Moving a small group album by album** pulled bands apart. As a whole it does not.
- **Dividing again moves a lot.** With 15 albums added, 0.85 to 0.94 of the division stays, 1 being all of it. Leaving out one name, "Unknown Artist", made nine galaxies of ten. Starting from the last division, holding on to the resolution, and smaller steps in it did not solve that. Leaving everything where it is does: 1.00 with 15 albums added, and 0.99 or more with 70.
- **The most tied albums** as a list are mostly jazz with large line-ups: it follows how many players Discogs names. What ties two galaxies is of more use. Of the 45 pairs of galaxies, 14 had such an album.
- **Musicians to discover** and **surprising ties** gave little: mostly producers, and other names of the same artist. They would need players and producers apart.

### Where it falls short {#gaps}

- **Albums without a style** at Discogs were 60 of the 67 outsiders in the sketch.
- **Small worlds** get a group at best, not a galaxy. In the sketch a few Latin albums were spread over hard bop and pop. With the code below eight are a group together, but in the galaxy of bop.
- **Labels that differ and music that does not**: "Bop" and "Bop, Hard Bop" are two groups.
- **The place of a star** within its group says nothing but how typical it is. The place of a galaxy only follows the lines, not how alike the galaxies are.
- **Names by style** can miss the point, as when nearly all of a group is one artist.

## Open questions

Each with what the trial suggests.

- **Does it replace the sky, or come next to it?** Replace: two pictures of the same collection ask for a choice nobody needs. The list of artists by genre then goes too; **Artists** can filter by genre.
- **An album without a style**: use its genre? Try it first. It gives those albums a place, but a coarse one.
- **Is it opened again after a week?** The sketch is there to find out.

## Done when

- [ ] Every album of the collection is in the picture once, and in the list, checked by a test
- [ ] The same collection gives the same galaxies, and a load with one new record leaves all others where they were, checked by a test
- [ ] A small group is never pulled apart, checked by a test
- [ ] The album of a bundle has at least half of the ties between its two galaxies, and a line to each of them, checked by a test
- [ ] Choosing a bundle lights up its albums and no others, and opens nothing
- [ ] It works without records, with one, with forty and with four thousand
- [ ] No name is over a star or another name, on a wide screen and on one of 360 pixels
- [ ] Everything can be reached with the keyboard, and nothing moves for who asked their device for less motion
- [ ] The first page opens as fast as it does now, measured
- [ ] The user guide and its screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

```mermaid
flowchart LR
    Alike["Alike by people<br>and by style"] --> Ties["The 15 strongest ties<br>of each album, added"]
    Ties --> Galaxies["Galaxies"] --> Groups["Groups"] --> Outsiders["Outsiders"]
    Galaxies --> Lines["Lines between them"]
```

How alike two albums are comes from [Close to it](../../developer/discogs-etl.md#alike). From there:

1. **Ties**: each album keeps its 15 strongest of each kind. Both kinds are scaled to an average of 1 and added.
2. **Galaxies**: the Leiden method of igraph, at the resolution that comes closest to ten. A galaxy has at least one seventieth of the albums.
3. **Groups**: the same within each galaxy of sixty albums or more, in the most groups up to five, of at least eight albums.

| Measured | 1,412 albums | 4,000 albums |
| -------- | ------------ | ------------ |
| Galaxies | 1.7 seconds | 12 seconds |
| With groups and outsiders | 2.1 seconds | not measured |
| Memory | 160 MB | 500 MB |

The 4,000 were drawn from the 1,412, with repeats.

### The code {#code}

Tested in the trial, for `src/app_explorer/discogs_extractor/universe.py`. It has no database in it, so it can be tested by itself.

??? example "universe.py"

    ```python
    """Divides the albums of a collection into galaxies, and those into groups, and finds what ties them."""

    import math
    import random
    from collections import Counter, defaultdict
    from itertools import combinations

    import igraph as ig
    import numpy as np

    from .alike import LINE_UP

    # An album is tied to so many of those most like it, by people and by style
    NEIGHBOURS = 15
    # So many galaxies is what to aim for, by trying these resolutions
    GALAXIES, RESOLUTIONS = 10, (0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.8, 1.0, 1.3)
    # Divided anew when more than this part of the albums came after the last division
    RENEW = 0.05
    # A galaxy from so many albums on is divided, in at most so many groups of at least so many albums
    DIVIDE, GROUPS, GROUP = 60, 5, 8
    GROUP_RESOLUTIONS = (0.3, 0.5, 0.7, 0.9, 1.1, 1.4)
    # An outsider is related to at most this part of its group
    OUTSIDER = 0.1
    ALONE = -1


    def ties(alike: np.ndarray) -> np.ndarray:
        """Only the strongest ties of each album, with 1 as their average, so two kinds can be added."""
        kept = np.zeros_like(alike)
        for album, row in enumerate(alike):
            best = np.argsort(-row, kind="stable")[:NEIGHBOURS]
            kept[album, best] = row[best]
        kept = np.maximum(kept, kept.T)
        return kept / kept[kept > 0].mean() if kept.any() else kept


    def divide(tied: np.ndarray, resolution: float) -> np.ndarray:
        """Leiden: albums with more ties to each other than to the rest get the same number."""
        one, other = np.nonzero(np.triu(tied))
        graph = ig.Graph(n=len(tied), edges=list(zip(one.tolist(), other.tolist())))
        ig.set_random_number_generator(random.Random(1))
        try:
            found = graph.community_leiden(
                objective_function="modularity", weights=tied[one, other].tolist(), resolution=resolution,
                n_iterations=10,
            )
        finally:
            ig.set_random_number_generator(random)
        return np.array(found.membership)


    def join_small(parts: np.ndarray, tied: np.ndarray, least: int) -> np.ndarray:
        """A part that is too small goes, as a whole, to the one it has the strongest ties with."""
        parts = parts.copy()
        while True:
            sizes = Counter(parts[parts != ALONE].tolist())
            small = min(((n, part) for part, n in sizes.items() if n < least), default=None)
            if small is None:
                return parts
            mine = parts == small[1]
            pull = {p: tied[np.ix_(mine, parts == p)].sum() / math.sqrt(n) for p, n in sizes.items() if p != small[1]}
            to = max(pull, key=pull.get, default=ALONE)
            parts[mine] = to if to != ALONE and pull[to] > 0 else ALONE


    def galaxies(tied: np.ndarray, last: np.ndarray | None = None, qty_new: int = 0) -> np.ndarray:
        """The galaxy of each album, ALONE for one without. Aims for GALAXIES of them.

        Args:
            tied (np.ndarray): The ties.
            last (np.ndarray | None): The last division, ALONE for a new album and a loose one.
            qty_new (int): How many albums came after the collection was last divided as a whole.
        """
        least = max(3, round(len(tied) / 70))
        if last is not None and qty_new <= RENEW * len(tied):
            # Everything stays where it is. Who has no galaxy goes to the one with the strongest ties
            parts, loose = last.copy(), last == ALONE
            parts[loose] = last.max() + 1 + np.arange(loose.sum())
            return join_small(parts, tied, least)
        found = [join_small(divide(tied, resolution), tied, least) for resolution in RESOLUTIONS]
        return min(found, key=lambda parts: abs(len(set(parts.tolist()) - {ALONE}) - GALAXIES))


    def groups(tied: np.ndarray, albums: np.ndarray) -> tuple[np.ndarray, set]:
        """The group of each album of a galaxy, and which albums came in a small group that was joined."""
        if len(albums) < DIVIDE:
            return np.zeros(len(albums), int), set()
        inside, best = tied[np.ix_(albums, albums)], None
        for resolution in GROUP_RESOLUTIONS:
            raw = divide(inside, resolution)
            parts = join_small(raw, inside, GROUP)
            qty = len(set(parts.tolist()) - {ALONE})
            if qty <= GROUPS and (best is None or qty > best[0]):
                best = qty, raw, parts
        if best is None:
            return np.zeros(len(albums), int), set()
        sizes = Counter(best[1].tolist())
        return best[2], {int(a) for a, part in zip(albums, best[1]) if 2 < sizes[part] < GROUP}


    def outsiders(group: list, kept: set, related) -> set:
        """Who has something in common with hardly anyone in the group. A joined small group stays whole."""
        return {
            a for a in group
            if a not in kept and len(group) > 1
            and sum(related(a, b) for b in group if b != a) <= OUTSIDER * (len(group) - 1)
        }


    def by_typical(group: list, alike: np.ndarray) -> list:
        """The albums of a group, those most like the others first. They go in the middle.

        Args:
            group (list): The albums.
            alike (np.ndarray): The average of how alike they are by people and by style, before `ties`.
        """
        mean = alike[np.ix_(group, group)].mean(axis=1)
        return [group[i] for i in np.argsort(-mean, kind="stable")]


    def typical_styles(group: list, whole: list, styles: dict) -> list:
        """At most two styles to name a group by: on a quarter of it, and more there than in the whole."""
        here = Counter(s for a in group for s in sorted(styles.get(a, ())))
        there = Counter(s for a in whole for s in styles.get(a, ()))
        part = {s: n / len(group) for s, n in here.items()}
        often = [s for s in here if part[s] >= 0.25] or [s for s, _ in here.most_common(1)]
        return sorted(often, key=lambda s: -part[s] * math.log(max(part[s] / (there[s] / len(whole)), 1.01)))[:2]


    def bridges(players: dict, leaders: dict, galaxy: dict, most: int = 8) -> list:
        """The albums that tie two galaxies nearly by themselves.

        Args:
            players (dict): Per album who plays on it.
            leaders (dict): Per album the artists it is by.
            galaxy (dict): Per album its galaxy.
            most (int): At most so many.

        Returns:
            list: Each with the `album`, the `other` albums it reaches in the other galaxy, the two
                `galaxies`, and `ties`: how many there are between those two in all.
        """
        on = defaultdict(set)
        for album, who in players.items():
            if album in galaxy and leaders.get(album) and len(who) <= LINE_UP:
                for person in who:
                    on[person].add(album)
        between = defaultdict(set)
        for albums in on.values():
            for a, b in combinations(sorted(albums), 2):
                if galaxy[a] != galaxy[b] and not leaders[a] & leaders[b]:
                    between[tuple(sorted((galaxy[a], galaxy[b])))].add((a, b))
        all_over = Counter(a for ties in between.values() for tie in ties for a in tie)
        found = []
        for two, ties in between.items():
            count = Counter(a for tie in ties for a in tie)
            album = min(count, key=lambda a: (-count[a], -all_over[a], a))
            if count[album] * 2 >= len(ties):
                other = sorted(b if a == album else a for a, b in ties if album in (a, b))
                found.append({"album": album, "other": other, "galaxies": two, "ties": len(ties)})
        return sorted(found, key=lambda b: (-len(b["other"]), b["ties"], b["album"]))[:most]
    ```

Albums are numbers from 0 in it. `by_style`, `by_people` and `kin` come from `alike.py`:

```python
alike = (by_style + by_people) / 2          # for by_typical
tied = ties(by_style) + ties(by_people)     # for galaxies and groups
galaxy = galaxies(tied, last, qty_new)
```

- **`last`** is the last division, `ALONE` for a new or a loose album, and **`qty_new`** how many albums came since everything was divided. The first time both are left out.
- **The groups** follow the same rule: when the galaxies stay, so do they, and `join_small` finds the group of a new album. They are divided when the galaxies are.
- **The number of a galaxy**, after dividing again, is that of the last one it shares the most albums with, the largest first; otherwise the next free one.
- **`bridges`** takes `players` and `leaders` as [the scenes](scenes.md#code) do.
- **`related(a, b)`**, for `outsiders`: they share someone, or have two styles with a `kin` above 0.
- **The years** of a galaxy are those that the middle half of its albums is from. The year of an album is the earliest known, so not that of a later pressing.
- **The name of a galaxy** has the two artists with the most albums in it. `typical_styles` gives the styles, next to the whole collection for a galaxy and next to its galaxy for a group.

### Building it {#build}

In this order, each a pull request that works by itself:

1. **Derive it**, after [Close to it](close-to-it.md), which brings `alike.py`. `universe.py` as above, and a class `DeriveUniverse` that reads and stores, run by `DiscogsDerive.start`. A load works in a copy of the last database, so the last division is there to go on from. A load that fails here leaves the old database in place, as it does for the other steps ([D6](../decisions.md#d6)).

    | Table | Columns |
    | ----- | ------- |
    | `album_place` | `id_album` (the master, or minus the release), `id_release` to open, `id_galaxy` and `id_group` (empty for a loose one), `place` (0 is the middle), `is_outsider`, `is_new` (came after everything was divided) |
    | `galaxy` | `id_galaxy`, `id_group` (empty for the galaxy itself), `names_artist`, `names_style`, `year_from`, `year_to`, `qty_albums` |
    | `galaxy_line` | A row per line: `id_album` (where the bundle starts), `id_other` (the end of the line), `id_galaxy_1`, `id_galaxy_2`, `qty_ties` (between those two in all), `people` (at most three names) |

2. **The picture**, with the lines. `analytics/universe.py` works out the places, as `sky.py` does now, and takes its place in `first_page` in `home.py`, which already keeps the answer until the database changes. `sky.py`, `sky.js`, `sky.css` and `test_sky.py` go.
3. **An open galaxy**, with the card and an artist lit up. The guide and the screenshots.

What the sketch found out about drawing it:

- **A group** is a sunflower: star `k` at a distance of `6.44 × √(k + 0.3)` and an angle of `k × 137.5°`, with a radius of 4. Its own radius is `6.44 × √n + 9`. The outsiders are spread over a ring 5 outside that.
- **Groups in a galaxy, and galaxies in the sky**, are packed the largest first: each goes to the first free place on a spiral from the middle, stretched to the shape of the screen.
- **The order of the galaxies** is the best of 150 at random, always the same ones: of those at most 7% smaller than the largest that fits, the one with the shortest lines, where a crossing counts for 250 units. It took a second in the browser, so work it out once and keep it, not on every visit.
- **A bundle** is a set of curves (cubic Béziers) from one star, with the same two control points at 0.3 and 0.72 of the way to the middle of its ends. It tries nine bends, up to half its length to either side, and takes the one that crosses the fewest names, groups and other bundles.
- **The lines of a bundle** are faint as a group, not one by one: where they overlap they would otherwise be brighter.
- **An open galaxy needs places of its own**, with room for a name below each group: 32 units on a wide screen, 84 on a phone, and a width of at least 84 and 124. With the places of the overview the names were over the stars.
- **Names are HTML over the picture**, not text in it, so they stay the same size while it zooms. Their place follows from the zoom.
- **Pointing** takes the star nearest to it within 18 pixels, as a star is small.
- **All data** of the sketch, with the reasons of **Close to it**, was 84 kB compressed. The reasons can also be fetched when a card opens.
- **More than a thousand links** are too many to tab through. `one_stop.js` makes one stop of them, as in the sky; the galaxies are buttons.
