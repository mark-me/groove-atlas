"""Asks Wikidata about artists and labels: what each kind of question has in common."""

import datetime as dt
import os
import time

import requests

from log_config import logging

from .extractor import DiscogsETL
from .progress import Progress

logger = logging.getLogger(__name__)

ADDRESS = "https://query.wikidata.org/sparql"
# Wikidata wants to know which program asks, and refuses one that does not say. Nothing about the owner
AGENT = f"GrooveAtlas/{os.environ.get('APP_VERSION') or 'dev'} (https://github.com/mark-me/groove-atlas)"
# In seconds: to make a connection, and for an answer. Wikidata itself stops after a minute
TIMEOUT = (10, 70)
# In seconds, before the one new try, and between two questions
WAIT, BETWEEN = 10, 1
# After this long the same is asked again, as people keep adding to Wikidata
ASK_AGAIN = dt.timedelta(days=182)


class ETLWikidata(DiscogsETL):
    """Asks one kind of question about artists or labels, and stores the answers in a table of its own.

    When Wikidata does not answer, the load goes on without it, and the next one asks for what is
    missing. Whoever makes a kind of question says what is below, and has `_to_ask`, `_read` and `_store`.
    """

    # The table with the answers, each with `dt_asked`
    TABLE: str
    # The question, with a place for their numbers at Discogs, and for how many it is at once
    QUERY: str
    AT_ONCE: int
    # What is asked, for the page and the log
    ABOUT: str

    def parts(self) -> list:
        """The ids without an answer, and those whose answer is old, by so many as one question takes."""
        ids = self._to_ask(dt.datetime.now() - ASK_AGAIN)
        if ids:
            logger.info(f"Ask Wikidata {self.ABOUT}: {len(ids)} to ask for")
        return [ids[start : start + self.AT_ONCE] for start in range(0, len(ids), self.AT_ONCE)]

    def process(self) -> bool:
        """Asks all of this kind, outside the step for Wikidata: `ask_all` is that step.

        Returns:
            bool: Whether Wikidata answered everything.
        """
        for number, ids in enumerate(self.parts()):
            if number:
                time.sleep(BETWEEN)
            self.progress.now(self.ABOUT)
            if not self.ask(ids):
                return False
        return True

    def ask(self, ids: list) -> bool:
        """Asks one question, and stores the answer.

        Args:
            ids (list): One of `parts`.

        Returns:
            bool: Whether Wikidata answered.
        """
        try:
            found = self._read(self._ask(ids))
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
            # Not the text of the error: it can have the whole question in it
            logger.warning(f"Wikidata did not say {self.ABOUT}, the next load asks again: {type(e).__name__}")
            return False
        self._store(ids, found)
        return True

    def forget(self) -> None:
        """Removes the answers, for an owner who has turned this off."""
        self.db.execute_sql(f"DELETE FROM {self.TABLE}")

    def _to_ask(self, since: dt.datetime) -> list:
        """The ids to ask for: those without an answer from after `since`."""
        raise NotImplementedError

    def _read(self, by_id: dict) -> dict:
        """What to store of an answer, by the id."""
        raise NotImplementedError

    def _store(self, ids: list, found: dict) -> None:
        """Stores it, also that those who are not in `found` were asked for."""
        raise NotImplementedError

    def _ask(self, ids: list) -> dict:
        """The rows that Wikidata gives, by the id. What is not in it is not known there."""
        question = self.QUERY % " ".join(f'"{int(id_)}"' for id_ in ids)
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
        by_id = {}
        for row in rows:
            by_id.setdefault(int(row["discogs"]), []).append(row)
        return {id_: by_id[id_] for id_ in ids if id_ in by_id}


def ask_all(kinds: list, progress: Progress) -> bool:
    """Asks every kind of question, as the last step of a load.

    Args:
        kinds (list): The kinds, each an `ETLWikidata`.
        progress (Progress): Where to report how far it is.

    Returns:
        bool: Whether Wikidata answered everything. After a question without an answer it is not asked
            the next, as that would only wait as long again.
    """
    progress.step("wikidata")
    questions = [(kind, ids) for kind in kinds for ids in kind.parts()]
    for number, (kind, ids) in enumerate(questions, start=1):
        if number > 1:
            time.sleep(BETWEEN)
        progress.artist(number, len(questions), kind.ABOUT)
        if not kind.ask(ids):
            return False
    return True
