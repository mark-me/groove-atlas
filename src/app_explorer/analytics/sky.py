"""The collection as a starry sky: a star for each artist, and a galaxy for each genre."""

import math
from collections import Counter, defaultdict

from app_explorer.names import VARIOUS, plain_name
from db_operations import DBStorage

# So many genres have a galaxy of their own. The others share one
GALAXIES = 8
OTHERS = "Other genres"
# At most this many lines between the galaxies
LINES = 8

# In units that are about a pixel. The radius of a star for one record, and of the largest one
STAR, STAR_MAX, STAR_MIN = 4.5, 38, 2.5
SPACE = 5
# With fewer artists than this everything is larger, up to so many times
MANY, ZOOM = 250, 3.5
# Around the stars of a galaxy, and below them for its name
MARGIN, NAME = 12, 44
# As wide as a character is on a tablet, where sky.css makes the names larger
CHARACTER = 12
# How wide the sky is at least: on a wide screen and on a phone
WIDE, NARROW = 1500, 440
GOLDEN = math.pi * (3 - math.sqrt(5))


class Sky(DBStorage):
    """Reads what is in the sky: the artists in the lists, and who played together."""

    def artists(self) -> list:
        """The artists with a record in the collection.

        Returns:
            list: Each once, those with the most records first, with the `qty` and the `genre` that
                most of their records have. With as many in two, the largest in the collection.
        """
        sql = f"""
            SELECT DISTINCT a.id_artist, a.name_artist, ci.id_release, rg.name_genre
            FROM artist a
            INNER JOIN release_artists ra ON ra.id_artist = a.id_artist
            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            LEFT JOIN release_genres rg ON rg.id_release = ci.id_release
            WHERE a.id_artist <> {VARIOUS}
        """
        names, records, genres, in_genre = {}, defaultdict(set), defaultdict(Counter), defaultdict(set)
        for id_artist, name, id_release, genre in self.read_sql(sql).rows():
            names[id_artist] = plain_name(name)
            records[id_artist].add(id_release)
            if genre:
                genres[id_artist][genre] += 1
                in_genre[genre].add(id_release)

        def main_genre(id_artist: int) -> str | None:
            found = genres[id_artist]
            return min(found, key=lambda genre: (-found[genre], -len(in_genre[genre]), genre), default=None)

        found = [
            {"id_artist": i, "name": name, "qty": len(records[i]), "genre": main_genre(i)}
            for i, name in names.items()
        ]
        return sorted(found, key=lambda a: (-a["qty"], a["name"].casefold(), a["id_artist"]))

    def ties(self) -> list:
        """Who played together.

        Returns:
            list: The two ids, on how many records they are together, and which of the two is a group
                with the other as a member, or None. The strongest first: those with the most
                records. Empty when the database is from before there was a network.
        """
        if not self.table_exists("artist_edge"):
            return []
        # Another name of the same artist is no one to play with
        sql = """
            SELECT id_artist_from, id_artist_to, COUNT(DISTINCT id_release)
            FROM artist_edge WHERE relation_type <> 'name'
            GROUP BY ALL
            ORDER BY COUNT(DISTINCT id_release) DESC, BOOL_OR(relation_type = 'member') DESC,
                id_artist_from, id_artist_to
        """
        ties = self.read_sql(sql).rows()
        sql = """
            SELECT id_artist, id_member FROM artist_members
            UNION SELECT id_group, id_artist FROM artist_groups
        """
        in_group = set(self.read_sql(sql).rows())

        def group(one: int, other: int) -> int | None:
            return next((g for g, member in ((one, other), (other, one)) if (g, member) in in_group), None)

        return [(one, other, qty, group(one, other)) for one, other, qty in ties]


def sky(artists: list, ties: list) -> dict | None:
    """Works out where everything is. The same collection gives the same sky.

    Args:
        artists (list): The artists, as `Sky.artists` gives them.
        ties (list): Who played together, as `Sky.ties` gives them.

    Returns:
        dict | None: The `galaxies`, the largest first, each with its `name`, `width`, `height` and
            `stars`, which have a place in it (`x`, `y`) and a radius `r`. In `wide` and `narrow` is
            the sky for a wide screen and for a phone: its `width` and `height`, the `places` of the
            galaxies, by their left top, and the `lines` between stars. In `ties` is who each line
            ties, `one` and `other`, and what to say `about` it. None without artists.
    """
    if not artists:
        return None
    sizes = Counter(artist["genre"] for artist in artists if artist["genre"])
    own = [genre for genre, _ in sorted(sizes.items(), key=lambda size: (-size[1], size[0]))[:GALAXIES]]
    members = defaultdict(list)
    for artist in artists:
        members[artist["genre"] if artist["genre"] in own else OTHERS].append(artist)
    # A star for one record stays large enough to see, also next to someone with hundreds
    zoom = min(max(math.sqrt(MANY / len(artists)), 1), ZOOM)
    unit = min(STAR * zoom, STAR_MAX / math.sqrt(max(artist["qty"] for artist in artists)))
    galaxies = [_galaxy(name, members[name], unit, SPACE * zoom) for name in [*own, OTHERS] if name in members]
    pairs = _pairs(galaxies, ties)
    return {
        "galaxies": galaxies,
        "ties": [_tie(galaxies, pair) for pair in pairs],
        "wide": _arrange(galaxies, pairs, WIDE, (2.8, 1)),
        "narrow": _arrange(galaxies, pairs, NARROW, (0.6, 1)),
    }


def _galaxy(name: str, artists: list, unit: float, space: float) -> dict:
    """Puts the stars around the middle, the largest first, and none on another."""
    stars, away, turn = [], 0.0, 0
    for artist in artists:
        r = max(unit * math.sqrt(artist["qty"]), STAR_MIN)
        while True:
            # A few places at this distance, and then a little further out
            for _ in range(5):
                turn += 1
                x, y = away * math.cos(turn * GOLDEN), away * math.sin(turn * GOLDEN)
                if _is_free(stars, x, y, r + space, away):
                    break
            else:
                away += 1.5
                continue
            break
        stars.append(artist | {"x": x, "y": y, "r": r, "away": away})
    radius = max(star["away"] + star["r"] for star in stars) + MARGIN
    text = f"{name} · {len(stars):,}"
    width = max(2 * radius, len(text) * CHARACTER)
    for star in stars:
        del star["away"]
        star["x"], star["y"], star["r"] = round(star["x"] + width / 2, 1), round(star["y"] + radius, 1), round(star["r"], 1)
    return {"name": name, "stars": stars, "radius": round(radius, 1), "width": round(width, 1), "height": round(2 * radius + NAME, 1)}


def _is_free(stars: list, x: float, y: float, room: float, away: float) -> bool:
    """Whether there is no star within so much room. They are in order of their distance and of their size."""
    reach = stars[0]["r"] + room if stars else 0
    for star in reversed(stars):
        if away - star["away"] > reach:
            return True
        if (star["x"] - x) ** 2 + (star["y"] - y) ** 2 < (star["r"] + room) ** 2:
            return False
    return True


def _pairs(galaxies: list, ties: list) -> list:
    """The strongest tie between two galaxies, for a few of them: the numbers of galaxy and star, and the tie."""
    where = {star["id_artist"]: (g, s) for g, galaxy in enumerate(galaxies) for s, star in enumerate(galaxy["stars"])}
    found = {}
    for one, other, qty, group in ties:
        if one not in where or other not in where:
            continue
        between = frozenset((where[one][0], where[other][0]))
        if len(between) == 2 and between not in found:
            found[between] = (where[one], where[other], (qty, group))
            if len(found) == LINES:
                break
    return list(found.values())


def _tie(galaxies: list, pair: tuple) -> dict:
    """Who a line ties, and by what."""
    *places, (qty, group) = pair
    one, other = (galaxies[g]["stars"][s] for g, s in places)
    if qty:
        about = f"{one['name']} and {other['name']}: together on {qty:,} of your records"
    else:
        # The member goes first
        one, other = (other, one) if group == one["id_artist"] else (one, other)
        about = f"{one['name']} is a member of {other['name']}"
    return {"one": one, "other": other, "about": about}


def _arrange(galaxies: list, pairs: list, width: float, stretch: tuple) -> dict:
    """Puts the galaxies next to each other, the largest in the middle."""
    width = max(width, *(galaxy["width"] for galaxy in galaxies))
    boxes = []
    for galaxy in galaxies:
        half_x, half_y = galaxy["width"] / 2, galaxy["height"] / 2
        room, turn = width / 2 - half_x, 0
        while True:
            away = 8 * math.sqrt(turn)
            x = min(max(away * math.cos(turn * GOLDEN) * stretch[0], -room), room)
            y = away * math.sin(turn * GOLDEN) * stretch[1]
            box = (x - half_x, x + half_x, y - half_y, y + half_y)
            if not any(box[0] < b[1] and b[0] < box[1] and box[2] < b[3] and b[2] < box[3] for b in boxes):
                break
            turn += 1
        boxes.append(box)
    # In the middle of the sky, also when there is more on one side
    left = (min(b[0] for b in boxes) + max(b[1] for b in boxes) - width) / 2
    top = min(b[2] for b in boxes)
    places = [{"x": round(b[0] - left, 1), "y": round(b[2] - top, 1)} for b in boxes]

    def ends(pair: tuple) -> dict:
        (one, x1, y1), (other, x2, y2) = (
            (star, places[g]["x"] + star["x"], places[g]["y"] + star["y"])
            for g, star in ((g, galaxies[g]["stars"][s]) for g, s in pair[:2])
        )
        return {
            "x1": round(x1, 1), "y1": round(y1, 1), "x2": round(x2, 1), "y2": round(y2, 1),
            "ids": f"{one['id_artist']} {other['id_artist']}",
        }

    return {
        "width": round(width, 1),
        "height": round(max(b[3] for b in boxes) - top, 1),
        "places": places,
        "lines": [ends(pair) for pair in pairs],
    }
