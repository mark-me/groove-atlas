"""The albums that turn a round number of years old: this year for the first page and **Years**, and the next for a year."""

import datetime as dt
import random
from collections import defaultdict
from collections.abc import Iterable

from db_operations import DBStorage

from .artists import SQL_ALBUMS
from .keep import keep

# The birthdays that are round. Every ten years as well would make it nothing special
ROUND = (100, 75, 50, 25)


def by_age(records: Iterable, of_music: set, year: int) -> list:
    """The albums with a birthday in a year.

    Args:
        records (Iterable): The albums to look in, as `Tuner.records` gives them.
        of_music (set): The ids of those of which the year of the music is known, as `known_music` gives them. A
            pressing has no birthday.
        year (int): The year.

    Returns:
        list: The oldest first, each with an `age` and its `records`, in the order in which they were given.
    """
    found = defaultdict(list)
    for record in records:
        if record["id_release"] in of_music and record["year"]:
            found[year - record["year"]].append(record)
    return [{"age": age, "records": found[age]} for age in ROUND if age in found]


def known_music(file_db: str) -> set:
    """The albums of which the year of the music is known, by the id of the record that stands for each."""
    rows = DBStorage(file_db).read_sql(f"SELECT id_release, is_of_music FROM {SQL_ALBUMS}").iter_rows()
    return {id_ for id_, is_of_music in rows if is_of_music}


def birthdays(file_db: str, records: dict, year: int) -> list:
    """All albums of the collection with a birthday in a year, as `by_age` gives them.

    Args:
        file_db (str): The database.
        records (dict): The collection, as `Tuner.records` gives it.
        year (int): The year.
    """
    return keep("birthdays", file_db, lambda: by_age(records.values(), known_music(file_db), year), year)


def birthday_of(file_db: str, records: dict, day: dt.date, shown: set) -> dict | None:
    """The album with a birthday of a day, each other day.

    Args:
        file_db (str): The database.
        records (dict): The collection, as `Tuner.records` gives it.
        day (dt.date): The day.
        shown (set): The records that the first page has already, which it is never.

    Returns:
        dict | None: The record, with its `age`. None on the days between, or when there is none.
    """
    if day.toordinal() % 2:
        return None
    able = {
        record["id_release"]: record | {"age": one["age"]}
        for one in birthdays(file_db, records, day.year) for record in one["records"] if record["id_release"] not in shown
    }
    return able[random.Random(f"birthday {day}").choice(sorted(able))] if able else None
