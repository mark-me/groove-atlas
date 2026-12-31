"""The albums that the owner chose "Not for me" for, in hidden.yml next to the database."""

from pathlib import Path

from app_explorer.choices import Choices, ChoicesError
from log_config import logging

logger = logging.getLogger(__name__)

REMARK = (
    "# The albums that you chose Not for me for, the last one at the end. Take a line out to bring one back.\n"
    "# What counts is the type and the id at Discogs; the title and the artist are for who reads this.\n"
)
TYPES = ("master", "release")


class HiddenError(ChoicesError):
    """The file cannot be used. The text says why."""


def _check(albums: list) -> list:
    if not isinstance(albums, list):
        raise HiddenError("The file has to be a list, with a line for each album.")
    for number, album in enumerate(albums, start=1):
        if not (isinstance(album, dict) and album.get("type") in TYPES and type(album.get("id")) is int):
            raise HiddenError(f"Album {number} in the list needs a type, master or release, and a number as its id.")
    return [album | {name: str(album.get(name) or "?") for name in ("title", "by")} for album in albums]


_file = Choices("hidden.yml", REMARK, _check, HiddenError)


def load_hidden(file_db: str) -> list:
    """Reads what is hidden, as it is in the file now.

    Args:
        file_db (str): The database that the file is next to.

    Returns:
        list: The albums, each with a `type`, an `id`, a `title` and who it is `by`, the last hidden
            at the end.

    Raises:
        HiddenError: If the file cannot be opened, or something in it is wrong.
    """
    return _file.load(file_db)


def hidden_keys(file_db: str) -> set:
    """The type and the id of what is hidden. Nothing when the file cannot be used.

    Args:
        file_db (str): The database that the file is next to.
    """
    try:
        return {(album["type"], album["id"]) for album in load_hidden(file_db)}
    except HiddenError as e:
        logger.warning(f"Nothing is hidden, as hidden.yml cannot be used: {e}")
        return set()


def hide(file_db: str, album: dict) -> None:
    """Hides an album. One that is hidden already stays where it is in the list.

    Args:
        file_db (str): The database that the file is next to.
        album (dict): Its `type`, `id` and `title`, and who it is `by`.

    Raises:
        HiddenError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _file.changing(file_db) as albums:
        if (album["type"], album["id"]) not in {(one["type"], one["id"]) for one in albums}:
            albums.append({name: album[name] for name in ("type", "id", "title", "by")})


def bring_back(file_db: str, type_album: str, id_album: int) -> None:
    """Hides an album no longer.

    Args:
        file_db (str): The database that the file is next to.
        type_album (str): `master` or `release`.
        id_album (int): Its id at Discogs, among those of that type.

    Raises:
        HiddenError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _file.changing(file_db) as albums:
        albums[:] = [album for album in albums if (album["type"], album["id"]) != (type_album, id_album)]


def hidden_file(file_db: str) -> Path:
    """Where the choices are: next to the database."""
    return _file.file(file_db)
