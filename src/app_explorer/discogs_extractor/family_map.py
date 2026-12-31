"""Where everyone of a band family is on its map, in pixels."""

import math
import random

import igraph as ig

# A cover with its name below it, and the name of someone without a record of their own
COVER, NAME_HEIGHT, PERSON_HEIGHT = 84, 26, 34
# About how wide a letter is, and the longest name that is written out on the map
LETTER, LONGEST = 8.6, 24
# The room between two, how much larger the map is than what is on it, and its shape
GAP, SPACE, SHAPE = 18, 3.4, 1.35
# So many ways to draw it are tried, and at most so many rounds of moving them apart
TRIES, ROUNDS = 16, 600


def cover_box(name: str) -> tuple[float, float]:
    """How wide and high an artist is, with the name."""
    return max(COVER + 8, LETTER * min(len(name), LONGEST)), COVER + NAME_HEIGHT


def short(name: str) -> str:
    """A name as the map writes it."""
    return name if len(name) <= LONGEST else f"{name[:LONGEST - 1]}…"


def person_box(name: str) -> tuple[float, float]:
    """How wide and high the name of a person is."""
    return LETTER * min(len(name), LONGEST) + 28, PERSON_HEIGHT


def places(boxes: list, lines: list) -> tuple[list, float, float]:
    """A place for everyone, with no one over another and as few lines that cross as can be found.

    Args:
        boxes (list): How wide and high each of them is.
        lines (list): Who is tied to whom, by their numbers in `boxes`.

    Returns:
        tuple[list, float, float]: The x and y of the middle of each, and how wide and high the map is.
    """
    graph = ig.Graph(n=len(boxes), edges=lines)
    high = math.sqrt(SPACE * sum(w * h for w, h in boxes) / SHAPE)
    drawn = []
    ig.set_random_number_generator(random.Random(1))
    try:
        for number in range(TRIES):
            layout = graph.layout_fruchterman_reingold(niter=800) if number else graph.layout_kamada_kawai()
            drawn += [_apart(_fill(spots, high), boxes) for spots in (layout.coords, [(y, x) for x, y in layout.coords])]
    finally:
        ig.set_random_number_generator(random)
    spots = min(drawn, key=lambda some: _trouble(some, boxes, lines))
    left, top = (min(spot[side] - box[side] / 2 for spot, box in zip(spots, boxes)) - GAP for side in (0, 1))
    right, bottom = (max(spot[side] + box[side] / 2 for spot, box in zip(spots, boxes)) + GAP for side in (0, 1))
    return [(round(x - left, 1), round(y - top, 1)) for x, y in spots], round(right - left, 1), round(bottom - top, 1)


def _fill(coords: list, high: float) -> list:
    """The same drawing, in the size of the map."""
    sides = []
    for values, size in zip(zip(*coords), (high * SHAPE, high)):
        least, most = min(values), max(values)
        sides.append([(value - least) / max(most - least, 1e-9) * size for value in values])
    return list(zip(*sides))


def _apart(spots: list, boxes: list) -> list:
    """Moves them until no one is over another."""
    spots = [list(spot) for spot in spots]
    for number in range(ROUNDS):
        is_free = True
        for i, one in enumerate(spots):
            for j in range(i):
                other = spots[j]
                over = [(boxes[i][side] + boxes[j][side]) / 2 + GAP - abs(one[side] - other[side]) for side in (0, 1)]
                if min(over) <= 0.01:
                    continue
                # Along the side where the least has to move. A little further each round, so that it ends
                is_free, side = False, over.index(min(over))
                move = (over[side] + number / 20) / 2 * (1 if one[side] >= other[side] else -1)
                one[side] += move
                other[side] -= move
        if is_free:
            break
    return spots


def _trouble(spots: list, boxes: list, lines: list) -> float:
    """How hard a drawing is to read: lines that cross, or run behind someone, and how large it is."""
    crossing = sum(
        _cross(*(spots[end] for end in (*one, *other)))
        for i, one in enumerate(lines) for other in lines[:i] if not {*one} & {*other}
    )
    behind = sum(
        _is_behind(spots[a], spots[b], spots[i], box)
        for a, b in lines for i, box in enumerate(boxes) if i not in (a, b)
    )
    wide, high = (max(spot[side] for spot in spots) - min(spot[side] for spot in spots) for side in (0, 1))
    return crossing + 2 * behind + wide * high / 1e6


def _cross(a: tuple, b: tuple, c: tuple, d: tuple) -> bool:
    """Whether the line from a to b crosses that from c to d."""
    def side(p, q, r) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def _is_behind(a: tuple, b: tuple, spot: tuple, box: tuple) -> bool:
    """Whether the line from a to b runs through a box around a spot."""
    first, last = 0.0, 1.0
    for side in (0, 1):
        start, way, half = a[side] - spot[side], b[side] - a[side], box[side] / 2
        if abs(way) < 1e-9:
            if abs(start) > half:
                return False
            continue
        ends = sorted(((-half - start) / way, (half - start) / way))
        first, last = max(first, ends[0]), min(last, ends[1])
    return first < last
