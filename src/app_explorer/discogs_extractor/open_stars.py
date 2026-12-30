"""Finds a place in the universe for the albums you miss, next to those of yours they belong with."""

import math
from collections import Counter

import numpy as np

from .alike import RELATED, rarity

# As in universe.py: an album goes by so many of those most like it, by people and by style
NEIGHBOURS = 15
# How well an album fits follows from so many albums by others. So many per galaxy are shown
BY_OTHERS, SHOWN = 4, 12
# So many are kept, as some can be hidden later
KEPT = 3 * SHOWN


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


def fit(toward: np.ndarray, by: list, artists: dict) -> tuple[np.ndarray, list]:
    """How well each missed album fits with albums by others.

    Args:
        toward (np.ndarray): The average of how alike they are by people and by style.
        by (list): Per missed album the artists it is by.
        artists (dict): Per album of yours the artists it is by.

    Returns:
        tuple[np.ndarray, list]: The higher, the better; and the albums of yours it goes by.
    """
    fits, near = np.zeros(len(toward)), []
    for row, alike in enumerate(toward):
        order = [int(a) for a in np.argsort(-alike, kind="stable")[:60] if alike[a] > 0]
        others = [a for a in order if not by[row] & artists.get(a, set())][:BY_OTHERS]
        fits[row] = alike[others].sum() / BY_OTHERS
        near.append(others)
    return fits, near


def choose(fits: np.ndarray, near: list, parts: np.ndarray, by: list) -> list:
    """Which missed albums to keep: those that fit best, one per artist.

    Args:
        fits (np.ndarray): How well each fits, as `fit` gives it.
        near (list): The albums of yours that goes by.
        parts (np.ndarray): The galaxy of each missed album.
        by (list): Per missed album the artists it is by.

    Returns:
        list: Each with the `missed` album, its `part`, and the albums of yours it is `next_to`.
    """
    shown, qty, had = [], Counter(), set()
    for row in np.argsort(-fits, kind="stable").tolist():
        part = int(parts[row])
        if part == -1 or not near[row] or qty[part] == KEPT or by[row] & had:
            continue
        qty[part] += 1
        had |= by[row]
        shown.append({"missed": row, "part": part, "next_to": near[row]})
    return shown
