"""Asks Wikidata which albums of the artists are studio albums, when the owner has turned that on."""

import datetime as dt

import polars as pl

from app_explorer.missing import sql_with_albums

from .extractor_wikidata import ETLWikidata

# By their number at Discogs (P1953): what they perform (P175) that has the number of a master there (P1954),
# with what it is (P31) and which form it has (P7937)
QUERY = """
SELECT DISTINCT ?discogs ?master ?kind WHERE {
  VALUES ?discogs { %s }
  ?artist wdt:P1953 ?discogs.
  ?work wdt:P175 ?artist; wdt:P1954 ?master.
  { ?work wdt:P31 ?kind. } UNION { ?work wdt:P7937 ?kind. }
}
"""
# What Wikidata calls an album that is no studio album. The first that fits counts
OTHERS = {
    "Q222910": "compilation", "Q209939": "live", "Q4176708": "soundtrack", "Q963099": "remix",
    "Q10590726": "video", "Q20089094": "video", "Q134556": "single", "Q169930": "ep",
}  # fmt: skip
# A studio album, and an album of which it does not say more
STUDIO = {"Q208569", "Q482994"}


class ETLKinds(ETLWikidata):
    """Fetches what kind of albums the artists made of whom the collection has some albums."""

    TABLE = "album_kind"
    QUERY = QUERY
    AT_ONCE = 50
    ABOUT = "which albums are studio albums"

    def _to_ask(self, since: dt.datetime) -> list:
        sql = f"""
            WITH {sql_with_albums()}
            SELECT id_artist FROM with_albums
            WHERE id_artist NOT IN (SELECT id_artist FROM album_kind WHERE dt_asked > :since)
            ORDER BY id_artist
        """
        return self.db.read_sql(sql, since=since)["id_artist"].to_list()

    def _read(self, by_artist: dict) -> dict:
        return {id_artist: kinds_of(rows) for id_artist, rows in by_artist.items()}

    def _store(self, artists: list, found: dict) -> None:
        now = dt.datetime.now()
        rows = [
            {"id_artist": id_artist, "dt_asked": now, "id_master": id_master, "kind": kind}
            for id_artist in artists
            # Without an album the row only says that the artist was asked for
            for id_master, kind in (found.get(id_artist) or {None: None}).items()
        ]
        schema = {"id_artist": pl.Int64, "dt_asked": pl.Datetime, "id_master": pl.Int64, "kind": pl.String}
        self.db.replace_rows(pl.DataFrame(rows, schema=schema), "album_kind", "id_artist", artists)


def kinds_of(rows: list) -> dict:
    """What kind each album is, by what Wikidata says of it.

    Args:
        rows (list): What it says, each with the number of a `master` at Discogs and a `kind`.

    Returns:
        dict: By the number of the master: `studio`, one of `OTHERS`, or `other`.
    """
    said = {}
    for row in rows:
        if id_master := number_of(row["master"]):
            said.setdefault(id_master, set()).add(row["kind"].rpartition("/")[2])
    return {id_master: kind_of(kinds) for id_master, kinds in said.items()}


def kind_of(kinds: set) -> str:
    """The one kind of an album, `studio`, one of `OTHERS` or `other`, by the numbers of all that Wikidata calls it."""
    return next((name for kind, name in OTHERS.items() if kind in kinds), "studio" if kinds & STUDIO else "other")


def number_of(text: str) -> int | None:
    """A number at Discogs. People fill them in at Wikidata, and now and then it is a text: that gives None."""
    return int(text) if text.isascii() and text.isdecimal() and len(text) < 16 else None
