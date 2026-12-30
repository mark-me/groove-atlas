"""The best known releases that you miss, as a radar with a sector for each decade."""

import math
from collections import Counter, defaultdict

# So many on a phone, as a finger needs more room than a mouse
QTY_PHONE = 50
# In percent of the width of the picture, from the middle. The names of the decades are outside it
INNER, OUTER, NAMES = 9, 43, 47.5
# The farthest release, so its circle stays within the edge
REACH = 41
# The narrowest sector in degrees, so there is room for its name
NARROW = 18
# A release is tried at so many places in its sector, or at more in a wide one, each so many degrees
# from the next. It gets the one with the most room
TRIES, STEP = 14, 5
# Only the last ones in a sector are about as far from the middle, so only those can be close
NEAR = 50
MAX_RINGS, BETWEEN = 3, 7
# The best known get a number, and their title next to the picture
NAMED = 5


def radar(releases: list) -> dict | None:
    """Works out the picture. The order is that of the list, so the first is closest to the middle.

    Args:
        releases (list): The best known, as `Discover.missing` gives them.

    Returns:
        dict | None: The `releases` with a year, each with its place `x` and `y` in percent from the
            left and the top, and a `number` for the first few, otherwise None; the `sectors`, each
            with its `decade`, how many are in it (`qty`), where its name is, and the `edge` between
            it and the one before it; the `rings`, each with its `radius` and how many `people` have
            what is within it; and how many are `without_year`. None when there is nothing to show.
    """
    shown = [release for release in releases if release["year"]]
    if not shown:
        return None
    sectors = _sectors(Counter(release["year"] // 10 * 10 for release in shown))
    placed = defaultdict(list)
    found = []
    for place, release in enumerate(shown):
        decade = release["year"] // 10 * 10
        radius = _radius(place + 0.5, len(shown))
        # A sector that is narrow has no other near enough, except at the middle
        near = placed.values() if radius < OUTER / 2 else [placed[decade]]
        spot = _most_room(sectors[decade], radius, [other for spots in near for other in spots[-NEAR:]])
        placed[decade].append(spot)
        found.append(release | {
            "x": round(50 + spot[0], 2), "y": round(50 + spot[1], 2),
            "number": place + 1 if place < NAMED else None,
        })
    return {
        "releases": found,
        "sectors": [
            {
                "decade": decade, "qty": sector["qty"],
                "x": round(50 + _at(sector["middle"], NAMES)[0], 2), "y": round(50 + _at(sector["middle"], NAMES)[1], 2),
                "edge": [round(50 + part, 2) for part in _at(sector["start"], OUTER)] if len(sectors) > 1 else None,
            }
            for decade, sector in sectors.items()
        ],
        "rings": _rings([release["qty_has"] for release in shown]),
        "outer": OUTER,
        "without_year": len(releases) - len(shown),
    }


def _at(angle: float, radius: float) -> tuple:
    """A place at so many degrees from the top, with the clock."""
    return math.sin(math.radians(angle)) * radius, -math.cos(math.radians(angle)) * radius


def _radius(place: float, qty: int) -> float:
    """How far from the middle a place in the order is, so that it is as crowded there as elsewhere."""
    return math.sqrt(INNER**2 + (REACH**2 - INNER**2) * place / qty)


def _sectors(decades: Counter) -> dict:
    """Divides the circle. A decade with more releases gets a wider sector."""
    least = min(NARROW, 360 / len(decades))
    free = 360 - least * len(decades)
    sectors, start = {}, 0
    for decade in sorted(decades):
        width = least + free * decades[decade] / decades.total()
        sectors[decade] = {"start": start, "width": width, "middle": start + width / 2, "qty": decades[decade]}
        start += width
    return sectors


def _most_room(sector: dict, radius: float, others: list) -> tuple:
    """The place in a sector at this distance that is the farthest from the others."""
    # Free at both sides, so a circle does not lie on the edge
    side = min(math.degrees(1.8 / radius), sector["width"] * 0.25)
    tries = max(TRIES, int(sector["width"] / STEP))
    spots = [
        _at(sector["start"] + side + (sector["width"] - 2 * side) * (i + 0.5) / tries, radius) for i in range(tries)
    ]
    if not others:
        # The middle of the sector
        return spots[tries // 2]
    return max(spots, key=lambda spot: min((spot[0] - x) ** 2 + (spot[1] - y) ** 2 for x, y in others))


def _rings(people: list) -> list:
    """Circles at round numbers of people, so far apart that they can be read."""
    rings = []
    for power in range(7, 0, -1):
        for step in (5, 2, 1):
            least = step * 10**power
            within = sum(qty >= least for qty in people)
            radius = _radius(within, len(people))
            last = rings[-1]["radius"] if rings else INNER
            if 0 < within < len(people) and radius - last >= BETWEEN and OUTER - radius >= BETWEEN / 2:
                rings.append({"people": least, "radius": round(radius, 2)})
    return rings[:MAX_RINGS]
