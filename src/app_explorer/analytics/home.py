"""What the first page shows: the sky, and a card for each part of the app with something of today."""

import datetime as dt
import random

from .figures import Figures, rays
from .keep import keep
from .people import People
from .sky import Sky, sky
from .today import Today
from .tuner import Tuner
from .worth_finding import worth_finding

# One of so many is on many of your records
MOST = 12

def first_page(file_db: str, day: dt.date) -> dict:
    """What the first page shows on a day.

    Args:
        file_db (str): The database.
        day (dt.date): The day.

    Returns:
        dict: The `sky`, as `sky` gives it, and the `cards`.
    """
    def make() -> dict:
        db_sky = Sky(file_db=file_db)
        return {"sky": sky(db_sky.artists(), db_sky.ties()), "cards": cards(file_db, day)}

    # Working it out takes a few times as long as the page
    return keep("home", file_db, make, day)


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
        "missing": worth_finding(file_db, day),
        "person": People(file_db=file_db).often(MOST, lambda people: _of_the_day("person", day, people)),
        "year": _year(file_db),
    }


def _of_the_day(kind: str, day: dt.date, some: list):
    return random.Random(f"{kind} {day}").choice(some)


def _year(file_db: str) -> dict | None:
    """The year with the most music, how many records there are in all, and the rays of the picture."""
    music = Figures(file_db=file_db).music()
    found = rays(music["years"])
    if not found:
        return None
    most = next(ray for ray in found if ray["is_most"])
    total = sum(ray["qty"] for ray in found) + music["without_year"]
    return {"year": most["year"], "qty": most["qty"], "qty_all": total, "rays": [ray for ray in found if ray["path"]]}
