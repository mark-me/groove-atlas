"""What the first page shows: the sky, and a card for each part of the app with something of today."""

import datetime as dt
import random
from pathlib import Path

from .discover import Discover
from .figures import Figures, rays
from .people import People
from .sky import Sky, sky
from .today import Today
from .tuner import Tuner

# One of so many is worth finding today, and one of so many is on many of your records
BEST, MOST = 50, 12

# The last answer. Working it out takes a few times as long as the page, and it only changes with
# the database and the day
_kept = {}


def first_page(file_db: str, day: dt.date) -> dict:
    """What the first page shows on a day.

    Args:
        file_db (str): The database.
        day (dt.date): The day.

    Returns:
        dict: The `sky`, as `sky` gives it, and the `cards`.
    """
    asked = file_db, day, _state(file_db)
    kept = _kept.get("page")
    if kept is None or kept[0] != asked:
        db_sky = Sky(file_db=file_db)
        kept = asked, {"sky": sky(db_sky.artists(), db_sky.ties()), "cards": cards(file_db, day)}
        _kept["page"] = kept
    return kept[1]


def _state(file_db: str) -> tuple:
    """What tells whether the database is another one than before. A load puts a new file in its place."""
    files = (Path(file_db), Path(f"{file_db}.wal"))
    return tuple((s.st_ino, s.st_mtime_ns, s.st_size) for s in (f.stat() for f in files if f.exists()))


def cards(file_db: str, day: dt.date) -> dict:
    """Something of the collection for each part of the app.

    Args:
        file_db (str): The database.
        day (dt.date): The day, which decides what it is.

    Returns:
        dict: The `record` of today, a release that is `missing`, a `person` on many records and the
            `year` that most music is from. Each is None without an answer.
    """
    records = Tuner(file_db).records()
    return {
        "record": Today(file_db).record(records, day),
        "missing": _missing(file_db, day, records),
        "person": People(file_db=file_db).often(MOST, lambda people: _of_the_day("person", day, people)),
        "year": _year(file_db),
    }


def _of_the_day(kind: str, day: dt.date, some: list):
    return random.Random(f"{kind} {day}").choice(some)


def _missing(file_db: str, day: dt.date, records: dict) -> dict | None:
    """One of the best known releases that are missing, with the artist and how many records by them there are."""
    best = Discover(file_db=file_db).missing()["best"][:BEST]
    if not best:
        return None
    release = _of_the_day("missing", day, best)
    artist = release["artists"][0]
    qty = sum(any(by["id_artist"] == artist["id_artist"] for by in record["artists"]) for record in records.values())
    return release | {"artist": artist, "qty_records": qty}


def _year(file_db: str) -> dict | None:
    """The year with the most music, how many records there are in all, and the rays of the picture."""
    music = Figures(file_db=file_db).music()
    found = rays(music["years"])
    if not found:
        return None
    most = next(ray for ray in found if ray["is_most"])
    total = sum(ray["qty"] for ray in found) + music["without_year"]
    return {"year": most["year"], "qty": most["qty"], "qty_all": total, "rays": [ray for ray in found if ray["path"]]}
