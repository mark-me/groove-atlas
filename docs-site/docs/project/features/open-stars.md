---
icon: lucide/sparkles
---

# What you miss, in your own universe

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Planned | [#224](https://github.com/mark-me/groove-atlas/issues/224) | [Your collection as a universe](universe.md) · [Details of the albums you miss](album-details.md) · [A page for an album you miss](album-you-miss.md) · [Not for me](not-for-me.md) · [Close to it](close-to-it.md) |

## Why

**Discover** puts what most people have first. It does not say which of the albums you miss belongs with what you already love, and why.

## What you see

In an open galaxy, open circles are between your stars: albums you miss that belong there. Each is next to the albums of yours it is the most like.

Choosing one draws a line to those albums and shows a card: the title, the artist and the year, and for each of yours why, such as a player they share or their styles. The card leads to [the page of the album](album-you-miss.md), and has **Not for me**.

A switch turns them off. The overview of all galaxies has no open stars; the name of a galaxy says how many there are.

## Rules

- **Which albums**: those that you miss by an artist of your collection, as in **Discover**, and that have [their details](album-details.md). The page says for how many they are not there yet.
- **Where it goes**: to the galaxy, and the group in it, with which it has the strongest ties by people and by style, worked out as for an album of yours.
- **Which ones are shown**: at most twelve per galaxy, those that fit best with albums by *others*. How much it is like the other albums of the same artist does not count, as you know that already.
- **One per artist**, and a group counts as who it is named after.
- **Hidden is hidden**: what is **Not for me** is no open star, and the next one takes its place.
- **Any version counts** as having it ([D4](../decisions.md#d4)). One that you buy becomes a star with the next load.
- **An open circle** is what you do not have, as in [the other pictures](index.md#pictures), so the difference is not in the colour alone.
- **They move nothing**: your own stars are where they are without them.
- **The list** below the picture has them per galaxy, with what they belong with.

## Not included

Albums by artists you have nothing of, prices, and learning from what you hide.

## Open questions

- **Who is on it** follows from the tracks: Discogs has no other credits for an album you miss. In the trial that made hardly any difference. Is that so for rock too, where tracks name fewer people? Look at it on the page first.

## Done when

- [ ] A missed album is as alike to yours as it would be when you had it, checked by a test
- [ ] Nothing that you have, or that is hidden with **Not for me**, is an open star, checked by a test
- [ ] Every open star says which albums of yours it belongs with, and why
- [ ] It says for how many albums the details are not there yet
- [ ] The time and memory it adds to a load are measured
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

The app cannot be tried on what it does not have yet, so 280 albums of the collection were left out, as if they were missed, with only what Discogs tells about a missed album.

| What is known of an album | In the right galaxy |
| ------------------------- | ------------------- |
| The artist, the styles, and who is on the tracks | 96% |
| All its credits | 97% |
| Only the styles | 83% |
| Only the artist | 78% |
| Going by where most albums of the artist are | 74% |

The right galaxy is the one the album had when nothing was left out, so it helped to make it: with albums that really are new it can be a little less. That someone will like what is shown is not measured, as only the owner can say so. With 7,000 missed albums it took 1.7 seconds and 530 MB, that of the universe included.

What the sketch found out about drawing it: an open star is at the free place nearest to the middle of the albums it belongs with, found by going around in circles 3 units apart. A place is free at 9.6 units from a star and 14 from another open one. For that the stars have to be 1.75 times as far apart as in the overview, which an open galaxy does anyway.

### The code {#code}

Tested in the trial, for `src/app_explorer/discogs_extractor/open_stars.py`. The tests go to `tests/test_open_stars.py`, with the functions imported in a fixture that uses `app_dir`: without it an import of the app waits for Redis.

??? example "open_stars.py"

    ```python
    """Finds a place in the universe for the albums you miss, next to those of yours they belong with."""

    import math
    from collections import Counter

    import numpy as np

    from .alike import RELATED, rarity

    # As in universe.py: an album goes by so many of those most like it, by people and by style
    NEIGHBOURS = 15
    # How well an album fits follows from so many albums by others. So many per galaxy are shown
    BY_OTHERS, SHOWN = 4, 12


    def toward_by_people(missed: list, people: dict, qty: int) -> np.ndarray:
        """How alike each missed album is to each of yours, by who is on them.

        Args:
            missed (list): Per missed album who is on it.
            people (dict): Per album of yours who is on it.
            qty (int): The number of albums of yours.
        """
        weight = rarity(people, qty)
        once = math.log(qty) if qty > 1 else 1.0
        length = {a: math.sqrt(sum(weight[p] ** 2 for p in who)) or 1 for a, who in people.items()}
        on = {}
        for album, who in people.items():
            for person in who:
                on.setdefault(person, []).append(album)
        found = np.zeros((len(missed), qty), np.float32)
        for row, who in enumerate(missed):
            # Someone who is on none of yours makes it less alike, as on an album of yours
            size = math.sqrt(sum(weight.get(p, once) ** 2 for p in who)) or 1
            for person in who & on.keys():
                for album in on[person]:
                    found[row, album] += weight[person] ** 2 / (size * length[album])
        return found


    def toward_by_style(missed: list, styles: dict, names: list, kin: np.ndarray, qty: int) -> np.ndarray:
        """How alike each missed album is to each of yours, by style. `names` and `kin` are of yours."""
        weight, column = rarity(styles, qty), {s: i for i, s in enumerate(names)}

        def table(sets: list) -> np.ndarray:
            found = np.zeros((len(sets), len(names)))
            for row, having in enumerate(sets):
                for s in having & column.keys():
                    found[row, column[s]] = weight[s]
            return found

        one, other = table(missed), table([styles.get(a, set()) for a in range(qty)])
        counts = np.where(np.eye(len(names)) > 0, 1, RELATED * kin)
        lengths = [np.sqrt(np.maximum(((t @ counts) * t).sum(axis=1), 1e-9)) for t in (one, other)]
        alike = (one @ counts @ other.T) / np.outer(*lengths)
        alike[alike < 0.05] = 0
        return alike


    def ties_of(toward: np.ndarray, mean: float) -> np.ndarray:
        """The strongest ties of each missed album. `mean` is that of the ties between yours."""
        kept = np.zeros_like(toward)
        best = np.argsort(-toward, axis=1, kind="stable")[:, :NEIGHBOURS]
        np.put_along_axis(kept, best, np.take_along_axis(toward, best, axis=1), axis=1)
        return kept / mean


    def place(tied: np.ndarray, parts: np.ndarray) -> np.ndarray:
        """The part of yours each missed album has the strongest ties with, -1 for one without any."""
        ids = sorted(set(parts.tolist()) - {-1})
        if not ids:
            return np.full(len(tied), -1)
        pull = np.stack([tied[:, parts == i].sum(axis=1) / math.sqrt((parts == i).sum()) for i in ids], axis=1)
        return np.where(pull.max(axis=1) > 0, np.array(ids)[pull.argmax(axis=1)], -1)


    def choose(toward: np.ndarray, parts: np.ndarray, by: list, artists: dict) -> list:
        """Which missed albums to show: those that fit best with albums by others, one per artist.

        Args:
            toward (np.ndarray): The average of how alike they are by people and by style.
            parts (np.ndarray): The galaxy of each missed album.
            by (list): Per missed album the artists it is by.
            artists (dict): Per album of yours the artists it is by.

        Returns:
            list: Each with the `missed` album, its `part`, and the albums of yours it is `next_to`.
        """
        fits, near = np.zeros(len(toward)), []
        for row, alike in enumerate(toward):
            order = [int(a) for a in np.argsort(-alike, kind="stable")[:60] if alike[a] > 0]
            others = [a for a in order if not by[row] & artists.get(a, set())][:BY_OTHERS]
            fits[row] = alike[others].sum() / BY_OTHERS
            near.append(others)
        shown, qty, had = [], Counter(), set()
        for row in np.argsort(-fits, kind="stable").tolist():
            part = int(parts[row])
            if part == -1 or not near[row] or qty[part] == SHOWN or by[row] & had:
                continue
            qty[part] += 1
            had |= by[row]
            shown.append({"missed": row, "part": part, "next_to": near[row]})
        return shown
    ```

??? example "test_open_stars.py"

    ```python
    import numpy as np

    from app_explorer.discogs_extractor import alike  # and choose, place, ties_of, toward_by_people, toward_by_style of open_stars


    def test_a_missed_album_is_as_alike_as_it_would_be_when_you_had_it():
        people = {0: {1, 2}, 1: {2, 3}, 2: {4}, 3: {1, 2, 3}}
        styles = {0: {"Bop"}, 1: {"Bop", "Modal"}, 2: {"Punk"}, 3: {"Modal"}}
        names, kin = alike.style_kinship(styles, {})

        found_people = toward_by_people([people[0]], people, 4)
        found_style = toward_by_style([styles[0]], styles, names, kin, 4)

        assert np.allclose(found_people[0, 1:], alike.alike_by_people(people, 4)[0, 1:])
        assert np.allclose(found_style[0, 1:], alike.alike_by_style(styles, names, kin, 4)[0, 1:])


    def test_a_missed_album_goes_where_its_people_and_styles_are_and_without_them_nowhere():
        toward = np.array([[0.9, 0.8, 0.1], [0, 0, 0.4], [0, 0, 0]])

        assert place(ties_of(toward, 0.5), np.array([3, 3, 7])).tolist() == [3, 7, -1]
        assert place(toward, np.array([-1, -1, -1])).tolist() == [-1, -1, -1]


    def test_of_an_artist_one_missed_album_is_shown_next_to_albums_by_others():
        toward = np.array([[0.9, 0.5, 0.4], [0.9, 0.6, 0.4], [0.9, 0, 0]])

        shown = choose(toward, np.array([0, 0, 0]), [{1}, {1}, {1, 2}], {0: {1}, 1: {5}, 2: {6}})

        assert shown == [{"missed": 1, "part": 0, "next_to": [1, 2]}]
    ```

### Building it {#build}

Two pull requests:

1. **Find a place for them** ([#225](https://github.com/mark-me/groove-atlas/issues/225)). A class `DeriveOpenStars`, run by `DiscogsDerive.start` after the universe, fills two tables. It stores three times as many per galaxy as are shown, so `SHOWN` is 36 there, as some can be hidden later. It reads `album`, `album_styles` and `album_track_artists`, with `on_the_record` of `roles.py` for who counts, and the artist from `artist_masters`. The `mean` of `ties_of` is that of the ties between your own albums, by people and by style apart, as `ties` in `universe.py` uses it: have it return that too. `place` runs twice: for the galaxy, and for the group in it. For `choose`, the artists go through `leader`.

    | Table | Columns |
    | ----- | ------- |
    | `open_star` | `type` and `id_album`, as in `album`, `id_galaxy`, `id_group`, `place` (0 fits best) |
    | `open_star_next` | `type`, `id_album`, `id_other` (yours), `place`, `people`, `styles` and `related`, as in `album_close` |

2. **Show them** ([#226](https://github.com/mark-me/groove-atlas/issues/226)), after **Not for me** and the open galaxy. What is hidden is left out when the page is made, and then the first twelve are taken.
