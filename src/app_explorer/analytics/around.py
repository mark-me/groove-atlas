"""Who belongs to an artist, as orbits around them."""

import math

from app_explorer.names import plain_name

from .people import People

# On one orbit. The page has the others in its list
SHOWN = 8

# The picture on a wide screen, in pixels from the middle: how far each orbit reaches
ORBITS = ((210, 142), (360, 252), (505, 358))
# The room that a planet and its name take
PLANET = (104, 98)
# Above and below the outer orbit. A name hangs below its planet, so below needs the most
MARGIN = 72
# The names of the orbits are in the corner at the top left
CORNER = (260, 90)
WIDTH = 1110
STEPS = 24


class Around(People):
    """Finds the members, groups, offshoots and similar artists of an artist."""

    def orbits(self, id_artist: int, similar: list) -> list:
        """The orbits around an artist, the closest first.

        Args:
            id_artist (int): The artist.
            similar (list): The artists that are alike, the most alike first.

        Returns:
            list: The orbits with someone on them, each with its `parts`, the artists that are
                `shown` and `qty`, how many there are. Each artist is on one orbit only.
        """
        members, groups = self._members(id_artist), self._groups(id_artist)
        offshoots = self._offshoots(id_artist)
        parts = [
            [("Group members", members), ("Member of groups", groups)],
            [("Offshoots", offshoots)],
            [("Similar artists", [(row["id_artist"], row["name_artist"]) for row in similar])],
        ]
        found, seen = [], {id_artist}
        for orbit in parts:
            kept = []
            for name, artists in orbit:
                new = [artist for artist in dict(artists).items() if artist[0] not in seen]
                seen.update(id_ for id_, _ in new)
                if new:
                    kept.append({"name": name, "artists": [{"id_artist": i, "name_artist": n} for i, n in new]})
            if kept:
                found.append(kept)
        self._describe([artist for orbit in found for part in orbit for artist in part["artists"]])
        result = []
        for orbit in found:
            for part in orbit:
                if part["name"] != "Similar artists":  # Those are in the order of how alike they are
                    part["artists"].sort(key=lambda a: (-a["qty_records"], a["name_artist"].casefold()))
            artists = [artist for part in orbit for artist in part["artists"]]
            result.append({"parts": orbit, "shown": artists[:SHOWN], "qty": len(artists)})
        place(result)
        return result

    def _members(self, id_artist: int) -> list:
        sql = """
            SELECT id_member, MIN(name_member) FROM artist_members WHERE id_artist = :id GROUP BY 1
            UNION ALL
            SELECT g.id_artist, MIN(a.name_artist) FROM artist_groups g
            INNER JOIN artist a ON a.id_artist = g.id_artist WHERE g.id_group = :id GROUP BY 1
        """
        return self.read_sql(sql, id=id_artist).rows()

    def _groups(self, id_artist: int) -> list:
        sql = """
            SELECT id_group, MIN(name_group) FROM artist_groups WHERE id_artist = :id GROUP BY 1
            UNION ALL
            SELECT m.id_artist, MIN(a.name_artist) FROM artist_members m
            INNER JOIN artist a ON a.id_artist = m.id_artist WHERE m.id_member = :id GROUP BY 1
        """
        return self.read_sql(sql, id=id_artist).rows()

    def _offshoots(self, id_artist: int) -> list:
        """The other groups of the members, as far as the collection has something by them."""
        sql = """
            WITH membership AS (
                SELECT id_artist AS id_group, id_member FROM artist_members
                UNION SELECT id_group, id_artist FROM artist_groups
            )
            SELECT DISTINCT a.id_artist, a.name_artist
            FROM membership mine
            INNER JOIN membership other ON other.id_member = mine.id_member
            INNER JOIN artist a ON a.id_artist = other.id_group
            WHERE mine.id_group = :id AND a.id_artist IN (
                SELECT ra.id_artist FROM release_artists ra
                INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            )
        """
        return self.read_sql(sql, id=id_artist).rows()

    def _describe(self, artists: list) -> None:
        """Adds what the page shows of each artist.

        That is their picture or `initials`, the `qty_records` that are by them, and `page`: `artist`
        or `person` for a page in the app, None for who only Discogs has a page of.

        Args:
            artists (list): The artists, each with an id and a name.
        """
        if not artists:
            return
        ids = ", ".join(str(int(artist["id_artist"])) for artist in artists)
        sql = f"""
            SELECT ra.id_artist, COUNT(DISTINCT ra.id_release) FROM release_artists ra
            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist IN ({ids}) GROUP BY 1
        """
        records = dict(self.read_sql(sql).iter_rows())
        people = {credit["id_artist"] for credit in self._credits(f"AND c.id_artist IN ({ids})")}
        self._add_pictures(artists)
        for artist in artists:
            id_ = artist["id_artist"]
            artist["name_artist"] = plain_name(artist["name_artist"])
            artist["initials"] = initials(artist["name_artist"])
            artist["qty_records"] = records.get(id_, 0)
            artist["page"] = "artist" if id_ in records else "person" if id_ in people else None


def initials(name: str) -> str:
    """Two letters for who has no picture, such as "PF" for "The Pink Floyd"."""
    words = [word for word in name.split() if word[0].isalnum()]
    if len(words) > 1 and words[0].lower() == "the":
        words = words[1:]
    if not words:
        return name[:1]
    return (words[0][0] + (words[-1][0] if len(words) > 1 else "")).upper()


def place(orbits: list) -> None:
    """Gives everyone who is shown an `x` and `y` in the picture, so that none is on another.

    Each orbit is turned until its planets are as far as possible from what is there already.

    Args:
        orbits (list): The orbits, the closest first. Each gets its `width` and
            `height` too, and the height that the picture needs when it is the outer one.
    """
    if not orbits:
        return
    top = -ORBITS[len(orbits) - 1][1] - MARGIN
    taken = [((0, 0), (150, 150)), (((CORNER[0] - WIDTH) / 2, top + CORNER[1] / 2), CORNER)]
    for orbit, (width, height) in zip(orbits, ORBITS, strict=False):
        qty = len(orbit["shown"])
        best = max(
            ([_point(width, height, (i + step / STEPS) / qty) for i in range(qty)] for step in range(STEPS)),
            key=lambda points: min(_room(point, other) for point in points for other in taken),
        )
        for artist, (x, y) in zip(orbit["shown"], best, strict=True):
            artist["x"], artist["y"] = round(x), round(y)
        orbit["width"], orbit["height"] = 2 * width, 2 * height
        orbit["height_picture"] = 2 * (height + MARGIN)  # When this is the outer one
        taken += [(point, PLANET) for point in best]


def _point(width: int, height: int, turn: float) -> tuple:
    angle = 2 * math.pi * turn - math.pi / 2  # From the top, with the clock
    return width * math.cos(angle), height * math.sin(angle)


def _room(point: tuple, other: tuple) -> float:
    """The space between a planet and something else, below zero when they are on each other."""
    (x, y), (width, height) = other
    return max(
        abs(point[0] - x) - (PLANET[0] + width) / 2, abs(point[1] - y) - (PLANET[1] + height) / 2
    )
