"""Where everyone is in the picture of the network around one artist, in pixels from its middle."""

import math
from dataclasses import dataclass

STEPS = 24
# Between two who are next, and between the places that are tried for them
GAP, GRID = 8, 10


@dataclass(frozen=True)
class Size:
    """The picture for one kind of screen. `static/css/connections.css` has the same sizes.

    Attributes:
        width: Of the picture.
        height: Of the picture.
        most: How many are on the ring.
        ring: How far the ring reaches from the middle, sideways and up.
        planet: How wide a picture on the ring is.
        name: How wide and high a name is at most. It is below the picture.
        next: How wide the picture is of who comes next.
    """

    width: int
    height: int
    most: int
    ring: tuple
    planet: int
    name: tuple
    next: int


WIDE = Size(width=690, height=600, most=12, ring=(288, 232), planet=52, name=(104, 36), next=34)
PHONE = Size(width=328, height=440, most=6, ring=(114, 150), planet=48, name=(96, 34), next=28)


def on_ring(qty: int, size: Size) -> list:
    """The places on the ring, evenly spread and turned so that they have the most room.

    Args:
        qty (int): How many there are.
        size (Size): The picture.

    Returns:
        list: An x and y for each, from the top and with the clock.
    """
    turns = ([_point(size, (i + step / STEPS) / qty) for i in range(qty)] for step in range(STEPS))
    middle = box((0, 0), size)
    return max(
        turns,
        key=lambda points: min(
            room(box(point, size), other)
            for i, point in enumerate(points)
            for other in [middle, *(box(p, size) for p in points[:i])]
        ),
    ) if qty else []


def behind(wanted: list, ring: list, size: Size) -> list:
    """The places of who comes next: outside the ring, close to who they are tied to.

    Args:
        wanted (list): For each of them, the places on the ring of who they are tied to.
        ring (list): The places on the ring.
        size (Size): The picture.

    Returns:
        list: An x and y for each, or None when there is no room left.
    """
    half = size.next / 2
    taken = [box(point, size) for point in ring] + [box((0, 0), size)]
    across, down = int(size.width / 2 - half - 2), int(size.height / 2 - half - 2)
    free = [
        (x, y)
        for x in range(-across, across + 1, GRID)
        for y in range(-down, down + 1, GRID)
        if (x / size.ring[0]) ** 2 + (y / size.ring[1]) ** 2 > 1
    ]

    def spot(point: tuple) -> tuple:
        return point[0] - half, point[1] - half, point[0] + half, point[1] + half

    free = [point for point in free if all(room(spot(point), other) >= GAP for other in taken)]
    found = []
    for places in wanted:
        x, y = (sum(place[axis] for place in places) / len(places) for axis in (0, 1))
        best = min(free, key=lambda point: (math.dist(point, (x, y)), point), default=None)
        found.append(best)
        free = [point for point in free if room(spot(point), spot(best)) >= GAP]
    return found


def box(point: tuple, size: Size) -> tuple:
    """What someone on the ring takes, with their name: left, top, right and bottom."""
    x, y = point
    return (
        x - size.name[0] / 2, y - size.planet / 2,
        x + size.name[0] / 2, y + size.planet / 2 + size.name[1],
    )


def room(one: tuple, other: tuple) -> float:
    """The space between two boxes, below zero when they are on each other."""
    return max(one[0] - other[2], other[0] - one[2], one[1] - other[3], other[1] - one[3])


def _point(size: Size, turn: float) -> tuple:
    angle = 2 * math.pi * turn - math.pi / 2  # From the top, with the clock
    # Up a little, as a name hangs below its picture
    return round(size.ring[0] * math.cos(angle)), round(size.ring[1] * math.sin(angle)) - size.name[1] // 2
