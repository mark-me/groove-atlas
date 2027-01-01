"""The collection as a universe: a star for each album, in the galaxies that a load divided them in."""

import math
import random
from collections import defaultdict

import numpy as np

from db_operations import DBStorage

GOLDEN = math.pi * (3 - math.sqrt(5))
# In units that are about a pixel on a wide screen: the radius of a star, and how far apart they are
STAR, APART = 4, 6.44
# With fewer albums than this everything is larger, up to so many times
MANY, ZOOM = 250, 3
# What there is between two groups, and around a galaxy
BETWEEN, AROUND = 3, 10
# How wide the picture is in units, and in pixels at its smallest, and how much wider than high the
# galaxies lie: None is for below each other. universe.css has the same names, and shows one of them by the width of the window
SCREENS = {"wide": (1750, 1130, 2.6), "middle": (1050, 716, 1.6), "narrow": (380, 326, None)}
# The name of a galaxy, in pixels: how wide it is at least, a line of it, and a character
NAME, LINE, CHARACTER = 170, 18, 8.2
# So many orders of the galaxies are tried, and this much higher than the best one is as good
ORDERS, AS_GOOD = 60, 1.07
# How much a crossing of two bundles counts for, in units of their length
CROSSING = 250
# An open star is a bit smaller, and has this much room around it. It takes a free place in steps of so much
OPEN, ROOM, STEP = 3.4, 1.2, 1.5
# The ways a bundle can bend, as a part of its length
BENDS = (0, 0.12, -0.12, 0.24, -0.24, 0.36, -0.36, 0.5, -0.5)


class Universe(DBStorage):
    """Reads where a load has put the albums, and what ties the galaxies."""

    def is_there(self) -> bool:
        """Whether a load has divided the albums. In a database from before that it has not."""
        return self.table_exists("album_place")

    def are_there(self) -> bool:
        """Whether there are albums to show in galaxies."""
        return self.is_there() and bool(self.read_sql("SELECT EXISTS (FROM album_place WHERE id_galaxy IS NOT NULL)").item())

    def galaxies(self) -> list:
        """The galaxies, the largest first.

        Returns:
            list: Each with its `id_galaxy`, `artists` and `styles` to name it by, `year_from`,
                `year_to` and `qty`, and its `groups`. Those have the same, with their `id_group`, and their
                `core` and `outsiders`: the ids of releases, from the middle.
        """
        albums = defaultdict(lambda: ([], []))
        sql = "SELECT id_galaxy, id_group, is_outsider, id_release FROM album_place WHERE id_galaxy IS NOT NULL ORDER BY place, id_release"
        for id_galaxy, id_group, is_outsider, id_release in self.read_sql(sql).rows():
            albums[id_galaxy, id_group][is_outsider].append(id_release)
        found = {}
        sql = """
            SELECT id_galaxy, id_group, names_artist, names_style, year_from, year_to, qty_albums FROM galaxy
            ORDER BY id_group NULLS FIRST, qty_albums DESC, id_galaxy
        """
        for id_galaxy, id_group, *about in self.read_sql(sql).rows():
            part = dict(zip(("artists", "styles", "year_from", "year_to", "qty"), about, strict=True))
            if id_group is None:
                found[id_galaxy] = {"id_galaxy": id_galaxy, **part, "groups": []}
            else:
                core, outsiders = albums[id_galaxy, id_group]
                found[id_galaxy]["groups"].append(part | {"id_group": id_group, "core": core, "outsiders": outsiders})
        return list(found.values())

    def loose(self) -> list:
        """The releases of the albums that fit in no galaxy."""
        sql = "SELECT id_release FROM album_place WHERE id_galaxy IS NULL ORDER BY id_release"
        return self.read_sql(sql)["id_release"].to_list()

    def bundles(self) -> list:
        """The albums that tie two galaxies nearly by themselves, those with the most lines first.

        Returns:
            list: Each with the release of the album (`id_release`), the two `galaxies`, how many ties
                there are between those (`qty_ties`), and `to`: the release at the end of each line,
                and the names of the people on both.
        """
        sql = """
            SELECT one.id_release, other.id_release AS id_other, l.id_galaxy_1, l.id_galaxy_2, l.qty_ties, l.people
            FROM galaxy_line l
            INNER JOIN album_place one ON one.id_album = l.id_album
            INNER JOIN album_place other ON other.id_album = l.id_other
            ORDER BY one.id_release, other.id_release
        """
        found = {}
        for id_release, id_other, one, other, qty, people in self.read_sql(sql).rows():
            bundle = found.setdefault((id_release, one, other), {
                "id_release": id_release, "galaxies": (one, other), "qty_ties": qty, "to": [],
            })
            bundle["to"].append((id_other, people))
        return sorted(found.values(), key=lambda b: (-len(b["to"]), b["qty_ties"], b["id_release"], b["galaxies"]))


def universe(galaxies: list, loose: list, bundles: list, many: int = MANY, most: int = ZOOM, spread: float = 1) -> dict | None:
    """Works out where everything is. The same collection gives the same picture.

    Args:
        galaxies (list): The galaxies, as `Universe.galaxies` gives them. One can have a `name` and
            a text `about` it of its own. A group can have `missed`: the open stars in it, as `OpenStars` gives them.
        loose (list): The releases in none of them.
        bundles (list): What ties them, as `Universe.bundles` gives them.
        many (int): With fewer albums than this everything is larger.
        most (int): So many times at most.
        spread (float): How much further apart the stars are than they have to be.

    Returns:
        dict | None: The `galaxies`, each with its `name` and `about` too, and its `width`, `height` and `stars`:
            a dictionary with the `id_release`, `x`, `y` and whether it is an outsider (`is_faint`).
            The radius of a star is `r`, and that of an open one `r_open`. Those are in `open`, each with its `x` and `y`. In `screens` is the picture for each of SCREENS: its `width`
            and `height`, the `places` of the galaxies by their left top with the `box` they have in
            all and the height of the `name` below, the `loose` stars, and the `lines` of each
            bundle as paths; a narrow one has none. None without albums.
    """
    if not galaxies:
        return None
    qty = sum(galaxy["qty"] for galaxy in galaxies) + len(loose)
    zoom = min(max(math.sqrt(many / qty), 1), most)
    drawn = [_galaxy(galaxy, zoom, spread) for galaxy in galaxies]
    return {
        "galaxies": drawn,
        "r": round(STAR * zoom, 1),
        "r_open": round(OPEN * zoom, 1),
        "screens": {name: _arrange(drawn, loose, bundles if name != "narrow" else [], *SCREENS[name]) for name in SCREENS},
    }


def _galaxy(galaxy: dict, zoom: float, spread: float) -> dict:
    """Puts the groups next to each other, the largest in the middle, and the stars in them."""
    apart = APART * zoom * spread
    circles = []
    for group in galaxy["groups"]:
        core = apart * math.sqrt(len(group["core"]) + len(group.get("missed", ()))) + STAR * zoom + 3
        # The outsiders are around it, with room for each
        ring = max(core + 5 * zoom, len(group["outsiders"]) * 1.8 * apart / (2 * math.pi))
        circles.append((ring + (STAR + 2) * zoom if group["outsiders"] else core, ring))
    places = _pack([(r + BETWEEN, r + BETWEEN) for r, _ in circles], 1.25, are_round=True)
    left = min(x - r for (x, _), (r, _) in zip(places, circles, strict=True)) - AROUND
    top = min(y - r for (_, y), (r, _) in zip(places, circles, strict=True)) - AROUND
    stars = []
    for group, (x, y), (_, ring) in zip(galaxy["groups"], places, circles, strict=True):
        for k, id_release in enumerate(group["core"]):
            stars.append(_star(id_release, x - left, y - top, apart * math.sqrt(k + 0.3), k * GOLDEN))
        for k, id_release in enumerate(group["outsiders"]):
            turn = 2 * math.pi * k / len(group["outsiders"]) - math.pi / 2
            stars.append(_star(id_release, x - left, y - top, ring, turn, is_faint=True))
    found = [
        one for group, (x, y), (r, _) in zip(galaxy["groups"], places, circles, strict=True)
        for one in _open_stars(group.get("missed", ()), stars, (x - left, y - top, r - OPEN * zoom), zoom)
    ]
    names = {"name": name_of(galaxy), "about": about(galaxy)}
    return names | galaxy | {
        "stars": stars,
        "open": found,
        "circles": [(x - left, y - top, r) for (x, y), (r, _) in zip(places, circles, strict=True)],
        "width": round(max(x + r for (x, _), (r, _) in zip(places, circles, strict=True)) - left + AROUND, 1),
        "height": round(max(y + r for (_, y), (r, _) in zip(places, circles, strict=True)) - top + AROUND, 1),
    }


def _star(id_release: int, x: float, y: float, away: float, turn: float, is_faint: bool = False) -> dict:
    return {
        "id_release": id_release, "is_faint": is_faint,
        "x": round(x + away * math.cos(turn), 1), "y": round(y + away * math.sin(turn), 1),
    }


def _open_stars(missed: list, stars: list, circle: tuple, zoom: float) -> list:
    """Gives each missed album the free place nearest to the middle of the albums it belongs with.

    Args:
        missed (list): The missed albums of a group.
        stars (list): Where the stars are.
        circle (tuple): The middle of the group, and how far from it an open star can be.
        zoom (float): How much larger everything is.

    Returns:
        list: The missed albums, each with its `x` and `y`.
    """
    if not missed:
        return []
    middle, reach = np.array(circle[:2]), circle[2]
    where = {star["id_release"]: (star["x"], star["y"]) for star in stars}
    taken = np.array(list(where.values()))
    away = np.full(len(taken), (STAR + OPEN + ROOM) * zoom)
    n = int((reach / (STEP * zoom)) ** 2) + 1
    turn, far = np.arange(n) * GOLDEN, STEP * zoom * np.sqrt(np.arange(n))
    spots = middle + np.stack([far * np.cos(turn), far * np.sin(turn)], axis=1)
    found = []
    for one in missed:
        # Those that are in another group pull to the side where that is
        near = [where[other["id_release"]] for other in one["next_to"] if other["id_release"] in where]
        target = np.mean(near, axis=0) if near else middle
        room = (np.linalg.norm(spots[:, None] - taken[None], axis=2) - away).min(axis=1)
        far = np.linalg.norm(spots - target, axis=1)
        # Without a free place it goes where there is the most room
        best = int(np.where(room >= 0, far, np.inf).argmin()) if (room >= 0).any() else int(room.argmax())
        x, y = spots[best]
        taken = np.vstack([taken, spots[best]])
        away = np.append(away, (2 * OPEN + ROOM) * zoom)
        found.append(one | {"x": round(float(x), 1), "y": round(float(y), 1)})
    return found


def _spiral() -> np.ndarray:
    turn = np.arange(3000)
    away = 10 * np.sqrt(turn)
    return np.stack([away * np.cos(turn * GOLDEN), away * np.sin(turn * GOLDEN)], axis=1)


SPIRAL = _spiral()


def _pack(halves: list, stretch: float, width: float = math.inf, are_round: bool = False) -> list:
    """Puts boxes next to each other in this order, each as near to the middle as it fits.

    Args:
        halves (list): Half the width and half the height of each. For a circle twice its radius.
        stretch (float): How much wider than high it becomes.
        width (float): How wide it is at most.
        are_round (bool): Whether they are circles.

    Returns:
        list: The middle of each.
    """
    done = []
    for half_x, half_y in halves:
        room = width / 2 - half_x
        x, y = np.clip(SPIRAL[:, 0] * stretch, -room, room), SPIRAL[:, 1]
        while True:
            free = np.ones(len(x), bool)
            for other_x, other_y, wide, high in done:
                if are_round:
                    free &= np.hypot(x - other_x, y - other_y) >= half_x + wide
                else:
                    free &= (np.abs(x - other_x) >= half_x + wide) | (np.abs(y - other_y) >= half_y + high)
            if free.any():
                break
            # Further than the spiral goes, only for a very large collection
            y = y * 2
        first = int(free.argmax())
        done.append((float(x[first]), float(y[first]), half_x, half_y))
    return [(x, y) for x, y, *_ in done]


def _arrange(galaxies: list, loose: list, bundles: list, width: float, pixels: float, stretch: float | None) -> dict:
    """Puts the galaxies next to each other, with those that are tied close together."""
    scale = max(width, *(galaxy["width"] for galaxy in galaxies)) / pixels
    names = [_name_height(galaxy, galaxy["width"] / scale) * scale for galaxy in galaxies]
    wide = [max(galaxy["width"], NAME * scale if galaxy["name"] else 0) for galaxy in galaxies]
    halves = [(w / 2, (galaxy["height"] + name) / 2) for w, galaxy, name in zip(wide, galaxies, names, strict=True)]
    width = pixels * scale
    if stretch:
        middles = _best_order(halves, [_ends(galaxies, bundle) for bundle in bundles], width, stretch)
    else:
        middles = [(0, 2 * sum(high for _, high in halves[:n]) + halves[n][1]) for n in range(len(halves))]

    left = (min(x - h for (x, _), (h, _) in zip(middles, halves, strict=True)) + max(x + h for (x, _), (h, _) in zip(middles, halves, strict=True)) - width) / 2
    top = min(y - h for (_, y), (_, h) in zip(middles, halves, strict=True))
    height = max(y + h for (_, y), (_, h) in zip(middles, halves, strict=True)) - top
    places = [
        {"x": x - left - w / 2, "y": y - top - h, "box": w, "name": name}
        for (x, y), (_, h), w, name in zip(middles, halves, wide, names, strict=True)
    ]
    boxes = [(p["x"], p["y"], p["x"] + w, p["y"] + 2 * h) for p, w, (_, h) in zip(places, wide, halves, strict=True)]
    where = {
        star["id_release"]: (place["x"] + (place["box"] - galaxy["width"]) / 2 + star["x"], place["y"] + star["y"])
        for galaxy, place in zip(galaxies, places, strict=True) for star in galaxy["stars"]
    }
    return {
        "width": round(width, 1), "height": round(height, 1),
        "places": [{key: round(value, 1) for key, value in place.items()} for place in places],
        "loose": _scatter(loose, boxes, width, height),
        "lines": _lines(bundles, where, galaxies, places, width, height),
    }


def _name_height(galaxy: dict, pixels: float) -> float:
    """How many pixels the name of a galaxy needs below it."""
    if not galaxy["name"]:
        return 0
    in_line = max(pixels, NAME) / CHARACTER - 2
    lines = sum(math.ceil(len(text) / in_line) for text in (galaxy["name"], galaxy["about"]))
    return lines * LINE + 10


def name_of(galaxy: dict) -> str | None:
    """What a galaxy is called, after its artists. None when it has none."""
    return "Around " + " & ".join(galaxy["artists"]) if galaxy["artists"] else None


def about(part: dict) -> str:
    """What is below the name of a galaxy or a group: its styles and how many albums it has."""
    # The last space does not break, or the number could be on a line by itself
    return (", ".join(part["styles"]) + " ·\N{NO-BREAK SPACE}" if part["styles"] else "") + f"{part['qty']:,}"


def _ends(galaxies: list, bundle: dict) -> tuple:
    """The places in the list of the two galaxies that a bundle ties."""
    numbers = [galaxy["id_galaxy"] for galaxy in galaxies]
    return tuple(numbers.index(one) for one in bundle["galaxies"])


def _best_order(halves: list, ties: list, width: float, stretch: float) -> list:
    """Of many orders to put the galaxies in, one that is hardly higher than the best, with short lines. Without ties, the best."""
    order = sorted(range(len(halves)), key=lambda i: (-halves[i][0] * halves[i][1], i))
    dice, tries = random.Random(1), []
    for n in range(ORDERS):
        if n:
            dice.shuffle(order)
        middles = dict(zip(order, _pack([halves[i] for i in order], stretch, width), strict=True))
        height = max(middles[i][1] + halves[i][1] for i in order) - min(middles[i][1] - halves[i][1] for i in order)
        lines = [(middles[one], middles[other]) for one, other in ties]
        cost = sum(math.dist(*line) for line in lines) + CROSSING * sum(
            _do_cross(one, other) for i, one in enumerate(lines) for other in lines[i + 1:]
        )
        tries.append((height, cost, [middles[i] for i in range(len(halves))]))
    lowest = min(height for height, *_ in tries)
    return min((t for t in tries if t[0] <= lowest * AS_GOOD), key=lambda t: (t[1], t[0]))[2]


def _do_cross(one: tuple, other: tuple) -> bool:
    def side(a: tuple, b: tuple, c: tuple) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    return side(*one, other[0]) * side(*one, other[1]) < 0 and side(*other, one[0]) * side(*other, one[1]) < 0


def _scatter(loose: list, boxes: list, width: float, height: float) -> list:
    """Spreads the loose stars over the empty places between the galaxies. What does not fit is below them."""
    stars, n = [], 0
    for id_release in loose:
        while True:
            n += 1
            # Two numbers that fill a square evenly, however many there are
            x, y = (n * 0.7548776662 + 0.5) % 1 * (width - 20) + 10, (n * 0.5698402910 + 0.5) % 1 * (height - 20) + 10
            if n > 4000 or not any(b[0] - 8 < x < b[2] + 8 and b[1] - 8 < y < b[3] + 8 for b in boxes):
                break
        stars.append({"id_release": id_release, "x": round(x, 1), "y": round(y, 1)})
    return stars


def _lines(bundles: list, where: dict, galaxies: list, places: list, width: float, height: float) -> list:
    """The lines of each bundle, as paths. It leaves its album as one and fans out at the end.

    Of a few bends it takes the one that crosses the fewest names, groups and other bundles.
    """
    names = [(p["x"], p["y"] + g["height"], p["x"] + p["box"], p["y"] + g["height"] + p["name"]) for g, p in zip(galaxies, places, strict=True)]
    circles = [
        (p["x"] + (p["box"] - g["width"]) / 2 + x, p["y"] + y, r)
        for g, p in zip(galaxies, places, strict=True) for x, y, r in g["circles"]
    ]
    part = np.linspace(0, 1, 25)[:, None]
    taken, found = np.empty((0, 2)), []
    for bundle in bundles:
        start = np.array(where[bundle["id_release"]])
        ends = np.array([where[id_release] for id_release, _ in bundle["to"]])
        others = [c for c in circles if not any(math.dist(c[:2], at) < c[2] for at in (start, *ends))]
        way = ends.mean(axis=0) - start
        aside, best = np.array([-way[1], way[0]]), None
        for bend in BENDS:
            controls = [start + way * at + aside * bend for at in (0.3, 0.72)]
            points = (
                (1 - part) ** 3 * start + 3 * (1 - part) ** 2 * part * controls[0]
                + 3 * (1 - part) * part ** 2 * controls[1] + part ** 3 * ends.mean(axis=0)
            )
            x, y = points.T
            cost = abs(bend) * 4 + 6 * int(((x < 0) | (y < 0) | (x > width) | (y > height)).sum())
            cost += 3 * sum(int(((x > n[0]) & (x < n[2]) & (y > n[1]) & (y < n[3])).sum()) for n in names)
            cost += sum(int((np.hypot(x - c[0], y - c[1]) < c[2]).sum()) for c in others)
            if len(taken):
                cost += 1.5 * int((np.hypot(x[:, None] - taken[:, 0], y[:, None] - taken[:, 1]).min(axis=1) < 9).sum())
            if best is None or cost < best[0]:
                best = cost, controls, points
        taken = np.concatenate([taken, best[2]])
        curve = "M{:.1f} {:.1f}C{:.1f} {:.1f} {:.1f} {:.1f} {:.1f} {:.1f}"
        found.append([curve.format(*start, *best[1][0], *best[1][1], *end) for end in ends])
    return found
