"""Where the owner is on the trip through time, in trip.yml next to the database, and where the guests are in trip-guests.yml."""

from app_explorer.choices import ChoicesError, of_each

REMARK = "# The year you are at on the trip through time. Take the line out to begin again.\n"


class TripError(ChoicesError):
    """The file cannot be used. The text says why."""


def _check(years: list) -> list:
    if not (isinstance(years, list) and len(years) <= 1 and all(isinstance(one, dict) and type(one.get("year")) is int for one in years)):
        raise TripError("The file has to be a list with one line, that has a number as its year.")
    return years


_files = of_each("trip", REMARK, _check, TripError)


def year_of_trip(file_db: str, guests: bool) -> int | None:
    """The year someone has gone on to, None for who has not.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.

    Raises:
        TripError: If the file cannot be used.
    """
    return next((one["year"] for one in _files[guests].load(file_db)), None)


def go_to_year(file_db: str, guests: bool, year: int) -> None:
    """Keeps the year someone goes to, in the place of the one before. Not when that was.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.
        year (int): The year.

    Raises:
        TripError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _files[guests].changing(file_db) as years:
        years[:] = [{"year": year}]
