"""What is special about the pressings in the collection: their colour, and what else Discogs says of them."""

from collections import defaultdict

from app_explorer.names import plain_name
from app_explorer.vinyl import KINDS, in_words, pressing
from db_operations import DBStorage

from .keep import keep

# So many records of a kind are shown at first
QTY_SHOWN = 18
# "Manufactured By" and "Made By" can be a company without a press
PRESSED_BY = "Pressed By"
# What Discogs says of a pressing that is not from the time of the music
LATER = {"Reissue", "Repress", "Unofficial Release"}


class Pressings(DBStorage):
    """Reads how each record was pressed. This is about the record itself, so two pressings of an album are two."""

    def special(self, kind: str | None = None, with_all: bool = False) -> dict:
        """The special pressings, by kind.

        Args:
            kind (str | None): The kind to show, by its name in the address. The first one for what is not there.
            with_all (bool): Whether to give all records of it, and not only the first.

        Returns:
            dict: Whether a load has looked for them (`has_looked`), the `kinds` with a record, each a `key`, a `name` and how
                many there are (`qty`), which is `chosen`, None without any, and its `records` by who they are by: each an `id_release`,
                `title`, `url_cover`, the names it is `by`, its `colour` in words, and how the record is `drawn` if it
                `is_vinyl`.
        """
        if not self._has_looked():
            return {"has_looked": False, "kinds": [], "chosen": None, "records": []}
        by_kind = self.by_kind()
        kinds = [{"key": key, "name": name, "qty": len(by_kind[key])} for key, (name, _) in KINDS.items() if by_kind[key]]
        chosen = next((one for one in kinds if one["key"] == kind), kinds[0] if kinds else None)
        records = self._records(by_kind[chosen["key"]]) if chosen else []
        return {"has_looked": True, "kinds": kinds, "chosen": chosen, "records": records if with_all else records[:QTY_SHOWN]}

    def by_kind(self) -> dict:
        """The ids of the records of each kind of `KINDS`, empty for one without any."""
        found = {key: [] for key in KINDS}
        for id_release, one in self._pressings().items():
            for key in one["kinds"]:
                found[key].append(id_release)
        return found

    def of_record(self, id_release: int, year_music: int | None) -> dict:
        """What is known of how a record was pressed.

        Args:
            id_release (int): The id of the release.
            year_music (int | None): The year of the music, to tell whether it was pressed then.

        Returns:
            dict: What is special `in_words`, None when nothing is; whether it `is_from_then`; its `colour` in words, how it
                is `drawn`, its `weight` and what else Discogs says (`others`), and the `year`, the `country` and who it was pressed
                `by`, each an `id_plant` and a `name`. What is not known is None.
        """
        known = self._pressings().get(id_release)
        found = known or pressing([])
        rows = self.read_sql("SELECT NULLIF(year, 0) AS year, NULLIF(country, '') AS country FROM release WHERE id_release = :id", id=id_release).to_dicts()
        about = rows[0] if rows else {"year": None, "country": None}
        by = []
        if self.table_exists("release_companies"):
            sql = f"SELECT id_company, MAX(name_company) AS name FROM release_companies WHERE id_release = :id AND role = '{PRESSED_BY}' GROUP BY 1 ORDER BY 2"
            by = [{"id_plant": row["id_company"], "name": plain_name(row["name"])} for row in self.read_sql(sql, id=id_release).to_dicts()]
        return about | {
            "in_words": in_words(found),
            "is_from_then": known is not None and about["year"] is not None and about["year"] == year_music and not found["terms"] & LATER,
            "colour": found["colour"],
            "drawn": found["drawn"],
            "weight": found["weight"],
            "others": found["others"],
            "by": by,
        }

    def _has_looked(self) -> bool:
        """Whether a load has stored more than the name of a format."""
        return self.column_exists("release_formats", "terms") and self.read_sql("SELECT COUNT(terms) FROM release_formats").item() > 0

    def _pressings(self) -> dict:
        """What `pressing` gives, per release of the collection."""
        return keep("pressings", self.file_db, self._read_pressings)

    def _read_pressings(self) -> dict:
        if not self._has_looked():
            return {}
        sql = """
            SELECT id_release, name_format AS name, terms, about FROM release_formats
            WHERE id_release IN (SELECT id_release FROM collection_items) ORDER BY id_release, rowid
        """
        formats = defaultdict(list)
        for row in self.read_sql(sql).to_dicts():
            formats[row["id_release"]].append(row)
        return {id_release: pressing(some) for id_release, some in formats.items()}

    def _records(self, ids: list) -> list:
        pressings = self._pressings()
        records = [
            record | {name: pressings[record["id_release"]][name] for name in ("colour", "drawn", "is_vinyl")} for record in records_of(self, ids)
        ]
        return sorted(records, key=lambda one: (not one["by"], one["by"].casefold(), one["title"].casefold(), one["id_release"]))


def records_of(db: DBStorage, ids: list) -> list:
    """What the pages show of records by themselves, each pressing apart.

    Args:
        db (DBStorage): The database to look in.
        ids (list): The ids of the releases.

    Returns:
        list: Those in the collection, each an `id_release`, `title`, `url_cover`, the names it is `by`, and the `year` of the
            pressing, None when that is not known.
    """
    if not ids:
        return []
    sql = f"""
        SELECT ci.id_release, ANY_VALUE(ci.title) AS title, ANY_VALUE(COALESCE(NULLIF(ci.url_cover, ''), ci.url_thumbnail)) AS url_cover,
            COALESCE(NULLIF(ANY_VALUE(r.year), 0), NULLIF(ANY_VALUE(ci.year_released), 0)) AS year,
            LIST(DISTINCT a.name_artist ORDER BY a.name_artist) FILTER (a.name_artist IS NOT NULL) AS artists
        FROM collection_items ci
        LEFT JOIN release r ON r.id_release = ci.id_release
        LEFT JOIN release_artists ra ON ra.id_release = ci.id_release
        LEFT JOIN artist a ON a.id_artist = ra.id_artist
        WHERE ci.id_release IN ({', '.join(map(str, ids))}) GROUP BY ci.id_release
    """
    return [row | {"by": ", ".join(plain_name(name) for name in row.pop("artists") or [])} for row in db.read_sql(sql).to_dicts()]
