"""How alike albums are: by who is on them, and by styles that often go together."""

import math
from collections import Counter, defaultdict

import numpy as np

# How much a style counts that is only related, and from when two styles are
RELATED, KIN = 0.75, 0.12
# So many albums are close to one, and at most so many of those are by one artist. The page of a record shows the
# first few, and the television goes on with those that have a video
QTY_CLOSE, QTY_PER_ARTIST = 10, 2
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


def close_to(album: int, alike: np.ndarray, artists: dict, most: int = QTY_CLOSE) -> list:
    """The albums most like this one, by other artists, the most alike first and a few per artist."""
    mine, found, qty = artists.get(album, set()), [], Counter()
    # Rounded, so the last digits of a sum do not decide who goes first
    for other in np.argsort(-np.round(alike[album], 5), kind="stable").tolist():
        if len(found) == most or alike[album, other] <= 0:
            break
        by = artists.get(other, set())
        if not mine & by and all(qty[artist] < QTY_PER_ARTIST for artist in by):
            found.append(other)
            qty.update(by)
    return found


def leader(artist: int, names: dict, members: dict) -> int:
    """Who a group is named after, so "The Miles Davis Quintet" counts as Miles Davis."""
    name = names.get(artist, "").casefold()
    return min((m for m in members.get(artist, ()) if names.get(m) and names[m].casefold() in name), default=artist)
