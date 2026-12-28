"""The copy that a load works in, and the backups."""

import fcntl
import json
import os
import shutil
import time
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import DBAPIError

from db_operations import DBStorage, close_database
from log_config import logging

from .backup_cleaner import BackupCleaner

logger = logging.getLogger(__name__)

# In the copy that is loaded into: the parts of the collection that this load has finished
TABLE_DONE = "load_done"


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

    def create_backup(self) -> None:
        """Creates a backup of the database.

        This method creates a timestamped backup of the database file in a 'backup' directory
        within the database's directory. Old backups are cleaned up based on a retention policy.
        """
        if self._exists:
            dir_backup = f"{self._db_dir}/backup"
            if not os.path.exists(dir_backup):
                os.makedirs(dir_backup)
            file_backup = f"{dir_backup}/{self._db_file}_" + time.strftime("%Y%m%d_%H%M%S") + ".db"
            # Only a whole backup gets the name of one; what is left of another is written over
            file_new = f"{dir_backup}/{self._db_file}.part"
            shutil.copyfile(self._db_path, file_new)
            os.replace(file_new, file_backup)
            BackupCleaner(dir_backup=dir_backup).clean_old_backups()
