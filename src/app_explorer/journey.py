"""The logbook of the explorer, in journey.yml next to the database, and that of the guests in journey-guests.yml."""

from app_explorer.choices import TYPES, ChoicesError, of_each

REMARK = (
    "# The logbook of the explorer: a line for each stop, the last one at the end. Take all lines out to begin anew.\n"
    "# What counts is the star, and the type and the id of the album at Discogs.\n"
)


class JourneyError(ChoicesError):
    """The file cannot be used. The text says why."""


def _check(stops: list) -> list:
    if not isinstance(stops, list):
        raise JourneyError("The file has to be a list, with a line for each stop.")
    for number, stop in enumerate(stops, start=1):
        if not (isinstance(stop, dict) and type(stop.get("star")) is int and stop.get("type") in TYPES and type(stop.get("id")) is int):
            raise JourneyError(f"Stop {number} needs a number as its star, a type, master or release, and a number as its id.")
    return [stop | {name: str(stop.get(name) or "?") for name in ("name", "title")} for stop in stops]


_files = of_each("journey", REMARK, _check, JourneyError)


def load_journey(file_db: str, guests: bool) -> list:
    """Reads the stops.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.

    Returns:
        list: The stops, the last one at the end. Each has the `star` with its `name`, the `type`, the `id` and the `title` of the album you are at
            there, and the `kind` of way it came by. After a way it has what tied the two: the ties `near` and `tie` of `reasons.py`, and the albums it
            went from (`at`) and `to`. That last one stays when you land on another album of the same star. Without a way it can have a `line` of `own_way.py`.

    Raises:
        JourneyError: If the file cannot be used.
    """
    return _files[guests].load(file_db)


def add_stop(file_db: str, guests: bool, stop: dict) -> None:
    """Adds a stop. Another album of the same star takes the place of the one you were at, as you have not left.

    The same one again is for what Discogs told since of who led there: that comes along with the tie.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.
        stop (dict): The stop.

    Raises:
        JourneyError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _files[guests].changing(file_db) as stops:
        if stops and stops[-1]["star"] == stop["star"]:
            last, tie = stops[-1], stop.get("tie", {})
            is_told = "there" in tie and last["id"] == stop["id"] and last.get("at") == stop["at"] and last.get("tie", {}).get("who") == tie["who"]
            stops[-1] = last | {name: stop[name] for name in ("type", "id", "title")} | ({"tie": tie} if is_told else {})
        else:
            stops.append(stop)


def begin_again(file_db: str, guests: bool) -> None:
    """Empties the logbook.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.

    Raises:
        JourneyError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _files[guests].changing(file_db) as stops:
        stops.clear()
