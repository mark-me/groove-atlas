"""Which version of the app did the last load, so the settings can say what a new one brings."""

import os
import re

import polars as pl

from db_operations import DBStorage

_VERSION = re.compile(r"([0-9]{1,6})\.([0-9]{1,6})\.([0-9]{1,6})")
# A load from before v0.24.0 did not keep its version. What tells it is a table that came with a version that needed a load. The newest first
_CAME_WITH = {
    "star": "0.22.0", "release_companies": "0.19.0", "song": "0.17.0", "family": "0.15.0", "label_album": "0.14.0", "artist_place": "0.13.0",
    "open_star": "0.11.0", "album_place": "0.10.0", "wantlist": "0.9.0", "collection_copies": "0.6.0", "picture_asked": "0.5.0",
}


def number(version: object) -> tuple | None:
    """The three numbers of a version, to compare it with. None for what is no release, such as `dev`.

    Args:
        version (object): The version, such as `0.9.0`, which comes before `0.10.0`.
    """
    # Of at most six digits each, as the browser sends one too
    found = _VERSION.fullmatch(version) if isinstance(version, str) else None
    return found and tuple(int(part) for part in found.groups())


def keep_version(file_db: str) -> None:
    """Keeps, at the begin of a load, which version does it. The load works in a copy, so the pages see it once the load is done.

    Args:
        file_db (str): The copy that the load works in.
    """
    DBStorage(file_db).replace_all(pl.DataFrame({"version": [os.environ.get("APP_VERSION") or "dev"]}), "load_version")


def version_of_load(file_db: str) -> str:
    """The version that did the last load, or else the newest one that it has the tables of.

    Args:
        file_db (str): The database.

    Returns:
        str: The version, `0.0.0` for a load from before all of those.
    """
    db = DBStorage(file_db)
    kept = db.read_table("load_version").to_series().to_list() if db.table_exists("load_version") else []
    if kept and number(kept[0]):
        return kept[0]
    return next((version for name_table, version in _CAME_WITH.items() if db.table_exists(name_table)), "0.0.0")
