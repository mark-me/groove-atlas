---
icon: lucide/orbit
---

# Your collection as a universe

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Planned | [#202](https://github.com/mark-me/groove-atlas/issues/202) | [Your collection as a starry sky](starry-sky.md) · [A new first page](home-page.md) · [A new page for a record](record-page.md) · [Connections](connections.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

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
- **Choosing a star** in an open galaxy shows a card with the album, and **Close to it**: up to four albums by others, each with the reason, such as "Both with Mick Ronson · Both Glam". Choosing one goes there, so you can walk on from album to album.

## Rules

- **An album is a star once**, however many pressings you have ([D4](../decisions.md#d4)). It is the master release, or the release when there is no master. The star leads to the page of the pressing that was added first.
- **Who is on it** follows [D5](../decisions.md#d5), with `roles.py`: playing, singing, arranging, conducting and producing. "Various" and "No Artist" are nobody.
- **The colours** follow [what the pictures share](index.md#pictures): yellow for what you have, coral for what is chosen or lit up. A galaxy has no colour of its own: its place and its name say which it is.
- **An outsider** is related to at most 10% of its group. The card says so. When Discogs has no style for the album, the card says that too, as that is nearly always the reason.
- **A small group stays whole.** One that is too small to stand alone joins another in one piece, so the five albums of one band are never spread over three groups.
- **The numbers stay**: a galaxy keeps its number after a load, so its address goes on working.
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
| Both | 10, of 26 to 235 albums | 29 |

The owner recognised the ten as corners of the collection. What else came out of it:

- **Styles as points in the network** do not work: a style as common as Alternative Rock ties hundreds of albums, so everything is close to everything. As a measure of how alike two albums are, they do.
- **Related styles** make it better. Without them Electric Blues is as far from Blues Rock as from Synth-pop. Of the twenty outsiders with a style, seven were left. As a check: how well does style alone tell pairs of albums by one artist from other pairs, with what is related taken from the albums only? That went from 0.79 to 0.84, where 0.5 is a guess. Styles made related at random gave 0.79.
- **Moving a small group album by album** pulled bands apart. As a whole it does not.
- **A load changes the galaxies a little.** The table has how much of the division stays, 1 being all of it, as the average of three tries. Starting from the last division helps, but not always.

    | Albums added | From scratch | From the last division |
    | ------------ | ------------ | ---------------------- |
    | 15 | 0.91 | 0.96 |
    | 70 | 0.89 | 0.90 |
    | 140 | 0.82 | 0.90 |

- **Musicians to discover** and **surprising ties** gave little: mostly producers, and other names of the same artist. They would need players and producers apart.

### Where it falls short {#gaps}

- **Albums without a style** at Discogs were 60 of the 67 outsiders.
- **Small worlds** have no corner of their own. A few Latin albums among a thousand of rock and jazz end up between ballads, hard bop or pop.
- **Labels that differ and music that does not**: "Bop" and "Bop, Hard Bop" are two groups.
- **The place of a galaxy**, and of a star within its group, says nothing yet. Only the distance to the middle does.
- **Names by style** can miss the point, as when nearly all of a group is one artist.

## Open questions

Each with what the trial suggests.

- **Does it replace the sky, or come next to it?** Replace: two pictures of the same collection ask for a choice nobody needs. The list of artists by genre then goes too; **Artists** can filter by genre.
- **What about the lines** between the galaxies? Leave them out. An artist that is lit up shows the same, and more.
- **Ten galaxies, or eleven?** Ten, as those were recognised. Eleven stayed the same a little better when albums were left out.
- **An album without a style**: use its genre? Try it first. It gives those albums a place, but a coarse one.
- **Is it opened again after a week?** The sketch is there to find out. If not, **Close to it** on [the page of a record](record-page.md) may be worth more than the picture, and needs only the first two steps [below](#build).

## Done when

- [ ] Every album of the collection is in the picture once, and in the list, checked by a test
- [ ] The same collection gives the same galaxies, and a load without new records changes nothing, checked by a test
- [ ] A small group is never pulled apart, checked by a test
- [ ] Each reason under **Close to it** is true, checked by a test
- [ ] It works without records, with one, with forty and with four thousand
- [ ] No name is over a star or another name, on a wide screen and on one of 360 pixels
- [ ] Everything can be reached with the keyboard, and nothing moves for who asked their device for less motion
- [ ] The first page opens as fast as it does now, measured
- [ ] The user guide and its screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

```mermaid
flowchart LR
    People["Who is on it"] --> P["Alike by people"]
    Styles["Styles"] --> Kin["Which styles<br>are family"] --> S["Alike by style"]
    P --> Ties["The 15 strongest ties<br>of each album, added"]
    S --> Ties
    Ties --> Galaxies["Galaxies"] --> Groups["Groups"] --> Outsiders["Outsiders"]
```

1. **Alike by people**: the cosine of who is on two albums, where someone on few albums counts for more. Those on one album only count in the length, so a large line-up counts for less per person.
2. **Which styles are family**: how often two styles are together on an album, or with the same artist (that counts for 0.7), next to how often each is there. Below 0.12 they are not.
3. **Alike by style**: as with people, where a related style counts in part.
4. **Ties**: each album keeps its 15 strongest of each kind. Both kinds are scaled to an average of 1 and added.
5. **Galaxies**: the Leiden method of igraph, at the resolution that comes closest to ten. A galaxy has at least one seventieth of the albums.
6. **Groups**: the same within each galaxy of sixty albums or more, in the most groups up to five, of at least eight albums.

| Measured | 1,412 albums | 4,000 albums |
| -------- | ------------ | ------------ |
| Galaxies | 0.8 seconds | 4.3 seconds |
| With groups and outsiders | 1.1 seconds | not measured |
| Memory | 160 MB | 498 MB |

The 4,000 were drawn from the 1,412, with repeats.

### The code {#code}

This module was run on the collection and gives the division of the sketch. It has no database in it, so it can be tested by itself. It fits `src/app_explorer/discogs_extractor/`, and needs `numpy` in `pyproject.toml`, in the version that fits pandas: now it is only there because pandas needs it.

??? example "universe.py"

    ```python
    """Divides the albums of a collection into galaxies, and those into groups.

    Two albums are alike when the same people are on them, or when their styles often go together.
    """

    import math
    import random
    from collections import Counter, defaultdict

    import igraph as ig
    import numpy as np

    # An album is tied to so many of those most like it, by people and by style
    NEIGHBOURS = 15
    # How much a style counts that is only related, and from when two styles are
    RELATED, KIN = 0.75, 0.12
    # So many galaxies is what to aim for, by trying these resolutions
    GALAXIES, RESOLUTIONS = 10, (0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0, 1.3)
    # A galaxy from so many albums on is divided, in at most so many groups of at least so many albums
    DIVIDE, GROUPS, GROUP = 60, 5, 8
    GROUP_RESOLUTIONS = (0.3, 0.5, 0.7, 0.9, 1.1, 1.4)
    # An outsider is related to at most this part of its group
    OUTSIDER = 0.1
    ALONE = -1


    def rarity(having: dict, qty: int) -> dict:
        """How much it says that two albums share a feature: the rarer, the more."""
        return {f: math.log(qty / n) for f, n in Counter(f for fs in having.values() for f in fs).items()}


    def alike_by_people(people: dict, qty: int) -> np.ndarray:
        """How alike the albums are by who is on them. A large line-up counts for less per person."""
        weight = rarity(people, qty)
        # Who is on one album ties nothing, and would make the table many times as wide
        on = Counter(f for found in people.values() for f in found)
        column = {f: i for i, f in enumerate(sorted(f for f, n in on.items() if n > 1))}
        table = np.zeros((qty, len(column)), np.float32)
        for album, found in people.items():
            length = math.sqrt(sum(weight[f] ** 2 for f in found)) or 1
            for f in found & column.keys():
                table[album, column[f]] = weight[f] / length
        return _off(table @ table.T)


    def style_kinship(styles: dict, artists: dict) -> tuple[list, np.ndarray]:
        """Which styles are family: often together on an album, or with the same artist."""
        names = sorted({s for found in styles.values() for s in found})
        column = {s: i for i, s in enumerate(names)}

        def together(sets: list) -> np.ndarray:
            table = np.zeros((len(sets), len(names)))
            for row, found in enumerate(sets):
                table[row, [column[s] for s in found]] = 1
            count = table.T @ table
            each = np.diag(count)
            # The 2 keeps styles that are there once or twice from being family by chance
            return count / (np.sqrt(np.outer(each, each)) + 2)

        of_artist = defaultdict(set)
        for album, who in artists.items():
            for artist in who:
                of_artist[artist] |= styles.get(album, set())
        kin = np.maximum(together([s for s in styles.values() if s]), 0.7 * together([s for s in of_artist.values() if s]))
        kin[kin < KIN] = 0
        np.fill_diagonal(kin, 1)
        return names, kin


    def alike_by_style(styles: dict, names: list, kin: np.ndarray, qty: int) -> np.ndarray:
        """How alike the albums are by style, where a related style counts in part."""
        weight = rarity(styles, qty)
        column = {s: i for i, s in enumerate(names)}
        table = np.zeros((qty, len(names)))
        for album, found in styles.items():
            for s in found:
                table[album, column[s]] = weight[s]
        counts = np.where(np.eye(len(names)) > 0, 1, RELATED * kin)
        alike = table @ counts @ table.T
        length = np.sqrt(np.maximum(np.diag(alike), 1e-9))
        alike /= np.outer(length, length)
        alike[alike < 0.05] = 0
        return _off(alike)


    def _off(alike: np.ndarray) -> np.ndarray:
        np.fill_diagonal(alike, 0)
        return alike


    def ties(alike: np.ndarray) -> np.ndarray:
        """Only the strongest ties of each album, with 1 as their average, so two kinds can be added."""
        kept = np.zeros_like(alike)
        for album, row in enumerate(alike):
            best = np.argsort(-row, kind="stable")[:NEIGHBOURS]
            kept[album, best] = row[best]
        kept = np.maximum(kept, kept.T)
        return kept / kept[kept > 0].mean() if kept.any() else kept


    def divide(tied: np.ndarray, resolution: float, start: list | None = None) -> np.ndarray:
        """Leiden: albums with more ties to each other than to the rest get the same number."""
        one, other = np.nonzero(np.triu(tied))
        graph = ig.Graph(n=len(tied), edges=list(zip(one.tolist(), other.tolist())))
        ig.set_random_number_generator(random.Random(1))
        try:
            found = graph.community_leiden(
                objective_function="modularity", weights=tied[one, other].tolist(), resolution=resolution,
                n_iterations=10, initial_membership=start,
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


    def galaxies(tied: np.ndarray, start: list | None = None) -> np.ndarray:
        """The galaxy of each album, ALONE for one without. Aims for GALAXIES of them."""
        least = max(3, round(len(tied) / 70))
        found = [join_small(divide(tied, r, start), tied, least) for r in RESOLUTIONS]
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


    def close_to(album: int, alike: np.ndarray, artists: dict, most: int = 4) -> list:
        """The albums most like this one, by other artists."""
        mine = artists.get(album, set())
        found = [int(b) for b in np.argsort(-alike[album], kind="stable")[:40] if alike[album, b] > 0]
        return [b for b in found if not mine & artists.get(b, set())][:most]
    ```

Albums are numbers from 0 in it. This is how it goes together:

```python
names, kin = style_kinship(styles, artists)          # {album: {style}}, {album: {id_artist}}
by_style = alike_by_style(styles, names, kin, qty)
by_people = alike_by_people(people, qty)             # {album: {id_artist}}, the artists included
alike = (by_style + by_people) / 2                   # for by_typical and close_to
tied = ties(by_style) + ties(by_people)              # for galaxies and groups
galaxy = galaxies(tied, start)
```

- **`start`** is the last division: the galaxy per album, with a number of its own for each new or loose album, and all numbers from 0 without a gap. None the first time.
- **The number of a galaxy** is that of the last one it shares the most albums with, the largest first; otherwise the next free one.
- **`related(a, b)`**, for `outsiders`: they share someone, or have two styles with a `kin` above 0.
- **The years** of a galaxy are those that the middle half of its albums is from. The year of an album is the earliest known, so not that of a later pressing.
- **The name of a galaxy** has the two artists with the most albums in it. `typical_styles` gives the styles, next to the whole collection for a galaxy and next to its galaxy for a group.

### Building it {#build}

In this order, each a pull request that works by itself:

1. **Derive it.** `universe.py` as above, and a class `DeriveUniverse` that reads and stores, run by `DiscogsDerive.start` after the network. A load works in a copy of the last database, so the last division is there to start from. A load that fails here leaves the old database in place, as it does for the other steps ([D6](../decisions.md#d6)).

    | Table | Columns |
    | ----- | ------- |
    | `album_place` | `id_album` (the master, or minus the release), `id_release` to open, `id_galaxy` and `id_group` (empty for a loose one), `place` (0 is the middle), `is_outsider` |
    | `galaxy` | `id_galaxy`, `id_group` (empty for the galaxy itself), `names_artist`, `names_style`, `year_from`, `year_to`, `qty_albums` |
    | `album_close` | `id_album`, `id_other`, `place`, `names_shared` (at most three people), `styles_shared` (at most three), `styles_related` (a pair, when none are shared) |

2. **Close to it** on the page of a record, from `album_close`. Small, and of use without the picture.
3. **The picture.** `analytics/universe.py` works out the places, as `sky.py` does now, and takes its place in `first_page` in `home.py`, which already keeps the answer until the database changes. `sky.py`, `sky.js`, `sky.css` and `test_sky.py` go.
4. **An open galaxy**, with the card and an artist lit up. The guide and the screenshots.

What the sketch found out about drawing it:

- **A group** is a sunflower: star `k` at a distance of `6.44 × √(k + 0.3)` and an angle of `k × 137.5°`, with a radius of 4. Its own radius is `6.44 × √n + 9`. The outsiders are spread over a ring 5 outside that.
- **Groups in a galaxy, and galaxies in the sky**, are packed the largest first: each goes to the first free place on a spiral from the middle, stretched to the shape of the screen.
- **An open galaxy needs places of its own**, with room for a name below each group: 32 units on a wide screen, 84 on a phone, and a width of at least 84 and 124. With the places of the overview the names were over the stars.
- **Names are HTML over the picture**, not text in it, so they stay the same size while it zooms. Their place follows from the zoom.
- **Pointing** takes the star nearest to it within 18 pixels, as a star is small.
- **All data** of the sketch, with the reasons of **Close to it**, was 84 kB compressed. The reasons can also be fetched when a card opens.
- **More than a thousand links** are too many to tab through. `one_stop.js` makes one stop of them, as in the sky; the galaxies are buttons.
