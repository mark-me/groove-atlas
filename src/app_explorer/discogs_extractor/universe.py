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


def ties(alike: np.ndarray) -> tuple[np.ndarray, float]:
    """Only the strongest ties of each album, with 1 as their average, so two kinds can be added.

    Args:
        alike (np.ndarray): How alike the albums are, by people or by style.

    Returns:
        tuple[np.ndarray, float]: The ties, and what their average was. That is 1 without any.
    """
    kept = np.zeros_like(alike)
    for album, row in enumerate(alike):
        best = np.argsort(-row, kind="stable")[:NEIGHBOURS]
        kept[album, best] = row[best]
    kept = np.maximum(kept, kept.T)
    mean = float(kept[kept > 0].mean()) if kept.any() else 1.0
    return kept / mean, mean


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


def galaxies(tied: np.ndarray) -> np.ndarray:
    """The galaxy of each album, ALONE for one without. Aims for GALAXIES of them."""
    least = max(3, round(len(tied) / 70))
    found = [join_small(divide(tied, resolution), tied, least) for resolution in RESOLUTIONS]
    return min(found, key=lambda parts: abs(len(set(parts.tolist()) - {ALONE}) - GALAXIES))


def is_outdated(qty: int, qty_new: int) -> bool:
    """Whether so many of the albums came after the last division that it is time for another."""
    return qty_new > RENEW * qty


def add_new(last: np.ndarray, tied: np.ndarray) -> np.ndarray:
    """Leaves every album where it is, and gives those that are ALONE a place where they have the strongest ties.

    Args:
        last (np.ndarray): The part each album is in, ALONE for a new album and a loose one.
        tied (np.ndarray): The ties.
    """
    parts = last.copy()
    while True:
        names, sizes = np.unique(parts[parts != ALONE], return_counts=True)
        loose = np.nonzero(parts == ALONE)[0]
        if not len(names) or not len(loose):
            return parts
        pull = np.stack([tied[np.ix_(loose, parts == name)].sum(axis=1) / math.sqrt(n) for name, n in zip(names, sizes)], axis=1)
        found = pull.max(axis=1) > 0
        if not found.any():
            return parts
        parts[loose[found]] = names[pull[found].argmax(axis=1)]


def keep_numbers(parts: np.ndarray, last: np.ndarray) -> np.ndarray:
    """Gives a galaxy the number of the last one it shares the most albums with, and otherwise the next free one.

    Args:
        parts (np.ndarray): The new division.
        last (np.ndarray): The number each album had, ALONE without one.
    """
    numbers, free = {}, max(int(last.max(initial=0)), 0) + 1
    for part, _ in sorted(Counter(parts[parts != ALONE].tolist()).items(), key=lambda p: (-p[1], p[0])):
        shared = Counter(n for n in last[parts == part].tolist() if n != ALONE and n not in numbers.values())
        if shared:
            numbers[part] = min(shared, key=lambda n: (-shared[n], n))
        else:
            numbers[part], free = free, free + 1
    return np.array([numbers.get(part, ALONE) for part in parts.tolist()], dtype=int)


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


def outsiders(group: list, kept: set, related: np.ndarray) -> set:
    """Who has something in common with hardly anyone in the group. A joined small group stays whole.

    Args:
        group (list): The albums.
        kept (set): The albums that are none, whatever they have in common.
        related (np.ndarray): Whether two albums have something in common, not with themselves.
    """
    if len(group) < 2:
        return set()
    qty = related[np.ix_(group, group)].sum(axis=1)
    return {a for a, n in zip(group, qty.tolist()) if a not in kept and n <= OUTSIDER * (len(group) - 1)}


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
