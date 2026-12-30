"""The collection through the years: from when the music is, and when each record came in."""

import math
from collections import Counter

from .artists import SQL_YEAR
from .collection import Collection
from .years import year_step

# The picture is a circle around 0, 0. A ray starts at the label of the record
INNER, OUTER = 92, 234
# How far out the years are, around the record
NAMES = 290
# Free at the top, between the last year and the first
GAP = 14
MAX_YEARS_NAMED = 9


class Figures(Collection):
    """Counts the records of the collection per year. One that is there twice counts twice."""

    def music(self) -> dict:
        """How many records have music from each year.

        Returns:
            dict: The `years`, each with a `qty`, also those in between without any; how many have
                the year of their pressing (`of_pressing`) as that of the music is not known, and
                how many are `without_year`.
        """
        sql = f"""
            SELECT y.year, y.is_of_music, COUNT(*) FROM collection_items ci
            INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release GROUP BY ALL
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

    def chosen(self, music: int | None, added: int | None) -> dict | None:
        """The year that was chosen, with its records. That of the music goes first.

        Args:
            music (int | None): The year of the music, 0 for the records without one.
            added (int | None): The year in which records were added.

        Returns:
            dict | None: The `music` or else the `added` that counts, a `title` and the `items`.
                None when no year was chosen.
        """
        if music is not None:
            added, title = None, f"Music from {music}" if music else "Without a year"
        elif added is not None:
            title = f"Added in {added}"
        else:
            return None
        return {"music": music, "added": added, "title": title, "items": self.records(music, added)}

    def records(self, music: int | None = None, added: int | None = None) -> list:
        """The records of one year.

        Args:
            music (int | None): The year of the music, 0 for those without one.
            added (int | None): Or else the year in which they were added.

        Returns:
            list: The records, by title, each with the `year` of its music and its `year_pressing`.
        """
        chosen = "TRY_CAST(LEFT(ci.date_added, 4) AS INTEGER)" if music is None else "COALESCE(y.year, 0)"
        sql = f"""
            SELECT ci.id_release, ci.title, ci.url_thumbnail, ci.url_cover, y.year, y.year_pressing
            FROM collection_items ci INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
            WHERE {chosen} = :year ORDER BY UPPER(ci.title), ci.id_release
        """
        items = self.read_sql(sql, year=added if music is None else music)
        return self._add_nested_information(lst_items=items.to_dicts())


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
