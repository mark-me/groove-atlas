"""Asks Discogs again when it does not answer, so a short failure does not end a load of hours."""

import time
from collections.abc import Callable
from urllib.parse import urlsplit

from discogs_client import Client
from requests.exceptions import ChunkedEncodingError, ConnectionError, Timeout

from log_config import logging

logger = logging.getLogger(__name__)

# In seconds: to make a connection, and between two parts of an answer. Gunicorn ends a page that
# takes 30 seconds
TIMEOUTS_PAGE = (5, 15)
TIMEOUTS_LOAD = (10, 60)
# In seconds, before each new try. Without a connection nothing else can be done, so that may take
# a quarter of an hour. An error of Discogs can be about one record, and there may be more of those
WAITS_CONNECTION = (5, 30, 120, 300, 480)
WAITS_ERROR = (5, 30)


class PatientFetcher:
    """Takes the place of the fetcher of a Discogs client, and tries again what fails."""

    def __init__(self, fetcher, on_wait: Callable[[bool], None] = lambda waiting: None) -> None:
        """Initializes PatientFetcher.

        Args:
            fetcher: The fetcher that asks Discogs. It signs each request, so a new try has a
                signature of its own.
            on_wait (Callable): Is told True before a wait, and False when Discogs answers again.
        """
        self._fetcher = fetcher
        self._on_wait = on_wait

    def __getattr__(self, name: str):
        """Leaves everything but asking to the fetcher itself."""
        return getattr(self._fetcher, name)

    def fetch(self, client: Client, method: str, url: str, **kwargs) -> tuple:
        """Asks Discogs, and again after a while when there is no answer or an error 5xx.

        Args:
            client (Client): The client that asks.
            method (str): The HTTP method.
            url (str): The address.
            **kwargs: What else the fetcher takes.

        Returns:
            tuple: The content and the status. After the last try that can be an error of Discogs.

        Raises:
            ConnectionError, Timeout, ChunkedEncodingError: When there still is no connection after
                the last try.
        """
        # Apart, as a lost connection says nothing about the errors that come after it
        tries_connection = tries_error = 0
        while True:
            try:
                content, status = self._fetcher.fetch(client, method, url, **kwargs)
                if status < 500 or tries_error >= len(WAITS_ERROR):
                    if tries_connection or tries_error:
                        self._on_wait(False)
                    return content, status
                problem, wait = f"error {status}", WAITS_ERROR[tries_error]
                tries_error += 1
            except (ConnectionError, Timeout, ChunkedEncodingError) as e:
                if tries_connection >= len(WAITS_CONNECTION):
                    raise
                problem, wait = type(e).__name__, WAITS_CONNECTION[tries_connection]
                tries_connection += 1
            logger.warning(f"No answer for {urlsplit(url).path} ({problem}), asking again in {wait} s")
            self._on_wait(True)
            time.sleep(wait)


def be_patient(client: Client, on_wait: Callable[[bool], None] = lambda waiting: None) -> None:
    """Lets a client wait longer and try again, for a load. A page should not wait that long.

    Args:
        client (Client): The client of Discogs.
        on_wait (Callable): Is told when the client waits for Discogs, and when it goes on.
    """
    if not isinstance(client._fetcher, PatientFetcher):
        client.set_timeout(*TIMEOUTS_LOAD)
        client._fetcher = PatientFetcher(client._fetcher, on_wait)
