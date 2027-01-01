"""Where the stars of the explorer are. The direction, the distance and the height of each mean something."""

from dataclasses import dataclass

import numpy as np

# About how far from the middle your own artists are, at most: the size of home
HOME = 95
# How far from the middle a galaxy is, and how far its artists are spread. One alone is in the middle, and takes all of home
TO_GALAXY, IN_GALAXY = 58, 30
# No galaxy
ALONE = -1
# The year at the height of the middle. Newer music is above it, by so much for each year
YEAR_MIDDLE, PER_YEAR = 1978, 0.9


@dataclass
class Lit:
    """Your own artists, sorted by their `ids`. `galaxies` is where most of their albums are on Home, ALONE without one."""

    ids: np.ndarray
    years: np.ndarray
    genres: np.ndarray
    galaxies: np.ndarray


@dataclass
class Ties:
    """On how many (`qty`) albums of which dark star each lit one is, both by their place in the list."""

    dark: np.ndarray
    lit: np.ndarray
    qty: np.ndarray


def _by_chance(ids: np.ndarray, nth: int) -> np.ndarray:
    """A number from 0 to 1 that follows from the star, so it is the same after each load, in whatever order they come."""
    with np.errstate(over="ignore"):
        mixed = ids.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(nth * 0xD1B54A32D192ED03 & 0xFFFFFFFFFFFFFFFF)
        mixed ^= mixed >> np.uint64(31)
        mixed *= np.uint64(0xBF58476D1CE4E5B9)
        mixed ^= mixed >> np.uint64(29)
    return (mixed >> np.uint64(11)).astype(float) / 2**53


def _around(ids: np.ndarray, nth: int) -> np.ndarray:
    """The same around 0, seldom beyond 3."""
    return np.sqrt(-2 * np.log(_by_chance(ids, nth) + 1e-12)) * np.cos(2 * np.pi * _by_chance(ids, nth + 50))


def _round_the_middle(galaxies: list, lines: dict) -> list:
    """The galaxies in a ring, each next to the one it has the most ties with, as far as that works."""
    left, ring = list(galaxies), []
    while left:
        ring.append(min(left, key=lambda one: (-lines.get((ring[-1], one), 0), one)) if ring else left[0])
        left.remove(ring[-1])
    return ring


def places_of_lit(lit: Lit, lines: dict) -> np.ndarray:
    """Where your own artists are: those of one galaxy on Home are together, with the newest music on top.

    Args:
        lit (Lit): Your own artists.
        lines (dict): How many ties there are between each two galaxies, both ways.

    Returns:
        np.ndarray: A row for each, with its x, y and z.
    """
    ring = _round_the_middle(sorted({int(one) for one in lit.galaxies} - {ALONE}), lines)
    place = {galaxy: 2 * np.pi * nth / len(ring) for nth, galaxy in enumerate(ring)}
    # Who has no galaxy is somewhere at home
    has = np.isin(lit.galaxies, ring) & (len(ring) > 1)
    angle = np.array([place.get(int(one), 0.0) for one in lit.galaxies])
    spread = np.where(has, IN_GALAXY, HOME) * np.sqrt(_by_chance(lit.ids, 7))
    turn = 2 * np.pi * _by_chance(lit.ids, 8)
    x = np.cos(angle) * TO_GALAXY * has + np.cos(turn) * spread
    z = np.sin(angle) * TO_GALAXY * has + np.sin(turn) * spread
    return np.stack([x, (lit.years - YEAR_MIDDLE) * PER_YEAR + _around(lit.ids, 1) * 5, z], 1)


def places_of_dark(ids: np.ndarray, years: np.ndarray, lit: Lit, near: np.ndarray, ties: Ties, qty_genres: int) -> tuple:
    """Where the artists are of whom you have nothing.

    The direction is that of your artists they are tied to: half that of who they have the most of, and half the mean,
    or who knows many would always be in the middle. The fewer of yours they know, the farther away.

    Args:
        ids (np.ndarray): The stars, sorted.
        years (np.ndarray): The year of each.
        lit (Lit): Your own artists.
        near (np.ndarray): Where those are.
        ties (Ties): Who of yours is on their albums.
        qty_genres (int): How many genres there are.

    Returns:
        tuple: A row for each with its x, y and z, how many of yours each is tied to, and the genre of most of those,
            -1 without one.
    """
    qty = len(ids)
    if not qty:
        return np.zeros((0, 3)), np.zeros(0, int), np.zeros(0, int)
    weight = np.maximum(np.bincount(ties.dark, ties.qty, qty), 1)
    knows = np.bincount(ties.dark, minlength=qty)
    mean = np.stack([np.bincount(ties.dark, ties.qty * near[ties.lit, axis], qty) / weight for axis in (0, 2)], 1)
    order = np.lexsort((ties.lit, -ties.qty, ties.dark))
    tied, first = np.unique(ties.dark[order], return_index=True)
    most = mean.copy()
    most[tied] = near[ties.lit[order][first]][:, [0, 2]]
    flat = (mean + most) / 2

    angle = np.arctan2(flat[:, 1], flat[:, 0]) + _around(ids, 2) * 0.16
    far = HOME * 1.15 + 430 / np.maximum(knows, 1) ** 0.62 * (0.45 + 0.55 * _by_chance(ids, 3) ** 0.6) + np.hypot(*flat.T) * 0.35
    height = (years - YEAR_MIDDLE) * (1.1 + far / 420) + _around(ids, 6) * (10 + far * 0.04)
    places = np.stack([np.cos(angle) * far + _around(ids, 4) * 9, height, np.sin(angle) * far + _around(ids, 5) * 9], 1)

    of_genre = np.zeros((qty, qty_genres + 1))
    np.add.at(of_genre, (ties.dark, lit.genres[ties.lit]), ties.qty)
    known = of_genre[:, :qty_genres]
    main = np.where(known.any(1), known.argmax(1), -1) if qty_genres else np.full(qty, -1)
    return places, knows, main
