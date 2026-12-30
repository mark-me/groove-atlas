---
icon: lucide/map
---

# A map of styles

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Planned | [#221](https://github.com/mark-me/groove-atlas/issues/221) | [Close to it](close-to-it.md) · [Connections along albums](along-albums.md) · [A collection to wander through](collection-pages.md) |

## Why

A record has two or three styles at Discogs, and there are some two hundred names. The tuner lists them, and nothing says that Hard Bop is next to Soul-Jazz, or what takes you from one to the other in your own collection.

## What you see

**Connections** gets a tab **Styles**: a map with the name of each style and a dot, larger with more of your albums. Styles that belong together are close to each other, with a line between the closest.

Choosing a style lights it up with its family, and dims the rest. Below the map is then, for each of them, how many albums have both, with their covers, and which artists have albums of either. Two buttons open the station of the style, in **Artists** and in **Records**.

## Rules

- **On the map** is a style that is on three or more of your albums. The page says how many are not.
- **How close two styles are** is what [Close to it](close-to-it.md) works out: often together on an album, or with the same artist.
- **A line** goes from each style to the three it is the closest to. One without family stands apart, below the others.
- **An album counts once**, whichever pressings you have ([D4](../decisions.md#d4)).
- **After a load** a style is where it was, and a new one comes next to its family. So you can learn your way around.
- **The colours** are those of [the pictures](index.md#pictures): yellow for what you have, coral for what is chosen. A style has no colour of its own.
- **The chosen style** is in the address.
- **As a list** below the map is every style with its family, for a phone too, where the map can be moved sideways.
- **With fewer than four styles** on the map there is no tab.

## Not included

Styles that you have no album of, a map of all music, and genres: a style belongs to several.

## Open questions

None.

## Done when

- [ ] Two styles that share more albums and artists are closer than two that share none, measured on the demo collection
- [ ] No name is over another, checked by a test
- [ ] After a load a style is where it was, checked by a test
- [ ] Every style leads to its station, and every line to the albums that have both
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Styles | 186, of which 102 are on three or more albums |
| Lines | 152 |
| Family closer on the map than two that are not | 0.92 of the pairs, where 0.5 is a guess |
| Names over each other | none |
| Moved with 70 albums added | nothing to speak of, and 278 of the 1,000 units when drawn anew |
| Time | 1.5 seconds, nearly all to move the names apart |

What the sketch found out about drawing it: a dot has a radius of `2 + 0.55 × √albums`, at most 9, and its name is below it, in a smaller size for a style on fewer than ten albums. A name needs an edge in the colour of the sky, as lines run behind it. The map is at least 900 pixels wide, and scrolls on a phone.

### The code {#code}

Tested in the trial, for `src/app_explorer/discogs_extractor/style_map.py`. The tests go to `tests/test_style_map.py`, with the functions imported in a fixture that uses `app_dir`: without it an import of the app waits for Redis.

??? example "style_map.py"

    ```python
    """A map of styles: the closer two are, the more they share albums and artists."""

    import math
    import random

    import igraph as ig
    import numpy as np

    # A style is on the map from so many albums on, and tied to so many of those closest to it
    ALBUMS, CLOSEST = 3, 3
    # The size of the map, and the room around a style for its name
    WIDTH, HEIGHT, ROOM = 1000, 640, (104, 26)
    # At most so many rounds of moving names off each other
    ROUNDS = 3000


    def ties(names: list, kin: np.ndarray, qty: dict) -> tuple[list, dict]:
        """The styles on the map, the most albums first, and how much those with a line are family.

        Args:
            names (list): The styles, as `style_kinship` gives them.
            kin (np.ndarray): How much each two are family.
            qty (dict): The number of albums per style.
        """
        shown = sorted((s for s in names if qty[s] >= ALBUMS), key=lambda s: (-qty[s], s))
        column = {s: i for i, s in enumerate(names)}
        lines = {}
        for one in shown:
            near = sorted((-kin[column[one], column[s]], s) for s in shown if s != one and kin[column[one], column[s]] > 0)
            for much, other in near[:CLOSEST]:
                lines[min(one, other), max(one, other)] = -much
        return shown, lines


    def places(shown: list, lines: dict, last: dict | None = None) -> dict:
        """Where each style is. With the `last` places, a style stays about where it was.

        Args:
            shown (list): The styles.
            lines (dict): How much two are family, for those with a line.
            last (dict | None): Where each style was after the last load.
        """
        if not shown:
            return {}
        if last:
            return _apart(shown, _from_last(shown, lines, last))
        index = {s: i for i, s in enumerate(shown)}
        graph = ig.Graph(n=len(shown), edges=[(index[a], index[b]) for a, b in lines])
        # Close family at a short distance
        graph.es["length"] = [1 / math.sqrt(much) for much in lines.values()]
        graph.vs["style"] = shown
        layouts = []
        ig.set_random_number_generator(random.Random(1))
        try:
            # Parts without a line between them are laid out one by one
            for part in sorted((p for p in graph.decompose() if p.vcount() > 1), key=lambda p: (-p.vcount(), p.vs["style"])):
                spots = np.array(part.layout_kamada_kawai(weights="length").coords)
                layouts.append(([index[s] for s in part.vs["style"]], spots))
        finally:
            ig.set_random_number_generator(random)
        return _apart(shown, _side_by_side(shown, layouts))


    def _side_by_side(shown: list, layouts: list) -> np.ndarray:
        """The largest part over the map, the small ones and the single styles in rows below it."""
        spots = [None] * len(shown)
        for part, spot in layouts[:1]:
            spot = spot - spot.min(axis=0)
            spot /= np.maximum(spot.max(axis=0), 1e-9)
            for i, (x, y) in zip(part, spot):
                # It takes the top five sixths
                spots[i] = (x * WIDTH, y * HEIGHT * 5 / 6)
        rest = [i for i in range(len(shown)) if spots[i] is None]
        # Those of one part next to each other
        order = {i: number for number, (part, _) in enumerate(layouts) for i in part}
        rest.sort(key=lambda i: (order.get(i, len(layouts)), i))
        a_row = max(1, WIDTH // ROOM[0])
        for k, i in enumerate(rest):
            spots[i] = (ROOM[0] / 2 + k % a_row * ROOM[0], HEIGHT * 5 / 6 + ROOM[1] * (1.5 + k // a_row))
        return np.array(spots, float)


    def _from_last(shown: list, lines: dict, last: dict) -> np.ndarray:
        """Everyone where they were, and a new style in the middle of its family."""
        near = {s: [b if a == s else a for a, b in lines if s in (a, b)] for s in shown}
        spots = []
        for s in shown:
            family = [last[x] for x in near[s] if x in last]
            spots.append(last.get(s) or tuple(np.mean(family, axis=0) if family else (WIDTH / 2, HEIGHT)))
        return np.array(spots, float)


    def _apart(shown: list, spots: np.ndarray) -> dict:
        """Moves styles until no name is over another, those with the most albums the least."""
        x, y = [float(v) + i * 1e-3 for i, v in enumerate(spots[:, 0])], [float(v) for v in spots[:, 1]]
        for _ in range(ROUNDS):
            is_free = True
            for i in range(len(x)):
                for j in range(i):
                    over_x, over_y = ROOM[0] - abs(x[i] - x[j]), ROOM[1] - abs(y[i] - y[j])
                    if over_x <= 0.01 or over_y <= 0.01:
                        continue
                    # Along the side where the least has to move. The first has the most albums
                    is_free, line, over = False, y if over_y < over_x else x, min(over_x, over_y) + 0.02
                    move = over if line[i] >= line[j] else -over
                    line[i] += 0.7 * move
                    line[j] -= 0.3 * move
            if is_free:
                break
        return {s: (round(x[i], 1), round(y[i], 1)) for i, s in enumerate(shown)}


    def between(one: str, other: str, styles: dict, artists: dict) -> tuple[list, list]:
        """What ties two styles: the albums that have both, and the artists with albums of either."""
        both = sorted(a for a, found in styles.items() if {one, other} <= found)
        of = [{x for a, found in styles.items() if s in found for x in artists.get(a, ())} for s in (one, other)]
        already = {x for a in both for x in artists.get(a, ())}
        return both, sorted((of[0] & of[1]) - already)
    ```

??? example "test_style_map.py"

    ```python
    from collections import Counter

    from app_explorer.discogs_extractor import alike  # and ROOM, between, places, ties of style_map


    STYLES = {i: {"Bop", "Modal"} for i in range(4)} | {i: {"Punk", "Oi"} for i in range(4, 8)} | {8: {"Bop"}, 9: {"Polka"}}


    def drawn(last=None):
        names, kin = alike.style_kinship(STYLES, {})
        shown, lines = ties(names, kin, Counter(s for found in STYLES.values() for s in found))
        return shown, lines, places(shown, lines, last)


    def test_only_styles_on_enough_albums_are_on_the_map_and_family_has_a_line():
        shown, lines, spots = drawn()

        assert shown == ["Bop", "Modal", "Oi", "Punk"]
        assert set(lines) == {("Bop", "Modal"), ("Oi", "Punk")} and set(spots) == set(shown)


    def test_no_name_is_over_another_and_the_same_collection_gives_the_same_map():
        _, _, spots = drawn()

        for one, (x, y) in spots.items():
            assert all(abs(x - a) >= ROOM[0] - 1 or abs(y - b) >= ROOM[1] - 1 for other, (a, b) in spots.items() if other != one)
        assert drawn()[2] == spots
        assert places([], {}) == {}


    def test_after_a_load_a_style_stays_where_it_was():
        last = {"Bop": (500, 300), "Oi": (100, 100), "Punk": (300, 100)}

        spots = drawn(last)[2]

        assert spots["Oi"] == (100, 100) and spots["Punk"] == (300, 100)
        # The new one is next to its family
        assert abs(spots["Modal"][0] - 500) < 2 * ROOM[0] and abs(spots["Modal"][1] - 300) < 2 * ROOM[1]


    def test_between_two_styles_are_the_albums_with_both_and_the_artists_of_either():
        styles, artists = {0: {"Bop", "Modal"}, 1: {"Bop"}, 2: {"Modal"}}, {0: {1}, 1: {1, 2}, 2: {2}}

        assert between("Bop", "Modal", styles, artists) == ([0], [2])
    ```

### Building it {#build}

One pull request, after **Close to it**, which brings `alike.py`:

- **A class `DeriveStyleMap`**, run by `DiscogsDerive.start` after `DeriveAlike`, fills `style_place` (`name_style`, `qty_albums`, `x`, `y`) and `style_line` (`name_style`, `name_other`, `kinship`). A load works in a copy of the last database, so the last places are there to go on from. A load that fails here leaves the old database in place ([D6](../decisions.md#d6)).
- **The route `/styles`**, with `style=` for the one that is chosen, and a tab in `connections`. `between` works out the panel, when a style is chosen.
- `Genre_Styles`, which no page uses, can go.
