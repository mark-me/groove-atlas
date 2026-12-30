"""The queries behind the page with what is missing from the collection, over all its artists."""

from app_explorer.hidden import load_hidden
from app_explorer.missing import SQL_OWNED, add_addresses, add_wanted, sql_missing, sql_wanted, with_details
from db_operations import DBStorage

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
        """The genres to choose from: of the records in the collection, and of the albums that are missing.

        Returns:
            list: Their names, by name.
        """
        sql = """
            SELECT DISTINCT rg.name_genre FROM release_genres rg
            INNER JOIN collection_items ci ON ci.id_release = rg.id_release
            WHERE rg.name_genre IS NOT NULL
        """
        genres = set(self.read_sql(sql)["name_genre"])
        of_albums = set(self.read_sql(f"WITH {self._sql_genres()} SELECT DISTINCT name_genre FROM of_album")["name_genre"])
        # What is missing takes a while to find, and there are few genres that no record of yours has
        if of_albums - genres:
            sql = f"""
                {sql_missing(self)}, {self._sql_genres()}
                SELECT DISTINCT g.name_genre FROM of_album g
                INNER JOIN missing m ON m.type = g.type AND m.id = g.id
            """
            genres |= set(self.read_sql(sql)["name_genre"])
        return sorted(genres)

    def decades(self) -> list:
        """The decades in which something came out that is missing.

        Returns:
            list: The first year of each, the latest first.
        """
        sql = f"""
            {sql_missing(self)}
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
        is_wanted: bool | None = None,
    ) -> dict:
        """A page of what is missing, those that most people at Discogs have first.

        Args:
            decade (int | None): The first year of the decade it came out in. None for any year,
                also an unknown one.
            genre (str | None): A genre of the album. When that is not known, one of the records in the
                collection by its artist counts.
            limit_artist (bool): Whether to give only the best known few of each artist.
            page (int): Which page, from 1. One past the end gives the last one.
            is_wanted (bool | None): Only what is on the wantlist, or only what is not. None for both.

        Returns:
            dict: The `releases`, each once with all its `artists` in the collection, the `page`
                and how many `pages` and releases (`qty`) there are. `qty_by_artist` is of how many
                the genre is that of the artist. With the first page also the `best`, more of them for
                the radar.
        """
        chosen = f"""
            {sql_missing(self)}, {self._sql_genres()}, {sql_wanted(self)},
            ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY id_artist
                    ORDER BY qty_has DESC, type, year NULLS LAST, title, id
                ) AS place
                FROM missing m
                WHERE (:decade IS NULL OR year // 10 * 10 = :decade)
                    AND (:is_wanted IS NULL OR ((type, id) IN (SELECT (type, id) FROM wanted)) = :is_wanted)
                    AND (
                        :genre IS NULL
                        OR EXISTS (
                            SELECT 1 FROM of_album g WHERE g.type = m.type AND g.id = m.id AND g.name_genre = :genre
                        )
                        OR id_artist IN (
                            SELECT ra.id_artist FROM release_artists ra
                            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
                            INNER JOIN release_genres rg ON rg.id_release = ra.id_release
                            WHERE rg.name_genre = :genre
                        ) AND NOT EXISTS (SELECT 1 FROM of_album g WHERE g.type = m.type AND g.id = m.id)
                    )
            ),
            chosen AS (
                SELECT DISTINCT type, id FROM ranked
                WHERE NOT :limit_artist OR place <= {QTY_PER_ARTIST}
            )
        """
        choice = {"decade": decade, "genre": genre, "limit_artist": limit_artist, "is_wanted": is_wanted}
        sql = f"""
            {chosen}
            SELECT COUNT(*), COUNT(*) FILTER (NOT EXISTS (
                SELECT 1 FROM of_album g WHERE g.type = c.type AND g.id = c.id
            )) FROM chosen c
        """
        qty, qty_by_artist = self.read_sql(sql, **choice).row(0)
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
        add_addresses(releases, with_details(self))
        add_wanted(releases, self)
        return {
            "releases": releases[:QTY_PER_PAGE],
            "best": releases if page == 1 else [],
            "qty": qty,
            "qty_by_artist": qty_by_artist,
            "page": page,
            "pages": pages,
        }

    def wantlist(self) -> dict | None:
        """How the wantlist and the list of what is missing fit.

        Returns:
            dict | None: How many albums are on it (`qty`), and how many of those are in none of the
                lists of the artists and not in the collection (`qty_elsewhere`). None without a
                wantlist.
        """
        if not self.table_exists("wantlist"):
            return None
        sql = f"""
            {sql_missing(self, with_hidden=True)},
            here AS (SELECT (type, id) AS album FROM missing UNION SELECT (type, id) FROM owned_once),
            wants AS (
                SELECT COALESCE(NULLIF(id_master, 0), -id_release) AS one,
                    BOOL_OR(('master', id_master) IN (FROM here) OR ('release', id_release) IN (FROM here)) AS is_here
                FROM wantlist GROUP BY 1
            )
            SELECT COUNT(*) AS qty, COUNT(*) FILTER (is_here IS NOT TRUE) AS qty_elsewhere FROM wants
        """
        found = self.read_sql(sql).to_dicts()[0]
        return found if found["qty"] else None

    def hidden(self) -> list:
        """What the owner has hidden and does not have by now, the last one first.

        Returns:
            list: As `load_hidden` gives them, with `album` and `url_discogs` for where they open.

        Raises:
            HiddenError: If the file with them cannot be used.
        """
        owned = set(self.read_sql(f"WITH {SQL_OWNED} SELECT type, id FROM owned_once").iter_rows())
        found = [dict(one) for one in reversed(load_hidden(self.file_db)) if (one["type"], one["id"]) not in owned]
        add_addresses(found, with_details(self))
        return found

    def _sql_genres(self) -> str:
        """A part of a query, with `of_album`: the genres of the albums that a load has the details of."""
        # A database from before the app kept them does not have the table
        table = "album_genres" if self.table_exists("album_genres") else "(SELECT '' AS type, 0 AS id_album, '' AS name_genre WHERE false)"
        return f"of_album AS (SELECT type, id_album AS id, name_genre FROM {table})"
