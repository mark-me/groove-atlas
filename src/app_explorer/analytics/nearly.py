"""The artists of whom only a few studio albums are missing, by what Wikidata calls a studio album."""

from app_explorer.missing import add_addresses, add_wanted, sql_missing, sql_with_albums, with_details
from db_operations import DBStorage

from .keep import keep

# So many are missing at most, while there are so many times as many
MOST_TO_GO, TIMES = 3, 2
# How many artists the page shows at first
QTY_NEARLY = 10


class Nearly(DBStorage):
    """Reads who is nearly complete."""

    def is_possible(self) -> bool:
        """Whether there is an artist with enough albums in the collection."""
        return not self.read_sql(f"WITH {sql_with_albums()} SELECT 1 FROM with_albums LIMIT 1").is_empty()

    def is_asked(self) -> bool:
        """Whether a load has asked Wikidata for albums."""
        return self.table_exists("album_kind") and self.read_sql("SELECT COUNT(*) FROM album_kind").item() > 0

    def artists(self) -> list:
        """Who is nearly complete, the fewest to go first, and of those who has the most.

        Returns:
            list: Each with `id_artist`, `name_artist`, how many there are to have (`qty_have`) and to
                miss (`qty_miss`), and their studio `albums` by year. An album in the collection has an
                `id_release`. One that is missing has None there, and what `add_addresses` and
                `add_wanted` add.
        """
        sql = f"""
            {sql_missing(self)}, {sql_with_albums()},
            studio AS (SELECT DISTINCT id_master FROM album_kind WHERE kind = 'studio'),
            both_kinds AS (
                SELECT m.id_artist, m.id, m.title, m.year, m.url_thumb, NULL AS id_release FROM missing m
                WHERE m.type = 'master'
                UNION ALL
                SELECT am.id_artist, am.id_master, MAX(am.title), MAX(NULLIF(am.year, 0)), MAX(am.url_thumb), o.id_release_owned
                FROM artist_masters am
                INNER JOIN owned_once o ON o.type = am.type AND o.id = am.id_master
                WHERE am.role = 'Main' AND am.type = 'master'
                GROUP BY am.id_artist, am.id_master, o.id_release_owned
            )
            SELECT b.*, 'master' AS type, a.name_artist, COALESCE(NULLIF(album.url_cover, ''), b.url_thumb) AS url_cover
            FROM both_kinds b
            INNER JOIN with_albums USING (id_artist)
            INNER JOIN artist a ON a.id_artist = b.id_artist
            LEFT JOIN album ON album.type = 'master' AND album.id_album = b.id
            WHERE b.id IN (SELECT id_master FROM studio)
            WINDOW one AS (PARTITION BY b.id_artist)
            QUALIFY COUNT(*) FILTER (b.id_release IS NULL) OVER one BETWEEN 1 AND {MOST_TO_GO}
                AND COUNT(b.id_release) OVER one >= {TIMES} * COUNT(*) FILTER (b.id_release IS NULL) OVER one
            ORDER BY b.year NULLS LAST, b.title, b.id
        """
        rows = self.read_sql(sql).to_dicts()
        missed = [row for row in rows if row["id_release"] is None]
        add_addresses(missed, with_details(self))
        add_wanted(missed, self)
        artists = {}
        for row in rows:
            one = {"id_artist": row["id_artist"], "name_artist": row["name_artist"], "qty_have": 0, "qty_miss": 0, "albums": []}
            one = artists.setdefault(row["id_artist"], one)
            one["qty_miss" if row["id_release"] is None else "qty_have"] += 1
            one["albums"].append(row)
        return sorted(artists.values(), key=lambda one: (one["qty_miss"], -one["qty_have"], one["name_artist"].casefold()))


def nearly_complete(file_db: str, is_on: bool) -> dict | None:
    """What **Discover** says of who is nearly complete, kept as long as nothing changes.

    Args:
        file_db (str): The database.
        is_on (bool): Whether the owner lets the app ask Wikidata.

    Returns:
        dict | None: Whether that `is_on`, whether a load `is_asked` for the albums since, and the `artists`, as
            `Nearly.artists` gives them. None when there is nothing to say: nobody is nearly complete, or
            the collection has too few albums by anyone.
    """

    def find() -> dict | None:
        nearly = Nearly(file_db=file_db)
        if not nearly.is_possible():
            return None
        is_asked = is_on and nearly.is_asked()
        artists = nearly.artists() if is_asked else []
        return {"is_on": is_on, "is_asked": is_asked, "artists": artists} if artists or not is_asked else None

    return keep("nearly", file_db, find, is_on)
