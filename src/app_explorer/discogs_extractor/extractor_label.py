"""Asks Wikidata what a label released, for the labels that the owner has turned on."""

import datetime as dt
import re

import polars as pl

from app_explorer.label_choice import LabelsError, chosen_labels
from log_config import logging

from .extractor_kinds import kind_of, number_of
from .extractor_wikidata import ETLWikidata

logger = logging.getLogger(__name__)

# By its number at Discogs (P1955): what is on the label (P264) that has the number of a master there (P1954), in
# how many languages of Wikipedia it has an article, what it is (P31, P7937), from when (P577) and by whom (P175).
# A row has one of the last three, as all of them together would be many times as many rows
QUERY = """
SELECT DISTINCT ?discogs ?master ?work ?workLabel ?articles ?kind ?date ?by ?byLabel ?number WHERE {
  VALUES ?discogs { %s }
  ?label wdt:P1955 ?discogs.
  ?work wdt:P264 ?label; wdt:P1954 ?master; wikibase:sitelinks ?articles.
  { ?work wdt:P31 ?kind. } UNION { ?work wdt:P7937 ?kind. } UNION { ?work wdt:P577 ?date. }
  UNION { ?work wdt:P175 ?by. OPTIONAL { ?by wdt:P1953 ?number. } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul,de,fr,es,nl,it,pt,sv,ja". }
}
"""
SCHEMA = {
    "id_label": pl.Int64, "dt_asked": pl.Datetime, "id_master": pl.Int64, "title": pl.String, "year": pl.Int64,
    "qty_articles": pl.Int64, "id_artist": pl.Int64, "name_artist": pl.String,
}  # fmt: skip


class ETLLabels(ETLWikidata):
    """Fetches the studio albums of the labels in labels.yml, and removes those of the other labels."""

    TABLE = "label_album"
    QUERY = QUERY
    # A large label has thousands of rows by itself
    AT_ONCE = 1
    ABOUT = "what your labels released"

    def process(self) -> bool:
        """Asks for the labels without an answer, and for those whose answer is old.

        Returns:
            bool: Whether Wikidata answered everything. Also when labels.yml cannot be used: then what
                was there stays.
        """
        try:
            self._labels = chosen_labels(self.file_db)
        except LabelsError as e:
            logger.error(f"No label is asked for, as labels.yml cannot be used: {e}")
            return True
        self.db.execute_sql(f"DELETE FROM label_album WHERE id_label NOT IN ({', '.join(map(str, self._labels)) or 0})")
        return super().process()

    def _to_ask(self, since: dt.datetime) -> list:
        sql = "SELECT DISTINCT id_label FROM label_album WHERE dt_asked > :since"
        known = set(self.db.read_sql(sql, since=since)["id_label"])
        return [id_label for id_label in self._labels if id_label not in known]

    def _read(self, by_id: dict) -> dict:
        return {id_label: albums_of(rows) for id_label, rows in by_id.items()}

    def _store(self, ids: list, found: dict) -> None:
        now = dt.datetime.now()
        # Without an album the row only says that the label was asked for
        rows = [{"id_label": id_, "dt_asked": now} | album for id_ in ids for album in found.get(id_) or [{}]]
        self.db.replace_rows(pl.DataFrame(rows, schema=SCHEMA), "label_album", "id_label", ids)


def albums_of(rows: list) -> list:
    """The studio albums in what Wikidata says of a label.

    Args:
        rows (list): What it says, as `QUERY` asks for it.

    Returns:
        list: A row for each artist of each album, as in the table `label_album`. The artist is None when
            Wikidata does not say who it is by, and the id alone when they have no number at Discogs.
    """
    albums = {}
    for row in rows:
        id_master = number_of(row["master"])
        if not id_master:
            continue
        # Two works can have the same number, such as an album and its new edition
        album = albums.setdefault(id_master, {"kinds": set(), "titles": {}, "years": set(), "by": {}})
        album["titles"][_name(row, "work")] = int(row["articles"])
        if "kind" in row:
            album["kinds"].add(row["kind"].rpartition("/")[2])
        # A date that is not known is an address
        if year := re.match(r"(\d{4})-", row.get("date", "")):
            album["years"].add(int(year[1]))
        if name := _name(row, "by"):
            album["by"][name] = number_of(row.get("number", "")) or album["by"].get(name)
    found = []
    for id_master, album in albums.items():
        titles = {title: articles for title, articles in album["titles"].items() if title}
        if kind_of(album["kinds"]) != "studio" or not titles:
            continue
        title = max(titles, key=lambda one: (titles[one], one))
        about = {"id_master": id_master, "title": title, "year": min(album["years"], default=None), "qty_articles": titles[title]}
        found += [about | {"id_artist": id_, "name_artist": name} for name, id_ in album["by"].items() or [(None, None)]]
    return found


def _name(row: dict, of: str) -> str | None:
    """The name of something. Without one in these languages Wikidata gives its number, and that is none."""
    name = row.get(f"{of}Label", "")
    return None if not name or re.fullmatch(r"Q\d+", name) or "/.well-known/genid/" in row.get(of, "") else name
