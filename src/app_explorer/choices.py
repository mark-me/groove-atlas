"""A file with choices next to the database, such as hidden.yml. They are of the owner, or of all guests together.

A load replaces the database and an update replaces the app, and neither touches such a file.
"""

import fcntl
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import yaml

from log_config import logging
from utils.whole_file import write_whole

logger = logging.getLogger(__name__)


class ChoicesError(Exception):
    """The file cannot be used. The text says why."""


class Choices:
    """Reads and writes a list of choices, a line for each."""

    def __init__(self, name: str, remark: str, check: Callable[[list], list], error: type[ChoicesError]) -> None:
        """Initializes Choices.

        Args:
            name (str): The name of the file.
            remark (str): What the file says about itself, at the top.
            check (Callable[[list], list]): Gives the choices as the app uses them, or raises the error.
            error (type[ChoicesError]): What to raise when the file cannot be used.
        """
        self.name = name
        self._remark = remark
        self._check = check
        self._error = error
        # What was read last, with which file that was, as each page asks for it
        self._last: tuple | None = None

    def file(self, file_db: str) -> Path:
        """Where the file is: next to the database."""
        return Path(file_db).parent / self.name

    def load(self, file_db: str) -> list:
        """Reads the choices, as they are in the file now.

        Args:
            file_db (str): The database that the file is next to.

        Returns:
            list: The choices, the last one at the end. Empty without a file.

        Raises:
            ChoicesError: If the file cannot be opened, or something in it is wrong.
        """
        file = self.file(file_db)
        try:
            about = file.stat()
            # Before reading: a change in between is then seen the next time
            which = str(file), about.st_ino, about.st_size, about.st_mtime_ns, about.st_ctime_ns
            # Taken once, as another thread can put something else there
            last = self._last
            if not (last and last[0] == which):
                last = self._last = which, self._parse(file.read_bytes())
            return list(last[1])
        except FileNotFoundError:
            return []
        except OSError as e:
            raise self._error(f"The file cannot be opened: {e.strerror}.") from None

    @contextmanager
    def changing(self, file_db: str) -> Iterator[list]:
        """Gives what is in the file to change, and writes it. One change at a time, also of two processes."""
        file = self.file(file_db)
        folder = os.open(file.parent, os.O_RDONLY)
        try:
            fcntl.flock(folder, fcntl.LOCK_EX)
            before = self.load(file_db)
            choices = list(before)
            yield choices
            if choices != before:
                # A line for each
                text = yaml.safe_dump(choices, allow_unicode=True, sort_keys=False, default_flow_style=None, width=float("inf"))
                write_whole(file, self._remark + text)
        finally:
            os.close(folder)

    def _parse(self, content: bytes) -> list:
        """Takes the choices from the content of the file. Nothing is guessed, or one could be lost unseen."""
        try:
            # The one in C is ten times as fast, and not in every build of the package
            choices = yaml.load(content, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            raise self._error(f"{f'Line {mark.line + 1}' if mark else 'The file'} is not YAML.") from None
        return [] if choices is None else self._check(choices)


def of_each(name: str, remark: str, check: Callable[[list], list], error: type[ChoicesError]) -> dict[bool, Choices]:
    """A file of the owner, and one next to it that all guests share, such as `trip.yml` and `trip-guests.yml`.

    Args:
        name (str): The name of that of the owner, without `.yml`.
        remark (str): What both files say about themselves, at the top.
        check (Callable[[list], list]): As for `Choices`.
        error (type[ChoicesError]): As for `Choices`.

    Returns:
        dict[bool, Choices]: Both, by whether it is that of the guests.
    """
    return {
        False: Choices(f"{name}.yml", remark, check, error),
        True: Choices(f"{name}-guests.yml", f"# This one is of your guests.\n{remark}", check, error),
    }


TYPES = ("master", "release")


class AlbumChoices(Choices):
    """The same for albums at Discogs. What counts is the type and the id of each."""

    def __init__(self, name: str, remark: str, error: type[ChoicesError]) -> None:
        """Initializes AlbumChoices. For what it takes, see `Choices`."""
        super().__init__(name, remark, self._check_albums, error)

    def keys(self, file_db: str) -> set:
        """The type and the id of each. Nothing when the file cannot be used.

        Args:
            file_db (str): The database that the file is next to.
        """
        try:
            return {(album["type"], album["id"]) for album in self.load(file_db)}
        except self._error as e:
            logger.warning(f"What is in {self.name} does not count, as it cannot be used: {e}")
            return set()

    def add(self, file_db: str, album: dict) -> None:
        """Adds an album. One that is there already stays where it is in the list.

        Args:
            file_db (str): The database that the file is next to.
            album (dict): Its `type`, `id` and `title`, and who it is `by`.

        Raises:
            ChoicesError: If the file cannot be used. It is then as it was.
            OSError: If it cannot be written. It is then as it was.
        """
        with self.changing(file_db) as albums:
            if (album["type"], album["id"]) not in {(one["type"], one["id"]) for one in albums}:
                albums.append({name: album[name] for name in ("type", "id", "title", "by")})

    def take_out(self, file_db: str, type_album: str, id_album: int) -> None:
        """Takes an album out.

        Args:
            file_db (str): The database that the file is next to.
            type_album (str): `master` or `release`.
            id_album (int): Its id at Discogs, among those of that type.

        Raises:
            ChoicesError: If the file cannot be used. It is then as it was.
            OSError: If it cannot be written. It is then as it was.
        """
        with self.changing(file_db) as albums:
            albums[:] = [album for album in albums if (album["type"], album["id"]) != (type_album, id_album)]

    def _check_albums(self, albums: list) -> list:
        if not isinstance(albums, list):
            raise self._error("The file has to be a list, with a line for each album.")
        for number, album in enumerate(albums, start=1):
            if not (isinstance(album, dict) and album.get("type") in TYPES and type(album.get("id")) is int):
                raise self._error(f"Album {number} in the list needs a type, master or release, and a number as its id.")
        return [album | {name: str(album.get(name) or "?") for name in ("title", "by")} for album in albums]
