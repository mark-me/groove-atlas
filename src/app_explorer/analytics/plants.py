"""The plants that pressed the records of the collection, through the years."""

from collections import Counter
from math import sqrt
from statistics import median

from app_explorer.names import plain_name
from db_operations import DBStorage

from .keep import keep
from .pressings import PRESSED_BY, records_of
from .years import year_step

# So many plants are in the picture at first
QTY_SHOWN = 20
# In pixels, the smallest dot and the largest, and how many years are named at most
SMALL, LARGE, MAX_YEARS = 11, 42, 8


class Plants(DBStorage):
    """Reads who pressed what. Each record counts, as two pressings of an album can come from two plants."""

    def most(self, with_all: bool = False) -> dict:
        """The plants that pressed the most of the records, through the years.

        Args:
            with_all (bool): Whether to give all plants, and not only the first.

        Returns:
            dict: Whether a load has looked for them (`has_looked`), how many there are (`qty`), of how many records it is known
                (`qty_records`) and of how many there are (`qty_all`), the `years` to go by, each with its place, and the
                `plants`, by the year in the middle of their records: each an `id_plant`, a `name`, how many records (`qty`),
                how many of those without a year (`qty_undated`), and a `dot` for each year, with its `year`, `qty`, place and size. Places are
                in percent.
        """
        has_looked = self.table_exists("release_companies")
        found = self._plants()
        order = sorted(found, key=lambda id_: (-len(found[id_]["records"]), found[id_]["name"].casefold(), id_))
        shown = order if with_all else order[:QTY_SHOWN]
        by_year = {id_: Counter(year for year in found[id_]["records"].values() if year) for id_ in shown}
        dated = [year for years in by_year.values() for year in years]
        # With room for a dot at both ends
        first, last = (min(dated) - 2, max(dated) + 2) if dated else (0, 1)
        most = max((qty for years in by_year.values() for qty in years.values()), default=1)

        def place(year: int) -> float:
            return round((year - first) / (last - first) * 100, 2)

        plants = [
            {
                "id_plant": id_,
                "name": found[id_]["name"],
                "qty": len(found[id_]["records"]),
                "qty_undated": len(found[id_]["records"]) - by_year[id_].total(),
                "dots": [
                    {"year": year, "qty": qty, "x": place(year), "size": round(SMALL + (LARGE - SMALL) * sqrt((qty - 1) / max(most - 1, 1)))}
                    for year, qty in sorted(by_year[id_].items())
                ],
            }
            for id_ in shown
        ]
        # Those without any year come last
        plants.sort(key=lambda one: (median(by_year[one["id_plant"]].elements()) if one["dots"] else 9999, one["name"].casefold()))
        step = year_step(last - first, MAX_YEARS)
        return {
            "has_looked": has_looked,
            "qty": len(found),
            "qty_records": len(set().union(*(plant["records"] for plant in found.values()))),
            "qty_all": self.read_sql("SELECT COUNT(DISTINCT id_release) FROM collection_items").item(),
            "years": [{"year": year, "x": place(year)} for year in range(first + 1, last) if year % step == 0] if dated else [],
            "plants": plants,
        }

    def all(self) -> list:
        """All plants, each its `id_plant`, its `name`, and how many of the records it pressed (`qty`)."""
        return [{"id_plant": id_, "name": plant["name"], "qty": len(plant["records"])} for id_, plant in self._plants().items()]

    def plant(self, id_plant: int) -> dict | None:
        """One plant with the records it pressed.

        Args:
            id_plant (int): The id of the plant at Discogs.

        Returns:
            dict | None: Its `name`, its `records` by the year of the pressing, those without one last, as `records_of` gives
                them, and the first and the last of the `years`, None when none is known. None when it pressed no record of
                the collection.
        """
        found = self._plants().get(id_plant)
        if found is None:
            return None
        records = sorted(records_of(self, list(found["records"])), key=lambda one: (one["year"] or 9999, one["title"].casefold(), one["id_release"]))
        years = [record["year"] for record in records if record["year"]]
        return {"name": found["name"], "records": records, "years": (years[0], years[-1]) if years else None}

    def _plants(self) -> dict:
        """Per plant its `name`, and its `records`: the year of each by its id, None when that is not known."""
        return keep("plants", self.file_db, self._read_plants)

    def _read_plants(self) -> dict:
        if not self.table_exists("release_companies"):
            return {}
        sql = f"""
            SELECT DISTINCT c.id_company, c.name_company, c.id_release FROM release_companies c
            WHERE c.id_company > 0 AND c.role = '{PRESSED_BY}' AND c.id_release IN (SELECT id_release FROM collection_items)
            ORDER BY ALL
        """
        rows = self.read_sql(sql).rows()
        years = {record["id_release"]: record["year"] for record in records_of(self, list({id_release for _, _, id_release in rows}))}
        plants = {}
        for id_, name, id_release in rows:
            plants.setdefault(id_, {"name": plain_name(name), "records": {}})["records"][id_release] = years[id_release]
        return plants
