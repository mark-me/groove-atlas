"""The albums that the owner chose "Not for me" for, in hidden.yml next to the database.

A load replaces the database and an update replaces the app, and neither touches this file.
"""

import fcntl
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import yaml

from log_config import logging
from utils.whole_file import write_whole

logger = logging.getLogger(__name__)

REMARK = (
    "# The albums that you chose Not for me for, the last one at the end. Take a line out to bring one back.\n"
    "# What counts is the type and the id at Discogs; the title and the artist are for who reads this.\n"
)
TYPES = ("master", "release")

# What was read last, with which file that was, as each page asks for it
_last: tuple | None = None


class HiddenError(Exception):
    """The file cannot be used. The text says why."""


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
    global _last
    file = hidden_file(file_db)
    try:
        about = file.stat()
        # Before reading: a change in between is then seen the next time
        which = str(file), about.st_ino, about.st_size, about.st_mtime_ns, about.st_ctime_ns
        if not (_last and _last[0] == which):
            _last = which, _parse(file.read_bytes())
        return list(_last[1])
    except FileNotFoundError:
        return []
    except OSError as e:
        raise HiddenError(f"The file cannot be opened: {e.strerror}.") from None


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
    with _changing(file_db) as albums:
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
    with _changing(file_db) as albums:
        albums[:] = [album for album in albums if (album["type"], album["id"]) != (type_album, id_album)]


def hidden_file(file_db: str) -> Path:
    """Where the choices are: next to the database."""
    return Path(file_db).parent / "hidden.yml"


@contextmanager
def _changing(file_db: str) -> Iterator[list]:
    """Gives what is in the file to change, and writes it. One change at a time, also of two processes."""
    file = hidden_file(file_db)
    folder = os.open(file.parent, os.O_RDONLY)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX)
        before = load_hidden(file_db)
        albums = list(before)
        yield albums
        if albums != before:
            # A line for each album
            write_whole(file, REMARK + yaml.safe_dump(albums, allow_unicode=True, sort_keys=False, default_flow_style=None, width=float("inf")))
    finally:
        os.close(folder)


def _parse(content: bytes) -> list:
    """Takes the albums from the content of the file. Nothing is guessed, or an album could come back unseen."""
    try:
        # The one in C is ten times as fast, and not in every build of the package
        albums = yaml.load(content, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        raise HiddenError(f"{f'Line {mark.line + 1}' if mark else 'The file'} is not YAML.") from None
    if albums is None:
        return []
    if not isinstance(albums, list):
        raise HiddenError("The file has to be a list, with a line for each album.")
    for number, album in enumerate(albums, start=1):
        if not (isinstance(album, dict) and album.get("type") in TYPES and type(album.get("id")) is int):
            raise HiddenError(f"Album {number} in the list needs a type, master or release, and a number as its id.")
    return [album | {name: str(album.get(name) or "?") for name in ("title", "by")} for album in albums]
