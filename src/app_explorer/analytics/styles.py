"""The map of styles: the closer two are, the more they share albums and artists."""

import math

from app_explorer.missing import SQL_ALBUM
from app_explorer.names import NOBODY, plain_name

from .people import People

# With fewer styles there is no map
FEWEST = 4
# The radius of the dot of a style: the least, the most, and how much an album adds
DOT = (2, 9, 0.55)
# A style on fewer albums has its name in a smaller size
SMALL = 10
# The room around the styles on the outside, for their names
EDGE = (60, 25)
# A map of a few styles is not drawn larger, but has this much room
WIDTH = 1100


class Styles(People):
    """Reads the map of styles that a load made."""

    def are_there(self) -> bool:
        """Whether there is a map. A small collection has none, and neither has a database from before there was one."""
        return self.table_exists("style_place") and self.read_sql("SELECT COUNT(*) FROM style_place").item() >= FEWEST

    def map(self) -> dict | None:
        """The map.

        Returns:
            dict | None: The `styles`, those on the most albums first, each with its `name`, `qty` of
                albums, `x`, `y`, radius `r`, whether its name `is_small`, and the names of its
                `family`, the closest first; the `lines`, each with the names of its `ends` and where
                it goes; the `box` around it all, as an SVG wants it; and `qty_off`, how many styles
                are on too few albums to be on it. None when there is no map.
        """
        if not self.are_there():
            return None
        least, most, more = DOT
        found = {
            name: {
                "name": name, "qty": qty, "x": x, "y": y, "r": round(min(most, least + more * math.sqrt(qty)), 1),
                "is_small": qty < SMALL, "family": [],
            }
            for name, qty, x, y in self.read_sql(
                "SELECT name_style, qty_albums, x, y FROM style_place ORDER BY qty_albums DESC, name_style"
            ).rows()
        }
        lines = []
        for one, other, _ in self.read_sql("SELECT * FROM style_line ORDER BY kinship DESC, name_style, name_other").rows():
            found[one]["family"].append(other)
            found[other]["family"].append(one)
            lines.append({"ends": (one, other), "from": found[one], "to": found[other]})
        across, down = ([style[side] for style in found.values()] for side in ("x", "y"))
        width = max(WIDTH, max(across) - min(across) + 2 * EDGE[0])
        left, top = (min(across) + max(across) - width) / 2, min(down) - EDGE[1]
        sql = f"""
            SELECT COUNT(DISTINCT rs.name_style) FROM release_styles rs
            INNER JOIN {SQL_ALBUM} album ON album.id_release = rs.id_release WHERE rs.name_style <> ''
        """
        return {
            "styles": list(found.values()),
            "lines": lines,
            "box": [round(side, 1) for side in (left, top, width, max(down) + EDGE[1] - top)],
            "qty_off": max(0, self.read_sql(sql).item() - len(found)),
        }

    def ties(self, name: str, family: list) -> list:
        """What ties a style to its family.

        Args:
            name (str): The style.
            family (list): The names of the others.

        Returns:
            list: Per other its `name`, the `records` with both by year, an album once, and the `artists`
                with albums of either but none with both, each with `id_artist` and `name_artist`.
        """
        sql = f"""
            SELECT DISTINCT album.id_album, rs.name_style FROM release_styles rs
            INNER JOIN {SQL_ALBUM} album ON album.id_release = rs.id_release
        """
        albums = {}
        for id_album, style in self.read_sql(sql).rows():
            if style == name or style in family:
                albums.setdefault(style, set()).add(id_album)
        sql = f"""
            SELECT DISTINCT album.id_album, a.id_artist, a.name_artist FROM release_artists ra
            INNER JOIN {SQL_ALBUM} album ON album.id_release = ra.id_release
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist NOT IN {NOBODY}
        """
        names, made_by = {}, {}
        for id_album, id_artist, name_artist in self.read_sql(sql).rows():
            names[id_artist] = plain_name(name_artist)
            made_by.setdefault(id_album, set()).add(id_artist)
        found = {other: between(albums.get(name, set()), albums.get(other, set()), made_by) for other in family}
        records = self._of_albums({id_album for both, _ in found.values() for id_album in both})
        return [
            {
                "name": other,
                "records": sorted(
                    (records[id_album] for id_album in both), key=lambda record: (record["year"] or math.inf, record["title"])
                ),
                "artists": sorted(
                    ({"id_artist": id_, "name_artist": names[id_]} for id_ in artists), key=lambda one: one["name_artist"].casefold()
                ),
            }
            for other, (both, artists) in found.items()
        ]

    def _of_albums(self, ids: set) -> dict:
        """The record per album: the pressing that was added first."""
        sql = f"""
            SELECT album.id_album, album.id_release FROM {SQL_ALBUM} album
            INNER JOIN collection_items ci ON ci.id_release = album.id_release
            WHERE album.id_album IN ({", ".join(map(str, ids)) or "NULL"})
            GROUP BY ALL ORDER BY MIN(ci.date_added) NULLS LAST, album.id_release
        """
        first = {}
        for id_album, id_release in self.read_sql(sql).rows():
            first.setdefault(id_album, id_release)
        records = self._records(set(first.values()))
        return {id_album: records[id_release] for id_album, id_release in first.items()}


def between(one: set, other: set, made_by: dict) -> tuple[set, set]:
    """What ties two styles.

    Args:
        one (set): The albums of the one.
        other (set): The albums of the other.
        made_by (dict): The artists per album.

    Returns:
        tuple[set, set]: The albums that have both, and the artists with albums of either who have none with both.
    """
    both = one & other
    of = [{artist for album in some for artist in made_by.get(album, ())} for some in (one, other, both)]
    return both, (of[0] & of[1]) - of[2]
