"""Keeps what Discogs answers to a load, for a feature that needs more of it than the app reads now."""

import datetime as dt
import json
import sqlite3
import time
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from discogs_client import Client

from log_config import logging

logger = logging.getLogger(__name__)

# Next to the database
FILE = "answers.db"
# What is about the login, and not about music
LOGIN = "/oauth/"
# Of SQLite: the file is no database, or a damaged one
DAMAGED = (sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT)


class Answers:
    """The file with the last answer of each address.

    A load does without it: when an answer cannot be kept, the log says so and the load goes on.
    """

    def __init__(self, file: Path) -> None:
        """Initializes Answers. The file is made or opened with the first answer.

        Args:
            file (Path): Where the answers are.
        """
        self._file = file
        self._con: sqlite3.Connection | None = None
        self._works = True
        self._qty, self._seconds = 0, 0.0

    def keep(self, address: str, content: bytes) -> None:
        """Keeps an answer, in the place of the one before it.

        Args:
            address (str): What was asked for.
            content (bytes): The answer as it came. What is not JSON is no answer.
        """
        if not self._works:
            return
        started = time.perf_counter()
        try:
            json.loads(content)
        except ValueError:
            return
        try:
            self._store(address, content)
        except sqlite3.Error as e:
            self._start_again(e, address, content)
        self._seconds += time.perf_counter() - started

    def close(self) -> None:
        """Closes the file, and logs what this load has added to it."""
        if self._con is None:
            return
        self._con.close()
        self._con = None
        size = self._file.stat().st_size / 1024**2 if self._file.exists() else 0
        logger.info(f"Kept {self._qty} answers of Discogs in {self._seconds:.1f} s, {FILE} is now {size:.1f} MB")

    def _store(self, address: str, content: bytes) -> None:
        if self._con is None:
            self._con = sqlite3.connect(self._file)
            # Without waiting for the disk each time, which takes a hundred times as long. A load that
            # is stopped loses nothing, only a computer that loses its power the last few
            self._con.execute("PRAGMA journal_mode = WAL")
            self._con.execute("PRAGMA synchronous = NORMAL")
            self._con.execute(
                "CREATE TABLE IF NOT EXISTS answers (address TEXT PRIMARY KEY, dt_answered TEXT, content BLOB)"
            )
        with self._con:
            self._con.execute(
                "INSERT OR REPLACE INTO answers VALUES (?, ?, ?)",
                (address, dt.datetime.now().isoformat(timespec="seconds"), zlib.compress(content)),
            )
        self._qty += 1

    def _start_again(self, error: sqlite3.Error, address: str, content: bytes) -> None:
        """Makes a new file in the place of a damaged one. After another error, this load keeps no more."""
        if self._con is not None:
            self._con.close()
            self._con = None
        try:
            # The last byte is the kind of error, what is before it says more about it
            if getattr(error, "sqlite_errorcode", 0) & 0xFF not in DAMAGED:
                raise error
            logger.error(f"{FILE} is damaged, starting a new one: {error}")
            for end in ("", "-wal", "-shm"):
                self._file.with_name(f"{FILE}{end}").unlink(missing_ok=True)
            self._store(address, content)
        except (sqlite3.Error, OSError) as e:
            self._works = False
            logger.error(f"The answers of Discogs are not kept, the load goes on without: {e}")


class KeepingFetcher:
    """Takes the place of the fetcher of a Discogs client, and keeps what comes in."""

    def __init__(self, fetcher, answers: Answers) -> None:
        """Initializes KeepingFetcher.

        Args:
            fetcher: The fetcher that asks Discogs.
            answers (Answers): Where to keep the answers.
        """
        self._fetcher = fetcher
        self._answers = answers

    def __getattr__(self, name: str):
        """Leaves everything but asking to the fetcher itself."""
        return getattr(self._fetcher, name)

    def fetch(self, client: Client, method: str, url: str, **kwargs) -> tuple:
        """Asks Discogs, and keeps the answer unless it is an error or about the login.

        Args:
            client (Client): The client that asks.
            method (str): The HTTP method.
            url (str): The address. The login is not in it, as that goes in a header.
            **kwargs: What else the fetcher takes.

        Returns:
            tuple: The content and the status.
        """
        content, status = self._fetcher.fetch(client, method, url, **kwargs)
        if method == "GET" and status == 200 and not urlsplit(url).path.startswith(LOGIN):
            self._answers.keep(url, content)
        return content, status


@contextmanager
def keep_answers(client: Client, folder: Path) -> Iterator[None]:
    """Keeps what Discogs answers to a client, for as long as a load takes.

    Args:
        client (Client): The client of Discogs.
        folder (Path): Where the file is.
    """
    before, answers = client._fetcher, Answers(folder / FILE)
    client._fetcher = KeepingFetcher(before, answers)
    try:
        yield
    finally:
        client._fetcher = before
        answers.close()
