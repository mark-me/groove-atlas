"""A record that may be forgotten: long on the shelf, and with little in the collection that leads to it.

The app does not know what the owner plays, so it is a guess, and the page asks.
"""

import datetime as dt
import random
from collections import Counter

from db_operations import DBStorage

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.missing import SQL_PRESSINGS

from .keep import keep

# In the collection for so many years at least
YEARS = 3
# A style on so many albums at most is rare
RARE = 2
# So many reasons it takes. When fewer records than `ENOUGH` have those, one will do
REASONS, ENOUGH = 2, 7


def forgotten(file_db: str, records: dict, day: dt.date, shown: int | None, not_this: int | None = None) -> dict | None:
    """The record that may be forgotten of a day.

    Args:
        file_db (str): The database.
        records (dict): The collection, as `Tuner.records` gives it.
        day (dt.date): The day.
        shown (int | None): The record that the first page has already, which it is never.
        not_this (int | None): The record to give another than, at random, as long as there is one.

    Returns:
        dict | None: The record, with `since` when it is there, its `reasons`: whether it is the `only`
            one by its artists, an `outsider`, and the rare `style` it has; and whether it `has_another`.
            None when there is no such record.
    """
    all_ = keep("forgotten", file_db, lambda: Forgotten(file_db).all(records, day), day)
    ids = sorted(id_ for id_ in all_ if id_ != shown)
    if not ids:
        return None
    if not_this is None:
        id_release = random.Random(f"forgotten {day}").choice(ids)
    else:
        id_release = random.choice([id_ for id_ in ids if id_ != not_this] or ids)
    return records[id_release] | all_[id_release] | {"has_another": len(ids) > 1}


class Forgotten(DBStorage):
    """Finds the records that may be forgotten."""

    def all(self, records: dict, day: dt.date) -> dict:
        """The records that may be forgotten.

        Args:
            records (dict): The collection, as `Tuner.records` gives it.
            day (dt.date): The day, for how long they are there.

        Returns:
            dict: By the id of the record `since` when it is there and its `reasons`, by `forgotten`.
        """
        found = {}
        only, outsiders = self._only(), self._outsiders()
        having = Counter(style for record in records.values() for style in record["styles"])
        for id_release, since in self._since().items():
            if id_release not in records or _years(since, day) < YEARS:
                continue
            rare = [style for style in records[id_release]["styles"] if having[style] <= RARE]
            reasons = {
                "only": id_release in only,
                "outsider": id_release in outsiders,
                "style": min(rare, key=lambda style: (having[style], style), default=None),
            }
            found[id_release] = {"since": since, "reasons": {name: why for name, why in reasons.items() if why}}
        many = {id_: one for id_, one in found.items() if len(one["reasons"]) >= REASONS}
        return many if len(many) >= ENOUGH else {id_: one for id_, one in found.items() if one["reasons"]}

    def _since(self) -> dict:
        """The day the first copy of each album was added, by its record."""
        sql = f"""
            SELECT pressing.id_first, MIN(TRY_CAST(LEFT(ci.date_added, 10) AS DATE)) AS since
            FROM {SQL_PRESSINGS} pressing INNER JOIN collection_items ci ON ci.id_release = pressing.id_release
            GROUP BY pressing.id_first HAVING since IS NOT NULL
        """
        return dict(self.read_sql(sql).iter_rows())

    def _only(self) -> set:
        """The records without another by any of their artists, also not by a group named after one of them."""
        albums = Albums(file_db=self.file_db)
        leaders = albums.leaders()
        qty = Counter(artist for by in leaders.values() for artist in by)
        return {albums.first[album] for album, by in leaders.items() if by and all(qty[artist] == 1 for artist in by)}

    def _outsiders(self) -> set:
        """The outsiders of the universe. None before a load has divided the albums."""
        if not self.table_exists("album_place"):
            return set()
        sql = f"""
            SELECT DISTINCT pressing.id_first FROM {SQL_PRESSINGS} pressing
            INNER JOIN album_place place ON place.id_album = pressing.id_album WHERE place.is_outsider
        """
        return {id_ for (id_,) in self.read_sql(sql).iter_rows()}


def _years(since: dt.date, day: dt.date) -> int:
    """How many whole years there are between two days."""
    return day.year - since.year - ((day.month, day.day) < (since.month, since.day))
