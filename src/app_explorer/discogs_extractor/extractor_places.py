"""Asks Wikidata where the artists come from, when the owner has turned that on."""

import datetime as dt
import os
import re
import time

import polars as pl
import requests

from app_explorer.names import NOBODY
from log_config import logging

from .extractor import DiscogsETL

logger = logging.getLogger(__name__)

ADDRESS = "https://query.wikidata.org/sparql"
# Wikidata wants to know which program asks, and refuses one that does not say. Nothing about the owner
AGENT = f"GrooveAtlas/{os.environ.get('APP_VERSION') or 'dev'} (https://github.com/mark-me/groove-atlas)"
# So many artists in one question
ARTISTS = 150
# In seconds: to make a connection, and for an answer. Wikidata itself stops after a minute
TIMEOUT = (10, 70)
# In seconds, before the one new try, and between two questions
WAIT, BETWEEN = 10, 1
# After this long a place is asked for again, as people keep adding to Wikidata
ASK_AGAIN = dt.timedelta(days=182)

# By their number at Discogs (P1953): where a group was formed (P740) or a person was born (P19), with where
# that is (P625), its code if it is a country itself (P297), and the country it is in (P17). And the
# country of origin (P495) or of citizenship (P27)
QUERY = """
SELECT ?discogs ?item ?how ?place ?placeLabel ?at ?own ?country WHERE {
  VALUES ?discogs { %s }
  ?item wdt:P1953 ?discogs.
  VALUES (?property ?how) { (wdt:P740 "formed") (wdt:P19 "born") (wdt:P495 "origin") (wdt:P27 "citizen") }
  ?item ?property ?place.
  OPTIONAL { ?place wdt:P625 ?at. }
  OPTIONAL { ?place wdt:P297 ?own. }
  OPTIONAL { ?place wdt:P17/wdt:P297 ?country. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
}
"""
# What of an artist counts first
ORDER = ("formed", "born", "origin", "citizen")


class ETLPlaces(DiscogsETL):
    """Fetches the places of the artists that have a record in the collection.

    It comes after everything of Discogs. When Wikidata does not answer, the load goes on without it,
    and the next one asks for what is missing.
    """

    def process(self) -> bool:
        """Asks for the artists without an answer, and for those whose answer is old.

        Returns:
            bool: Whether Wikidata answered everything.
        """
        artists = self._to_ask()
        if not artists:
            return True
        logger.info(f"Ask Wikidata where {len(artists)} artists come from")
        self.progress.now("where your artists come from")
        for start in range(0, len(artists), ARTISTS):
            some = artists[start : start + ARTISTS]
            if start:
                time.sleep(BETWEEN)
            try:
                found = self._ask(some)
            except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
                # Not the text of the error: it can have the whole question in it
                logger.warning(f"Wikidata did not give the places, the next load asks again: {type(e).__name__}")
                return False
            self._store(some, found)
        return True

    def forget(self) -> None:
        """Removes the places, for an owner who has turned them off."""
        self.db.execute_sql("DELETE FROM artist_place")

    def _to_ask(self) -> list:
        """The ids of the artists to ask for."""
        since = dt.datetime.now() - ASK_AGAIN
        sql = f"""
            SELECT DISTINCT ra.id_artist FROM release_artists ra
            WHERE ra.id_artist NOT IN {NOBODY}
                AND ra.id_release IN (SELECT id_release FROM collection_items)
                AND ra.id_artist NOT IN (SELECT id_artist FROM artist_place WHERE dt_asked > :since)
            ORDER BY ra.id_artist
        """
        return self.db.read_sql(sql, since=since)["id_artist"].to_list()

    def _ask(self, artists: list) -> dict:
        """What Wikidata says of some artists, by their id. Who is not in it is not known there."""
        question = QUERY % " ".join(f'"{int(id_artist)}"' for id_artist in artists)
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
        return {id_artist: place_of(by_artist[id_artist]) for id_artist in artists if id_artist in by_artist}

    def _store(self, artists: list, found: dict) -> None:
        now = dt.datetime.now()
        nothing = {"how": None, "id_place": None, "name_place": None, "country": None, "longitude": None, "latitude": None}
        rows = [{"id_artist": id_, "dt_asked": now} | (found.get(id_) or nothing) for id_ in artists]
        schema = {
            "id_artist": pl.Int64, "dt_asked": pl.Datetime, "how": pl.String, "id_place": pl.String,
            "name_place": pl.String, "country": pl.String, "longitude": pl.Float64, "latitude": pl.Float64,
        }  # fmt: skip
        self.db.replace_rows(pl.DataFrame(rows, schema=schema), "artist_place", "id_artist", artists)


def place_of(rows: list) -> dict:
    """Where an artist comes from, by what Wikidata says of them.

    Args:
        rows (list): What it says, each with `how` and what is known of the `place`.

    Returns:
        dict: As it is stored in `artist_place`. Without a place that is smaller than a country only the
            `country`, and that can be None too.
    """
    # The same choice in each load, when there are several
    rows = sorted(rows, key=lambda row: (ORDER.index(row["how"]), _number(row["item"]), _number(row["place"]), row.get("country", "")))
    place = {"how": None, "id_place": None, "name_place": None, "longitude": None, "latitude": None}
    for row in rows:
        spot = re.fullmatch(r"Point\((-?[\d.]+(?:[eE]-?\d+)?) (-?[\d.]+(?:[eE]-?\d+)?)\)", row.get("at", ""))
        name = row.get("placeLabel", "")
        # Without a name in English the label is the number at Wikidata
        if row["how"] in ("formed", "born") and spot and "own" not in row and name and not re.fullmatch(r"Q\d+", name):
            return {
                "how": row["how"], "id_place": f"Q{_number(row['place'])}", "name_place": name,
                "country": row.get("country"), "longitude": float(spot[1]), "latitude": float(spot[2]),
            }  # fmt: skip
    return place | {"country": next((code for row in rows if (code := row.get("own") or row.get("country"))), None)}


def _number(address: str) -> int:
    """The number of something at Wikidata. One that is not known has none, and comes last."""
    found = re.search(r"/Q(\d+)$", address)
    return int(found[1]) if found else 10**12
