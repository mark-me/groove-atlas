"""A map of styles: the closer two are, the more they share albums and artists."""

import math
import random

import igraph as ig
import numpy as np

# A style is on the map from so many albums on, and tied to so many of those closest to it
ALBUMS, CLOSEST = 3, 3
# The size of the map, and the room around a style for its name
WIDTH, HEIGHT, ROOM = 1000, 640, (104, 26)
# With a place for less than this part of the styles, the map is drawn anew
KNOWN = 0.5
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
    if last and sum(s in last for s in shown) >= KNOWN * len(shown):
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
    spots, below = [None] * len(shown), 0
    for part, spot in layouts[:1]:
        spot = spot - spot.min(axis=0)
        spot /= np.maximum(spot.max(axis=0), 1e-9)
        # The top five sixths, and less for a few styles, or family would be far apart
        across, below = (
            min(most, room * math.sqrt(len(part))) for most, room in ((WIDTH, 2 * ROOM[0]), (HEIGHT * 5 / 6, 5 * ROOM[1]))
        )
        for i, (x, y) in zip(part, spot):
            spots[i] = (x * across, y * below)
    rest = [i for i in range(len(shown)) if spots[i] is None]
    # Those of one part next to each other
    order = {i: number for number, (part, _) in enumerate(layouts) for i in part}
    rest.sort(key=lambda i: (order.get(i, len(layouts)), i))
    a_row = max(1, WIDTH // ROOM[0])
    for k, i in enumerate(rest):
        spots[i] = (ROOM[0] / 2 + k % a_row * ROOM[0], below + ROOM[1] * (1.5 + k // a_row))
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
    # All in tenths, as they are stored, so that a load where nothing changed moves nothing
    x, y = [[round(float(v) * 10) for v in side] for side in spots.T]
    for number in range(ROUNDS):
        is_free = True
        for i in range(len(x)):
            for j in range(i):
                over_x, over_y = ROOM[0] * 10 - abs(x[i] - x[j]), ROOM[1] * 10 - abs(y[i] - y[j])
                if over_x <= 0 or over_y <= 0:
                    continue
                # Along the side where the least has to move. The first has the most albums. A little
                # further each round, or a few in a corner push each other back and forth for ever
                is_free, line, over = False, y if over_y < over_x else x, min(over_x, over_y) + number // 20
                most = math.ceil(0.7 * over)
                way = 1 if line[i] >= line[j] else -1
                line[i] += way * most
                line[j] -= way * (over - most)
        if is_free:
            break
    return {s: (x[i] / 10, y[i] / 10) for i, s in enumerate(shown)}
