"""How the collection grew: when each album came, and which galaxy grew when."""

from collections import Counter
from datetime import date

from db_operations import DBStorage

from app_explorer.missing import SQL_ALBUM

# So many records on one day are entered, not bought
ENTERED = 20
# A day like that comes on its own when it is this long after the last, and after half of the collection
APART = 365
# With fewer albums or years than this after the start there is nothing to show
ALBUMS, YEARS = 30, 1
# How far above the usual a galaxy has to be to stand out, in standard deviations
CLEAR = 2.5


def entered_until(days: list) -> date | None:
    """Until when the collection was being entered, so the dates say nothing about when it came.

    Args:
        days (list): The day each record was added.

    Returns:
        date | None: The last day of entering, or None when that never happened.
    """
    count, before, last = Counter(days), 0, None
    for day in sorted(count):
        is_near = last is not None and (day - last).days <= APART
        if count[day] >= ENTERED and (is_near or before < len(days) / 2):
            last = day
        before += count[day]
    return last


def periods(added: dict, galaxy: dict, until: date | None) -> list:
    """How many albums each galaxy got per year. The first period is what was there at the start.

    Args:
        added (dict): Per album the day its first record was added.
        galaxy (dict): Per album its galaxy, without the loose ones.
        until (date | None): What `entered_until` found.

    Returns:
        list: Each with its `year`, None for the start, and the number per galaxy, `new`. Empty when
            too little came after the start.
    """
    later = {a: day for a, day in added.items() if until is None or day > until}
    if len(later) < ALBUMS or (max(later.values()) - min(later.values())).days < YEARS * 365:
        return []
    # Without a day it was there at the start too
    found = {None: Counter()} if until or any(album not in added for album in galaxy) else {}
    found |= {year: Counter() for year in range(min(later.values()).year, max(later.values()).year + 1)}
    for album, part in galaxy.items():
        found[later[album].year if album in later else None][part] += 1
    return [{"year": year, "new": new} for year, new in found.items()]


def grew_most(new: Counter, whole: Counter) -> int | None:
    """The galaxy that got more in a year than in the others, or None when nothing stands out.

    Args:
        new (Counter): The number per galaxy in a period.
        whole (Counter): The number per galaxy in all years together, without the start.
    """
    qty, total = sum(new.values()), sum(whole.values())
    if not qty:
        return None
    more = {g: n - qty * whole[g] / total for g, n in new.items()}
    best = max(more, key=lambda g: (more[g], -g))
    # Well above what chance gives, and not on two or three albums
    if new[best] < 5 or more[best] < CLEAR * (qty * whole[best] / total) ** 0.5:
        return None
    return best


def turned(found: list, least: int = 5) -> list:
    """Which galaxies got a larger or smaller part of what came after the start than they had in it.

    Args:
        found (list): What `periods` found.
        least (int): From how many percent points on.

    Returns:
        list: The galaxy, with its percentage at the start and after it, the largest gain first.
    """
    if not found or found[0]["year"] is not None:
        return []
    start, later = found[0]["new"], sum((p["new"] for p in found[1:]), Counter())
    if not start or not later:
        return []
    parts = [
        (g, round(100 * start[g] / sum(start.values())), round(100 * later[g] / sum(later.values())))
        for g in sorted(start | later)
    ]
    return sorted((p for p in parts if abs(p[2] - p[1]) >= least), key=lambda p: (p[1] - p[2], p[0]))


class Added(DBStorage):
    """Reads when the records came."""

    def days(self) -> list:
        """The day that each record was added, for every copy."""
        sql = "SELECT TRY_CAST(LEFT(date_added, 10) AS DATE) AS day FROM collection_items WHERE day IS NOT NULL"
        return [day for day, in self.read_sql(sql).rows()]

    def first_days(self) -> dict:
        """Per release the day that its first copy was added, without those of which it is not known."""
        sql = """
            SELECT id_release, MIN(TRY_CAST(LEFT(date_added, 10) AS DATE)) AS day
            FROM collection_items GROUP BY id_release HAVING day IS NOT NULL
        """
        return dict(self.read_sql(sql).rows())

    def albums(self) -> dict:
        """Per star, by its release, the day that the first record of its album was added. None when it is not known."""
        sql = f"""
            SELECT place.id_release, MIN(TRY_CAST(LEFT(ci.date_added, 10) AS DATE)) AS day
            FROM collection_items ci
            INNER JOIN {SQL_ALBUM} pressing ON pressing.id_release = ci.id_release
            INNER JOIN album_place place ON place.id_album = pressing.id_album
            GROUP BY place.id_release
        """
        return dict(self.read_sql(sql).rows())


def growth(file_db: str, galaxies: list) -> dict | None:
    """How the universe grew, a step for each year.

    Args:
        file_db (str): The database.
        galaxies (list): The galaxies, as `universe` gives them.

    Returns:
        dict | None: The `steps`, `turned` as a text, and per release the number of the step in which it
            came (`came`). The number of a step is its year, and that of the start the year before the
            first. None when too little came after the start.
    """
    db = Added(file_db)
    days, stars = db.days(), db.albums()
    added = {id_: day for id_, day in stars.items() if day}
    until = entered_until(days)
    galaxy = {id_: one["id_galaxy"] for one in galaxies for group in one["groups"] for id_ in group["core"] + group["outsiders"]}
    found = periods(added, galaxy, until)
    if not found:
        return None
    has_start = found[0]["year"] is None
    start = found[1]["year"] - 1 if has_start else found[0]["year"]
    came = {id_: added[id_].year if id_ in added and (until is None or added[id_] > until) else start for id_ in galaxy.keys() | stars.keys()}
    new_all = Counter(came.values())
    whole = sum((one["new"] for one in found[has_start:]), Counter())
    names = {one["id_galaxy"]: one["name"] or "Your albums" for one in galaxies}
    steps, had, had_all = [], Counter(), 0
    for one in found:
        number, new = one["year"] or start, one["new"]
        had, had_all = had + new, had_all + new_all[number]
        best = grew_most(new, whole) if one["year"] else None
        steps.append({
            "number": number,
            "year": one["year"],
            "name": str(one["year"] or "At the start"),
            "about": _about(one["year"], new_all[number], had_all) + (f" “{names[best]}” got {new[best]} of them, a larger part than in other years." if best is not None else ""),
            "galaxies": {id_: _of_galaxy(had[id_], new[id_] if one["year"] else 0) for id_ in names},
        })
    return {"steps": steps, "turned": _turned(turned(found), names), "came": came}


def _about(year: int | None, new: int, had: int) -> str:
    """What came in a step, and how many albums there were by then."""
    if year is None:
        return f"{_albums(had)}, from before the dates say when you got them."
    return f"{f'{new:,}' if new else 'no'} new, {_albums(had)} by then."


def _of_galaxy(had: int, new: int) -> str:
    return (_albums(had) if had else "no albums yet") + (f", {new:,} new" if new else "")


def _albums(qty: int) -> str:
    return f"{qty:,} {'album' if qty == 1 else 'albums'}"


def _turned(found: list, names: dict) -> str:
    """The galaxy with the largest gain and that with the largest loss, as a text. Empty without any."""
    gain = [one for one in found[:1] if one[2] > one[1]]
    loss = [one for one in found[-1:] if one[2] < one[1]]
    return " ".join(
        f"“{names[id_]}” was {before}% of your albums at the start, and {after}% of those that came later."
        for id_, before, after in gain + loss
    )
