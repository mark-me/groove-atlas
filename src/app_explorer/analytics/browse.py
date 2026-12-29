"""What **Artists** and **Records** list: what is on a station, or what a search finds."""

from .paging import QTY_PER_STEP, in_steps
from .search import best_first
from .tuner import Tuner, artists_of, by_name, tune


def browse(file_db: str, kind: str, genre: str | None = None, style: str | None = None, text: str = "", qty: int = QTY_PER_STEP) -> dict:
    """Finds what to list.

    Args:
        file_db (str): The database.
        kind (str): `artists` or `collection_items`.
        genre (str | None): The genre of the station, None for everything.
        style (str | None): Its style, None for all.
        text (str): A text to search for, whichever station is on.
        qty (int): How many to show. Rounded up to a whole number of steps.

    Returns:
        dict: The `kind`, all `records`, the `station`, the `text`, the `choice` that belongs in a
            link to the same, and the `found` part of the list: of the text, or else of the station.
            That has what is `shown`, how many there are (`qty`), and `more`, how many to show next,
            or None when all are shown.
    """
    records = Tuner(file_db=file_db).records()
    text = text.strip()
    station = tune(records, genre, style, count_artists=kind == "artists")
    wanted = _search(kind, records, text) if text else _on_station(kind, station)
    return {
        "kind": kind,
        "records": records,
        "station": station,
        "text": text,
        "choice": {"genre": station["genre"], "style": station["style"], "q": text or None},
        "found": _part(file_db, kind, wanted, qty),
    }


def first_of_station(file_db: str, asked: dict) -> dict:
    """The first of the station, whatever is searched for.

    Args:
        file_db (str): The database.
        asked (dict): What `browse` gave.

    Returns:
        dict: The same as `found` of `browse`.
    """
    return _part(file_db, asked["kind"], _on_station(asked["kind"], asked["station"]), QTY_PER_STEP)


def _on_station(kind: str, station: dict) -> list:
    return station["artists"] if kind == "artists" else list(station["records"].values())


def _search(kind: str, records: dict, text: str) -> list:
    """The artists or records with a text in their name."""
    key = "name" if kind == "artists" else "title"
    wanted = sorted(artists_of(records), key=lambda a: by_name(a["name"])) if kind == "artists" else list(records.values())
    return best_first([item for item in wanted if text.lower() in item[key].lower()], key, text)


def _part(file_db: str, kind: str, wanted: list, qty: int) -> dict:
    shown, more = in_steps(wanted, qty)
    if kind == "artists":
        Tuner(file_db=file_db).add_pictures(shown)
    return {"shown": shown, "qty": len(wanted), "more": more}
