"""The collection through the years: from when the music is, and when each record came in."""

import math
from collections import Counter

from app_explorer.missing import SQL_PRESSINGS

from .artists import SQL_ALBUMS, SQL_YEAR
from .collection import Collection
from .years import year_step

# The picture is a circle around 0, 0. A ray starts at the label of the record
INNER, OUTER = 92, 234
# How far out the years are, around the record
NAMES = 290
# Free at the top, between the last year and the first
GAP = 14
MAX_YEARS_NAMED = 9
# The years that records can be chosen by, besides that of the music
SQL_BY = {
    "pressing": "NULLIF(ci.year_released, 0)", "added": "TRY_CAST(LEFT(ci.date_added, 4) AS INTEGER)",
}


class Figures(Collection):
    """Counts the collection per year: albums by the year of the music, and otherwise every copy."""

    def music(self) -> dict:
        """How many albums have music from each year.

        Returns:
            dict: The `years`, each with a `qty`, also those in between without any; how many have
                the year of their pressing (`of_pressing`) as that of the music is not known, and
                how many are `without_year`.
        """
        sql = f"""
            SELECT year, is_of_music, COUNT(*) FROM {SQL_ALBUMS} GROUP BY ALL
        """
        rows = self.read_sql(sql).rows()
        found = Counter()
        for year, _, qty in rows:
            found[year] += qty
        without_year = found.pop(None, 0)
        return {
            "years": _filled(found),
            "of_pressing": sum(qty for year, is_of_music, qty in rows if year and not is_of_music),
            "without_year": without_year,
        }

    def pressings(self) -> dict:
        """How many records were pressed in each year.

        Returns:
            dict: The `years`, each with a `qty`, also those in between without any, and how many
                are `without_year`, as no other year can take its place.
        """
        sql = "SELECT NULLIF(year_released, 0) AS year, COUNT(*) FROM collection_items GROUP BY 1"
        found = dict(self.read_sql(sql).rows())
        without_year = found.pop(None, 0)
        return {"years": _filled(found), "without_year": without_year}

    def decades(self) -> list:
        """For each decade of the music, how many records are from the time itself.

        Returns:
            list: The decades that have records, the earliest first, each with a `name`, a `qty`, how
                many were pressed in the year their music came out (`then`), how many `later`, and of
                how many one of the two years is not known (`unknown`). Those three add up to `qty`.
        """
        # A pressing from before its music is a mistake at Discogs
        sql = f"""
            SELECT y.year // 10 * 10 AS decade, COUNT(*) AS qty,
                COUNT(*) FILTER (y.is_of_music AND y.year_pressing <= y.year) AS "then",
                COUNT(*) FILTER (y.is_of_music AND y.year_pressing > y.year) AS later
            FROM collection_items ci INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
            WHERE y.year IS NOT NULL GROUP BY 1 ORDER BY 1
        """
        return [
            {"name": f"{decade:.0f}s", "qty": qty, "then": then, "later": later, "unknown": qty - then - later}
            for decade, qty, then, later in self.read_sql(sql).rows()
        ]

    def added(self) -> list:
        """How many records were added in each year.

        Returns:
            list: The years with a `qty`, also those in between without any.
        """
        sql = """
            SELECT TRY_CAST(LEFT(date_added, 4) AS INTEGER) AS year, COUNT(*)
            FROM collection_items GROUP BY 1 HAVING year IS NOT NULL
        """
        return _filled(dict(self.read_sql(sql).rows()))

    def chosen(self, music: int | None = None, pressing: int | None = None, added: int | None = None) -> dict | None:
        """The year that was chosen, with its records. The first that is there counts.

        Args:
            music (int | None): The year of the music, 0 for the records without one.
            pressing (int | None): The year of the pressing, 0 for the records without one.
            added (int | None): The year in which records were added.

        Returns:
            dict | None: By which year it was chosen (`by`: `music`, `pressing` or `added`), the
                `year`, a `title` and the `items`. None when no year was chosen.
        """
        if music is not None:
            by, year, title = "music", music, f"Music from {music}" if music else "Without a year"
        elif pressing is not None:
            by, year, title = "pressing", pressing, f"Pressed in {pressing}" if pressing else "Without a year of the pressing"
        elif added is not None:
            by, year, title = "added", added, f"Added in {added}"
        else:
            return None
        return {"by": by, "year": year, "title": title, "items": self.records(by, year)}

    def records(self, by: str, year: int) -> list:
        """The records of one year.

        Args:
            by (str): Which year that is: `music`, for albums, or one of `SQL_BY`.
            year (int): The year, 0 for the records of which it is not known.

        Returns:
            list: The records, by title, each with the `year` of its music and its `year_pressing`. An
                album has its `qty_pressings` and `qty_copies` too, and the formats of all pressings.
        """
        if by == "music":
            sql = f"SELECT *, url_thumb AS url_thumbnail FROM {SQL_ALBUMS} WHERE COALESCE(year, 0) = :year ORDER BY UPPER(title), id_release"
            items = self._add_nested_information(lst_items=self.read_sql(sql, year=year).to_dicts())
            formats = self._formats_of_albums()
            return [item | {"formats": formats.get(item["id_release"], [])} for item in items]
        sql = f"""
            SELECT ci.id_release, ci.title, ci.url_thumbnail, ci.url_cover, y.year, y.year_pressing
            FROM collection_items ci INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
            WHERE COALESCE({SQL_BY[by]}, 0) = :year ORDER BY UPPER(ci.title), ci.id_release
        """
        return self._add_nested_information(lst_items=self.read_sql(sql, year=year).to_dicts())

    def _formats_of_albums(self) -> dict:
        """The formats of all pressings of each album, by the pressing that was added first."""
        sql = f"""
            SELECT DISTINCT pressing.id_first, rf.name_format FROM release_formats rf
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = rf.id_release ORDER BY ALL
        """
        found = {}
        for id_first, name_format in self.read_sql(sql).rows():
            found.setdefault(id_first, []).append({"name_format": name_format})
        return found


def _filled(found: dict) -> list:
    """The years in order, with a zero for those in between that have nothing."""
    if not found:
        return []
    return [{"year": year, "qty": found.get(year, 0)} for year in range(min(found), max(found) + 1)]


def rays(years: list) -> list:
    """Works out a ray for each year, from the top and with the clock.

    Args:
        years (list): The years, each with a `qty`.

    Returns:
        list: The years with, for the picture, the `path` of the ray, or None without records, the
            place of its end (`x`, `y`), `is_most` for the year with the most, or the first of
            those, and `name_x` and `name_y` for a year to name at the edge.
    """
    if not years:
        return []
    most = max(year["qty"] for year in years)
    first_most = next(year["year"] for year in years if year["qty"] == most)
    # Not too wide, or a collection of two years looks like a cake
    each = min((360 - GAP) / len(years), 22)
    step = year_step(len(years), MAX_YEARS_NAMED)
    result = []
    for place, year in enumerate(years):
        start = GAP / 2 + place * each
        middle = start + each / 2
        length = INNER + (OUTER - INNER) * year["qty"] / most
        ray = year | {"path": None, "is_most": year["year"] == first_most, "name_x": None}
        if year["qty"]:
            # A little space between the rays
            corners = [
                _point(INNER, start + each * 0.1), _point(length, start + each * 0.1),
                _point(length, start + each * 0.9), _point(INNER, start + each * 0.9),
            ]
            ray["path"] = "M" + " L".join(f"{x} {y}" for x, y in corners) + "Z"
        ray["x"], ray["y"] = _point(length + 16, middle)
        if year["year"] % step == 0:
            ray["name_x"], ray["name_y"] = _point(NAMES, middle)
        result.append(ray)
    return result


def _point(radius: float, degrees: float) -> tuple:
    angle = math.radians(degrees - 90)
    return round(radius * math.cos(angle), 1), round(radius * math.sin(angle), 1)
