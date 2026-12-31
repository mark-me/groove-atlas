"""Asks Wikidata about the artists: what each kind of question has in common."""

import datetime as dt
import os
import time

import requests

from log_config import logging

from .extractor import DiscogsETL

logger = logging.getLogger(__name__)

ADDRESS = "https://query.wikidata.org/sparql"
# Wikidata wants to know which program asks, and refuses one that does not say. Nothing about the owner
AGENT = f"GrooveAtlas/{os.environ.get('APP_VERSION') or 'dev'} (https://github.com/mark-me/groove-atlas)"
# In seconds: to make a connection, and for an answer. Wikidata itself stops after a minute
TIMEOUT = (10, 70)
# In seconds, before the one new try, and between two questions
WAIT, BETWEEN = 10, 1
# After this long an artist is asked for again, as people keep adding to Wikidata
ASK_AGAIN = dt.timedelta(days=182)


class ETLWikidata(DiscogsETL):
    """Asks one kind of question about artists, and stores the answers in a table of its own.

    It comes after everything of Discogs. When Wikidata does not answer, the load goes on without it,
    and the next one asks for what is missing. Whoever makes a kind of question says what is below, and
    has `_to_ask`, `_read` and `_store`.
    """

    # The table with the answers, by `id_artist`, each with `dt_asked`
    TABLE: str
    # The question, with a place for the numbers of the artists, and for how many it is at once
    QUERY: str
    ARTISTS: int
    # What is asked, for the page and the log
    ABOUT: str

    def process(self) -> bool:
        """Asks for the artists without an answer, and for those whose answer is old.

        Returns:
            bool: Whether Wikidata answered everything.
        """
        artists = self._to_ask(dt.datetime.now() - ASK_AGAIN)
        if not artists:
            return True
        logger.info(f"Ask Wikidata {self.ABOUT}, for {len(artists)} artists")
        self.progress.now(self.ABOUT)
        for start in range(0, len(artists), self.ARTISTS):
            some = artists[start : start + self.ARTISTS]
            if start:
                time.sleep(BETWEEN)
            try:
                found = self._read(self._ask(some))
            except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
                # Not the text of the error: it can have the whole question in it
                logger.warning(f"Wikidata did not say {self.ABOUT}, the next load asks again: {type(e).__name__}")
                return False
            self._store(some, found)
        return True

    def forget(self) -> None:
        """Removes the answers, for an owner who has turned this off."""
        self.db.execute_sql(f"DELETE FROM {self.TABLE}")

    def _to_ask(self, since: dt.datetime) -> list:
        """The ids of the artists to ask for: those without an answer from after `since`."""
        raise NotImplementedError

    def _read(self, by_artist: dict) -> dict:
        """What to store of an answer, by the id of the artist."""
        raise NotImplementedError

    def _store(self, artists: list, found: dict) -> None:
        """Stores it, also that those who are not in `found` were asked for."""
        raise NotImplementedError

    def _ask(self, artists: list) -> dict:
        """The rows that Wikidata gives, by the id of the artist. Who is not in it is not known there."""
        question = self.QUERY % " ".join(f'"{int(id_artist)}"' for id_artist in artists)
        for is_last in (False, True):
            try:
                answer = requests.post(
                    ADDRESS,
                    data={"query": question},
                    headers={"User-Agent": AGENT, "Accept": "application/sparql-results+json"},
                    timeout=TIMEOUT,
                )
                answer.raise_for_status()
                break
            except requests.RequestException:
                if is_last:
                    raise
                time.sleep(WAIT)
        rows = [{name: one["value"] for name, one in row.items()} for row in answer.json()["results"]["bindings"]]
        by_artist = {}
        for row in rows:
            by_artist.setdefault(int(row["discogs"]), []).append(row)
        return {id_artist: by_artist[id_artist] for id_artist in artists if id_artist in by_artist}
