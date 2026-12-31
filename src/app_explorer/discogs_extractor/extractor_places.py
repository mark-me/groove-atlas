"""Asks Wikidata where the artists come from, when the owner has turned that on."""

import datetime as dt
import re

import polars as pl

from app_explorer.names import NOBODY

from .extractor_wikidata import ETLWikidata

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


class ETLPlaces(ETLWikidata):
    """Fetches the places of the artists that have a record in the collection."""

    TABLE = "artist_place"
    QUERY = QUERY
    AT_ONCE = 150
    ABOUT = "where your artists come from"

    def _to_ask(self, since: dt.datetime) -> list:
        sql = f"""
            SELECT DISTINCT ra.id_artist FROM release_artists ra
            WHERE ra.id_artist NOT IN {NOBODY}
                AND ra.id_release IN (SELECT id_release FROM collection_items)
                AND ra.id_artist NOT IN (SELECT id_artist FROM artist_place WHERE dt_asked > :since)
            ORDER BY ra.id_artist
        """
        return self.db.read_sql(sql, since=since)["id_artist"].to_list()

    def _read(self, by_artist: dict) -> dict:
        return {id_artist: place_of(rows) for id_artist, rows in by_artist.items()}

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
