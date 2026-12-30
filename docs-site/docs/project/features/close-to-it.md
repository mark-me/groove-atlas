---
icon: lucide/footprints
---

# Close to it

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Planned | [#205](https://github.com/mark-me/groove-atlas/issues/205) | [A new page for a record](record-page.md) · [Your collection as a universe](universe.md) · [D5](../decisions.md#d5) |

## Why

The page of a record leads to the other records of the people on it, one person at a time. It does not say which albums are closest to this one as a whole, and nothing leads to an album that sounds alike without anyone in common.

## What you see

On the page of a record, **Close to it** shows up to four albums of your collection by other artists. With each is why: "Both with Mick Ronson · Both Glam", or "Blues Rock is close to Electric Blues". Choosing one opens its page, which has a **Close to it** of its own. So you walk from album to album through your collection.

## Rules

- **Only albums by others.** One that shares an artist with this album is on the page of that artist already.
- **An album is there once**, however many pressings you have ([D4](../decisions.md#d4)). It is the master release, or the release when there is no master, and leads to the pressing that was added first.
- **People and style count as much as each other.** Who is rare says more than who is on many albums, and the same goes for a style.
- **Who is on it** follows [D5](../decisions.md#d5), with `roles.py`. "Various", "No Artist" and "Unknown Artist" are nobody.
- **The reason** names at most three people and at most three styles they share. When they share no style, it names the two that are the closest family. There is always a reason.
- **An album with nothing close to it** has no such part on its page.
- **It is worked out in a load.** A database from before this has no such part until the next one.

## Not included

Albums you do not have, as who is on those is not loaded, and a list of more than four.

## Open questions

- **Does one artist fill it?** Up to four albums by one other artist can be there. Look at it on a real collection first; at most two per artist is the fix.

## Done when

- [ ] Each reason is true, checked by a test
- [ ] No album by one of its own artists is there, nor one twice, checked by a test
- [ ] Two styles that are often together are family, and two that never are, are not, checked by a test
- [ ] The same collection gives the same albums, checked by a test
- [ ] It works for an album without styles, without credits, and for the only one in a collection
- [ ] The user guide and its screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

1. **Alike by people**: the cosine of who is on two albums, where someone on few albums counts for more. Those on one album only count in the length, so a large line-up counts for less per person.
2. **Which styles are family**: how often two styles are together on an album, or with the same artist (that counts for 0.7), next to how often each is there. Below 0.12 they are not.
3. **Alike by style**: as with people, where a related style counts in part.

It was tried on a collection of 1,412 albums. How well does style alone tell pairs of albums by one artist from other pairs, with what is related taken from the albums only? Without related styles 0.79, with them 0.84, and with styles related at random 0.79, where 0.5 is a guess.

### The code {#code}

Tested in the trial. It goes in `src/app_explorer/discogs_extractor/alike.py`, and [the universe](universe.md) and [the scenes](scenes.md) use it too. It needs `numpy` in `pyproject.toml`, in the version that fits pandas: now it is only there because pandas needs it.

??? example "alike.py"

    ```python
    """How alike albums are: by who is on them, and by styles that often go together."""

    import math
    from collections import Counter, defaultdict

    import numpy as np

    # How much a style counts that is only related, and from when two styles are
    RELATED, KIN = 0.75, 0.12
    # An album with more players than this ties everyone: a compilation or an orchestra
    LINE_UP = 40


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


    def close_to(album: int, alike: np.ndarray, artists: dict, most: int = 4) -> list:
        """The albums most like this one, by other artists."""
        mine = artists.get(album, set())
        found = [int(b) for b in np.argsort(-alike[album], kind="stable")[:40] if alike[album, b] > 0]
        return [b for b in found if not mine & artists.get(b, set())][:most]


    def leader(artist: int, names: dict, members: dict) -> int:
        """Who a group is named after, so "The Miles Davis Quintet" counts as Miles Davis."""
        name = names.get(artist, "").casefold()
        return min((m for m in members.get(artist, ()) if names.get(m) and names[m].casefold() in name), default=artist)
    ```

Albums are numbers from 0 in it:

```python
names, kin = style_kinship(styles, artists)          # {album: {style}}, {album: {id_artist}}
by_style = alike_by_style(styles, names, kin, qty)
by_people = alike_by_people(people, qty)             # {album: {id_artist}}, the artists included
closest = close_to(album, (by_style + by_people) / 2, artists)
```

`leader` and `LINE_UP` are for the other two.

### Building it {#build}

One pull request:

- **A class `DeriveAlike`**, run by `DiscogsDerive.start` after the network, fills the table `album_close`: `id_album` (the master, or minus the release), `id_other`, `id_release` to open, `place`, `people` (at most three names), `styles` (at most three), and `related` (a pair, when no style is shared). A load that fails here leaves the old database in place, as with the other steps ([D6](../decisions.md#d6)).
- **The page of a record** reads it. `analytics/releases.py` or `people.py` is the place, whichever makes that page then.
