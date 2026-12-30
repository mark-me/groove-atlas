"""Where the change of the prices comes from, as the sliders of a mixing desk."""

from collections import defaultdict

from db_operations import DBStorage

from .artists import SQL_YEAR
from .prices import SQL_AT_LOAD
from .value import way

# What the records can be divided by, with what a record without one is called
SQL_GROUPS = {
    "genre": ("SELECT DISTINCT id_release, name_genre FROM release_genres", "No genre"),
    "decade": (f"SELECT id_release, (year // 10 * 10)::BIGINT || 's' FROM {SQL_YEAR} WHERE year IS NOT NULL", "No year"),
    "format": ("SELECT DISTINCT id_release, name_format FROM release_formats", "No format"),
    "label": ("SELECT DISTINCT id_release, name_label FROM release_labels", "No label"),
}
# The sliders that change the most have one of their own, the others share the last one
MAX_SLIDERS, OTHERS = 12, "Others"
# With fewer records a slider says little
FEW = 3
MAX_RECORDS = 50
# In pixels. Zero is halfway, and a slider stops before the end
HEIGHT, EDGE = 220, 16


class Desk(DBStorage):
    """Divides what the prices changed over genres, decades, formats or labels."""

    def sliders(self, changed: dict, by: str | None = None, chosen: str | None = None) -> dict:
        """Works out the picture. A record in two groups gives each of them half of its change.

        Args:
            changed (dict): What `Prices.changed` gives.
            by (str | None): One of `SQL_GROUPS`, anything else is the genre.
            chosen (str | None): The name of the slider to show the records of.

        Returns:
            dict: What it is divided `by`, and the `choices` for that. The `sliders`, each with its
                `name`, the `change` and which `way` that is, how many records (`qty`), whether that is `few`, and in pixels
                its `place` from below and its `reach` from zero; the `total` of all; the `best` and
                the `worst` one, None when none gained or lost; the `height`, and where `zero` is.
                The `chosen` slider with its `records`, or None.
        """
        by = by if by in SQL_GROUPS else "genre"
        sql, without = SQL_GROUPS[by]
        names = defaultdict(list)
        for id_release, name in self.read_sql(sql).rows():
            if name:
                names[id_release].append(name)
        groups = defaultdict(list)
        for copy in changed["copies"]:
            if copy["price_first"] is None:
                continue
            of_copy = names.get(copy["id_release"], [without])
            change = copy["price_now"] - copy["price_first"]
            for name in of_copy:
                groups[name].append(copy | {"change": change, "share": change / len(of_copy), "parts": len(of_copy)})
        sliders = _placed(_folded(groups), by)
        ups = [slider for slider in sliders if slider["way"] == "up"]
        downs = [slider for slider in sliders if slider["way"] == "down"]
        found = next((slider for slider in sliders if slider["name"] == chosen), None)
        return {
            "by": by,
            "choices": list(SQL_GROUPS),
            "sliders": sliders,
            "total": sum(slider["change"] for slider in sliders),
            "best": max(ups, key=lambda slider: slider["change"], default=None),
            "worst": min(downs, key=lambda slider: slider["change"], default=None),
            "height": HEIGHT,
            "zero": HEIGHT / 2,
            "chosen": found and found | {"records": self._at_discogs(found["records"][:MAX_RECORDS], changed["until"])},
        }

    def _at_discogs(self, records: list, until) -> list:
        """Adds how many people wanted each record and how many were for sale, at its start and now.

        Also its cover, the `year` of its music and its `year_pressing`.
        """
        if not records:
            return []
        ids = ", ".join(str(int(record["id_release"])) for record in records)
        sql = f"""
            SELECT id_release, dt_loaded, qty_want, qty_for_sale FROM ({SQL_AT_LOAD})
            WHERE id_release IN ({ids}) AND dt_loaded <= :until ORDER BY dt_stored
        """
        at_load, last = {}, {}
        for id_release, load, *numbers in self.read_sql(sql, until=until).rows():
            at_load[id_release, load] = last[id_release] = numbers
        sql = f"""
            SELECT DISTINCT ON (ci.id_release) ci.id_release, y.year, y.year_pressing,
                COALESCE(NULLIF(ci.url_cover, ''), NULLIF(ci.url_thumbnail, '')) AS url_cover
            FROM collection_items ci INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
            WHERE ci.id_release IN ({ids}) ORDER BY ci.id_release, url_cover NULLS LAST
        """
        about = {row.pop("id_release"): row for row in self.read_sql(sql).to_dicts()}
        found = []
        for record in records:
            # The price of a load without one is from before the period, so then there is no start
            then = at_load.get((record["id_release"], record["dt_priced"]), (None, None))
            now = last.get(record["id_release"], (None, None))
            found.append(record | about.get(record["id_release"], {}) | {
                "want": {"now": now[0], "change": _difference(then[0], now[0])},
                "for_sale": {"now": now[1], "change": _difference(then[1], now[1])},
            })
        return found


def _difference(then: int | None, now: int | None) -> int | None:
    return None if then is None or now is None else now - then


def _folded(groups: dict) -> list:
    """The groups as sliders, those that change the least together in one."""
    sliders = [
        {
            "name": name, "change": sum(record["share"] for record in records), "qty": len(records),
            "records": sorted(records, key=lambda record: abs(record["change"]), reverse=True),
        }
        for name, records in groups.items()
    ]
    sliders.sort(key=lambda slider: (-abs(slider["change"]), -slider["qty"], slider["name"]))
    if len(sliders) <= MAX_SLIDERS:
        return sliders
    rest = [record for slider in sliders[MAX_SLIDERS - 1:] for record in slider["records"]]
    # A record can be in more than one of them, and counts once there, with what it gives to each
    once = {}
    for record in rest:
        share = record["share"] + once.get(record["id_instance"], {"share": 0})["share"]
        once[record["id_instance"]] = record | {"share": share}
    records = sorted(once.values(), key=lambda record: abs(record["change"]), reverse=True)
    others = {"name": OTHERS, "change": sum(record["share"] for record in records), "qty": len(records), "records": records}
    return [*sliders[: MAX_SLIDERS - 1], others]


def _placed(sliders: list, by: str) -> list:
    """The sliders in their order, from the most gained to the most lost, or the decades in time."""
    order = (lambda slider: slider["name"]) if by == "decade" else (lambda slider: -slider["change"])
    # What has no decade, and the others, go last
    last = (OTHERS, SQL_GROUPS[by][1])
    most = max((abs(slider["change"]) for slider in sliders), default=0)
    placed = []
    for slider in sorted(sliders, key=lambda slider: (slider["name"] in last, order(slider))):
        part = slider["change"] / most if way(most) == "up" else 0
        up = part * (HEIGHT / 2 - EDGE)
        placed.append(slider | {
            "way": way(slider["change"]), "few": slider["qty"] < FEW, "place": round(HEIGHT / 2 + up, 1), "reach": round(abs(up), 1),
        })
    return placed
