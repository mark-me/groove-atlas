"""The copy that a load works in, and the backups."""

import datetime as dt
import fcntl
import json
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import DBAPIError

from db_operations import DBStorage, close_database
from log_config import logging

from .backups import Backups

logger = logging.getLogger(__name__)

# In the copy that is loaded into: the parts of the collection that this load has finished
TABLE_DONE = "load_done"
# A load needs room for a backup and for the copy that it works in, which grows a little
ROOM = 2.1


class NoRoomError(Exception):
    """There is too little room for a load. The text says how much it needs."""


def no_room(room: dict) -> str:
    """Says how much room is missing.

    Args:
        room (dict): How much there is, as `ManageDB.room` gives it.
    """
    return (
        f"There is too little room on the disk. A load needs {in_words(room['needs'])}, for a backup and for the copy it works in, "
        f"and {in_words(room['free'])} is free."
    )


def in_words(size: int) -> str:
    """A size as people read it, such as 267 MB or 1.3 GB.

    Args:
        size (int): The size in bytes.
    """
    if size >= 999_500_000:
        size_gb = size / 1e9
        return f"{size_gb:,.1f} GB" if size_gb < 100 else f"{size_gb:,.0f} GB"
    return f"{max(round(size / 1e6), 1) if size else 0} MB"


class ManageDB:
    """Manages database operations, including copying, replacing, and backing up.

    This class provides methods for creating copies of the database for loading data,
    replacing the original database with the loaded copy, and creating backups of the database.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes ManageDB with the database file path.

        Args:
            file_db (str): The path to the database file.
        """
        self._db_path = file_db
        self._db_dir = os.path.dirname(file_db)
        filename, self.__db_ext = os.path.splitext(file_db)
        self._db_file = os.path.basename(filename)
        self._db_load = f"{filename}_load{self.__db_ext}"
        self._db_new = f"{filename}_load_new{self.__db_ext}"
        # There when the last load ended with an error, and not when it was interrupted
        self._mark_failed = f"{filename}_load.failed"
        self._lock = f"{filename}_load.lock"
        # How often the load went on by itself. In a file, as a load can take the whole app down
        self._times = f"{filename}_load.times"
        self._exists = os.path.exists(self._db_path)

    @property
    def path_load(self) -> str:
        """The path of the copy that is loaded into."""
        return self._db_load

    @contextmanager
    def only_load(self) -> Iterator[bool]:
        """Keeps other loads away for as long as this one takes.

        The system lets go of the lock when the process ends, however that happens.

        Yields:
            bool: False if another load is running.
        """
        with open(self._lock, "w") as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                yield False
            else:
                yield True

    def state(self) -> str:
        """Tells what a load would begin with, so one can see whether another came in between.

        Returns:
            str: `unfinished` if there is a copy to go on in. Otherwise which database there is, as
                each load puts another file in its place.
        """
        if self.has_unfinished_load():
            return "unfinished"
        try:
            return str(os.stat(self._db_path).st_ino)
        except FileNotFoundError:
            return "empty"

    def times_continued(self) -> int:
        """Gives how often the load went on by itself, also before a restart of the app.

        Returns:
            int: 0 for a load that was not interrupted yet, or that its owner went on with.
        """
        try:
            with open(self._times) as file:
                return int(file.read())
        except (FileNotFoundError, ValueError):
            return 0

    def set_times_continued(self, times: int) -> None:
        """Remembers how often the load went on by itself.

        Args:
            times (int): 0 when it is finished, or its owner decides about it.
        """
        if times:
            with open(self._times, "w") as file:
                file.write(str(times))
        elif os.path.exists(self._times):
            os.remove(self._times)

    def has_unfinished_load(self) -> bool:
        """Tells whether an earlier load has left a copy behind, without opening it.

        Returns:
            bool: True if there is one.
        """
        return os.path.exists(self._db_load)

    def was_interrupted(self) -> bool:
        """Tells whether an earlier load was cut off, by a restart for instance.

        Returns:
            bool: False if there is none, or if it ended with an error.
        """
        return self.has_unfinished_load() and not os.path.exists(self._mark_failed)

    def set_failed(self, failed: bool, about: dict | None = None) -> None:
        """Remembers whether the load ended with an error, also after a restart.

        Args:
            failed (bool): False when a load begins or goes on.
            about (dict | None): What to tell the owner about it, for `failure`.
        """
        if failed:
            with open(self._mark_failed, "w") as file:
                json.dump(about or {}, file)
        elif os.path.exists(self._mark_failed):
            os.remove(self._mark_failed)

    def failure(self) -> dict | None:
        """Gives what is known about the error that ended the last load.

        Returns:
            dict | None: None if it did not end with an error. Empty if nothing is known, as after an
                error in an older version of the app.
        """
        if not self.has_unfinished_load():
            return None
        try:
            with open(self._mark_failed) as file:
                return json.load(file)
        except FileNotFoundError:
            return None
        except ValueError:
            return {}

    def can_resume(self) -> bool:
        """Checks whether a load can go on in the copy that an earlier one has left behind.

        Returns:
            bool: True if there is a copy that says what is in it, False if a new one is needed.
        """
        if not self.has_unfinished_load():
            return False
        try:
            return DBStorage(self._db_load).table_exists(TABLE_DONE)
        except DBAPIError as e:
            # Another process has it open: that is no reason to throw it away
            if "lock" in str(e).lower():
                raise
            logger.error(f"Cannot read what the unfinished load has left, starting again: {e}")
            return False

    def create_load_copy(self) -> None:
        """Creates a copy of the database for loading data, in place of what is left of another."""
        for path in (self._db_load, self._db_new):
            close_database(path)
            for leftover in (path, f"{path}.wal"):
                if os.path.exists(leftover):
                    os.remove(leftover)
        if self._exists:
            shutil.copyfile(self._db_path, self._db_new)
        # The list of the load before this one came along with the copy
        DBStorage(self._db_new).execute_sql(f"CREATE OR REPLACE TABLE {TABLE_DONE} (part VARCHAR)")
        close_database(self._db_new)
        # Only now under its own name, so a copy that is there is a whole one
        os.replace(self._db_new, self._db_load)

    def close_load_copy(self) -> None:
        """Closes the copy, so the next load can open it, also from another process."""
        close_database(self._db_load)

    def replace_db(self) -> None:
        """Replaces the original database with the loaded copy.

        This method moves the load database to the original database path in one step, so a page
        that reads the database at that moment gets either the old or the new one.
        """
        close_database(self._db_load)
        os.replace(self._db_load, self._db_path)
        self.set_times_continued(0)

    @property
    def backups(self) -> Backups:
        """The backups of the database."""
        return Backups(f"{self._db_dir}/backup", name=self._db_file)

    def room(self) -> dict:
        """How much room a new load has.

        Returns:
            dict: How many bytes are `free`, with those that the load frees itself, how many it `needs`, and whether that
                `is_enough`. A first load has nothing to copy, so it needs none.
        """
        needs = int(os.path.getsize(self._db_path) * ROOM) if self._exists else 0
        free = shutil.disk_usage(self._db_dir or ".").free
        # What is left of an earlier copy or backup is written over
        leftovers = (self._db_load, self._db_new, f"{self._db_dir}/backup/{self._db_file}.part")
        free += sum(os.path.getsize(path) for path in leftovers if os.path.exists(path))
        return {"free": free, "needs": needs, "is_enough": free >= needs}

    def create_backup(self, keep: int | None) -> None:
        """Creates a backup of the database, and then removes the ones there are too many of.

        This method creates a timestamped backup of the database file in a 'backup' directory
        within the database's directory.

        Args:
            keep (int | None): Of how many days a backup stays. None to remove nothing.

        Raises:
            NoRoomError: If there is too little room for the load. Nothing has changed then.
        """
        room = self.room()
        if not room["is_enough"]:
            raise NoRoomError(no_room(room))
        if self._exists:
            backups = self.backups
            backups.folder.mkdir(parents=True, exist_ok=True)
            # Only a whole backup gets the name of one; what is left of another is written over
            file_new = f"{backups.folder}/{self._db_file}.part"
            shutil.copyfile(self._db_path, file_new)
            os.replace(file_new, backups.path_at(dt.datetime.now()))
            if keep is not None:
                backups.clean(keep)
