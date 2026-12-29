"""The queries behind the page with what is missing from the collection, over all its artists."""

from app_explorer.names import VARIOUS
from db_operations import DBStorage

from .artists import SQL_OWNED
from .paging import divide

QTY_PER_ARTIST = 3
QTY_PER_PAGE = 48
# How many are in the radar above the first page
QTY_BEST = 200


class Discover(DBStorage):
    """What the artists in the collection made that is not in the collection, in one list."""

    def has_numbers(self) -> bool:
        """Whether each list of releases has how many people at Discogs have them.

        Returns:
            bool: False while there are lists from before the app kept the numbers. A load refreshes
                a part of them.
        """
        if not self.column_exists("artist_masters", "qty_has"):
            return False
        return self.read_sql(
            """
            SELECT am.id_artist FROM artist_masters am
            INNER JOIN release_artists ra ON ra.id_artist = am.id_artist
            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            GROUP BY am.id_artist HAVING COUNT(am.qty_has) = 0 LIMIT 1
            """
        ).is_empty()

    def genres(self) -> list:
        """The genres of the records in the collection.

        Returns:
            list: Their names, by name.
        """
        sql = """
            SELECT DISTINCT rg.name_genre FROM release_genres rg
            INNER JOIN collection_items ci ON ci.id_release = rg.id_release
            WHERE rg.name_genre IS NOT NULL
            ORDER BY rg.name_genre
        """
        return self.read_sql(sql)["name_genre"].to_list()

    def decades(self) -> list:
        """The decades in which something came out that is missing.

        Returns:
            list: The first year of each, the latest first.
        """
        sql = f"""
            {self._sql_missing()}
            SELECT DISTINCT year // 10 * 10 AS decade FROM missing
            WHERE year IS NOT NULL ORDER BY decade DESC
        """
        return self.read_sql(sql)["decade"].to_list()

    def missing(
        self,
        decade: int | None = None,
        genre: str | None = None,
        limit_artist: bool = True,
        page: int = 1,
    ) -> dict:
        """A page of what is missing, those that most people at Discogs have first.

        Args:
            decade (int | None): The first year of the decade it came out in. None for any year,
                also an unknown one.
            genre (str | None): A genre of the records in the collection by its artist.
            limit_artist (bool): Whether to give only the best known few of each artist.
            page (int): Which page, from 1. One past the end gives the last one.

        Returns:
            dict: The `releases`, each once with all its `artists` in the collection, the `page`
                and how many `pages` and releases (`qty`) there are. With the first page also the
                `best`, more of them for the radar.
        """
        chosen = f"""
            {self._sql_missing()},
            ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY id_artist
                    ORDER BY qty_has DESC, type, year NULLS LAST, title, id
                ) AS place
                FROM missing
                WHERE (:decade IS NULL OR year // 10 * 10 = :decade)
                    AND (:genre IS NULL OR id_artist IN (
                        SELECT ra.id_artist FROM release_artists ra
                        INNER JOIN collection_items ci ON ci.id_release = ra.id_release
                        INNER JOIN release_genres rg ON rg.id_release = ra.id_release
                        WHERE rg.name_genre = :genre
                    ))
            ),
            chosen AS (
                SELECT DISTINCT type, id FROM ranked
                WHERE NOT :limit_artist OR place <= {QTY_PER_ARTIST}
            )
        """
        choice = {"decade": decade, "genre": genre, "limit_artist": limit_artist}
        qty = self.read_sql(f"{chosen} SELECT COUNT(*) FROM chosen", **choice).item()
        page, pages = divide(qty, QTY_PER_PAGE, page)
        # From `missing`, for the artists of a release that are not of the genre, or have better known
        # releases of their own
        sql = f"""
            {chosen}
            SELECT m.type, m.id, MAX(m.title) AS title, MIN(m.year) AS year,
                MAX(m.url_thumb) AS url_thumb, MAX(m.name_format) AS name_format,
                MAX(m.qty_has) AS qty_has,
                LIST({{'id_artist': m.id_artist, 'name_artist': m.name_artist}}
                    ORDER BY m.name_artist, m.id_artist) AS artists
            FROM missing m
            INNER JOIN chosen c ON c.type = m.type AND c.id = m.id
            GROUP BY m.type, m.id
            ORDER BY MAX(m.qty_has) DESC, m.type, MIN(m.year) NULLS LAST, MAX(m.title), m.id
            LIMIT {QTY_BEST if page == 1 else QTY_PER_PAGE} OFFSET {(page - 1) * QTY_PER_PAGE}
        """
        releases = self.read_sql(sql, **choice).to_dicts()
        for release in releases:
            release["id_release_owned"] = None
            release["url_discogs"] = f"https://www.discogs.com/{release['type']}/{release['id']}"
        return {
            "releases": releases[:QTY_PER_PAGE],
            "best": releases if page == 1 else [],
            "qty": qty,
            "page": page,
            "pages": pages,
        }

    def _sql_missing(self) -> str:
        """The start of a query, with `missing`: a row per release and artist in the collection."""
        # A database from before the app kept them does not have these columns
        name_format, qty_has = (
            f"MAX(am.{column})" if self.column_exists("artist_masters", column) else "NULL"
            for column in ("name_format", "qty_has")
        )
        return f"""
            WITH {SQL_OWNED},
            missing AS (
                SELECT am.type, am.id_master AS id, am.id_artist, a.name_artist,
                    MAX(am.title) AS title, MAX(NULLIF(am.year, 0)) AS year,
                    MAX(am.url_thumb) AS url_thumb,
                    {name_format} AS name_format, COALESCE({qty_has}, 0) AS qty_has
                FROM artist_masters am
                INNER JOIN artist a ON a.id_artist = am.id_artist
                WHERE am.role = 'Main'
                    AND am.id_artist <> {VARIOUS}
                    AND am.id_artist IN (
                        SELECT ra.id_artist FROM release_artists ra
                        INNER JOIN collection_items ci ON ci.id_release = ra.id_release
                    )
                    AND NOT EXISTS (
                        SELECT 1 FROM owned_once o WHERE o.type = am.type AND o.id = am.id_master
                    )
                GROUP BY am.type, am.id_master, am.id_artist, a.name_artist
            )
        """
