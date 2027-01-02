"""What the first page shows: a card for each part of the app with something of today. And the page of the galaxies."""

import datetime as dt
import random

from .birthdays import birthday_of
from .brought import just_in
from .did_you_know import did_you_know
from .figures import Figures, rays
from .forgotten import forgotten
from .growth import growth
from .keep import keep
from .look import look
from .open_stars import OpenStars
from .people import People
from .today import Today
from .stars import journey_of
from .trip import on_the_way
from .tuner import Tuner, records_of
from .universe import Universe, about, universe
from .worth_finding import worth_finding
from .year_in_records import year_of_card

# One of so many is on many of your records
MOST = 12


def first_page(file_db: str, day: dt.date, guests: bool, another: int | None = None, find: str | None = None) -> dict:
    """What the first page shows on a day.

    Args:
        file_db (str): The database.
        day (dt.date): The day.
        guests (bool): Whether a guest asks, who has a trip and a journey of their own.
        another (int | None): The record that may be forgotten to show another one than.
        find (str | None): The `key` of the find to show another one than.

    Returns:
        dict: Whether it `has_galaxies`, and if not, whether those still need a load (`needs_load`), the `cards`,
            the album with a `birthday` that takes the place of the card `year` each other day, the year to look back on
            (`year_card`), the `trip` through time and the `journey` of the explorer for who is on it, the newest albums (`just_in`), what you may not know (`find`), and the record that may be `forgotten`.
    """
    shown = keep("home", file_db, lambda: cards(file_db, day), day)
    records = records_of(file_db)
    new = just_in(file_db, records, day)
    taken = {shown["record"]["id_release"]} if shown["record"] else set()
    # All day the same, so it goes before the forgotten one, of which another can be asked
    birthday = keep("birthday", file_db, lambda: birthday_of(file_db, records, day, taken | {one["id_release"] for one in new}), day)
    if birthday:
        taken.add(birthday["id_release"])
    return {
        "has_galaxies": Universe(file_db=file_db).are_there(),
        "needs_load": not Universe(file_db=file_db).is_there(),
        "cards": shown,
        "birthday": birthday,
        "trip": on_the_way(file_db, guests),
        "journey": journey_of(file_db, guests),
        "year_card": keep("year_card", file_db, lambda: year_of_card(file_db, day), day),
        "just_in": new,
        "find": did_you_know(file_db, day, find),
        "forgotten": forgotten(file_db, records, day, taken, another),
    }


def galaxies_page(file_db: str, galaxy: int | None = None, album: int | None = None, artist: str = "", until: int | None = None, missed: str = "") -> dict:
    """What the page of the galaxies shows.

    Args:
        file_db (str): The database.
        galaxy (int | None): The galaxy to open.
        album (int | None): The release of the album to show a card of.
        artist (str): The name of the artist to light up.
        until (int | None): The step of `growth` to show.
        missed (str): The `key` of the missed album to show a card of.

    Returns:
        dict: The `universe`, as `picture` gives it, what to show of it, as `look` gives it, and whether it still `needs_load`.
    """
    # Working it out takes a few times as long as the page, and it is the same every day
    found = keep("universe", file_db, lambda: picture(file_db))
    return {
        "universe": found,
        "look": look(file_db, found, galaxy, album, artist, until, missed) if found else None,
        "needs_load": found is None and not Universe(file_db=file_db).is_there(),
    }


def picture(file_db: str) -> dict | None:
    """The albums as stars, with what to say about them.

    Args:
        file_db (str): The database.

    Returns:
        dict | None: As `universe` gives it, with the `loose` releases, the `bundles`, the `records` by
            release, how it grew (`growth`), the open stars per galaxy (`missed`),
            for how many more the details are still to come (`qty_to_come`), and in `albums` the title, the artists and the year of each as one text. A group
            has a text `about` it too. None without albums, and in a database that no load has divided.
    """
    db = Universe(file_db=file_db)
    if not db.is_there():
        return None
    loose, bundles = db.loose(), db.bundles()
    db_open = OpenStars(file_db)
    galaxies, missed = db.galaxies(), db_open.by_galaxy()
    for galaxy in galaxies:
        qty = len(missed.get(galaxy["id_galaxy"], []))
        if qty and len(galaxies) > 1:
            galaxy["about"] = f"{about(galaxy)}, and {qty}\N{NO-BREAK SPACE}you\N{NO-BREAK SPACE}miss"
    found = universe(galaxies, loose, bundles)
    if found is None:
        return None
    for galaxy in found["galaxies"]:
        for group in galaxy["groups"]:
            group["about"] = about(group)
    names = {galaxy["id_galaxy"]: galaxy["name"] for galaxy in found["galaxies"]}
    bundles = [bundle | {"names": [names[one] for one in bundle["galaxies"]]} for bundle in bundles]
    tuner = Tuner(file_db)
    records = tuner.by_pressing(tuner.records())
    return found | {"loose": loose, "missed": missed, "qty_to_come": db_open.qty_to_come() if missed else 0, "growth": growth(file_db, found["galaxies"]), "bundles": bundles, "records": records, "albums": {id_: _text(record) for id_, record in records.items()}}


def _text(record: dict) -> str:
    """What an album is called: by whom, its title, and the year of the music."""
    by = ", ".join(artist["name"] for artist in record["artists"])
    return " – ".join(part for part in (by, record["title"]) if part) + (f" ({record['year']})" if record["year"] else "")


def cards(file_db: str, day: dt.date) -> dict:
    """Something of the collection for each part of the app.

    Args:
        file_db (str): The database.
        day (dt.date): The day, which decides what it is.

    Returns:
        dict: The `record` of today, a release that is `missing`, a `person` on many records and the
            `year` that most music is from. Each is None without an answer.
    """
    records = records_of(file_db)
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
