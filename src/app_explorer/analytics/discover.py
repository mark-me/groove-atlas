"""The queries behind the page with what is missing from the collection, over all its artists."""

from app_explorer.hidden import load_hidden
from app_explorer.missing import SQL_ALBUM, SQL_OWNED, add_addresses, add_wanted, sql_missing, sql_wanted, with_details
from db_operations import DBStorage

from .keep import keep
from .paging import QTY_PER_STEP
from .people import People
from .radar import QTY_PHONE, radar

QTY_PER_ARTIST = 3
# How many are in the radar and in the stack
QTY_BEST = 200

# A part of a query: the genres of the records in the collection by each artist
SQL_BY_ARTIST = """
    by_artist AS (
        SELECT DISTINCT ra.id_artist, rg.name_genre FROM release_artists ra
        INNER JOIN collection_items ci ON ci.id_release = ra.id_release
        INNER JOIN release_genres rg ON rg.id_release = ra.id_release
    )
"""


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
        """The genres to choose from: those with something that is missing.

        Returns:
            list: Their names, by name.
        """
        sql = f"""
            {sql_missing(self)}, {self._sql_genres()}, {SQL_BY_ARTIST}
            SELECT DISTINCT name_genre FROM (
                SELECT g.name_genre FROM of_album g INNER JOIN missing m ON m.type = g.type AND m.id = g.id
                UNION ALL
                SELECT b.name_genre FROM by_artist b
                INNER JOIN missing m ON m.id_artist = b.id_artist
                WHERE (m.type, m.id) NOT IN (SELECT (type, id) FROM of_album)
            ) WHERE name_genre IS NOT NULL ORDER BY name_genre
        """
        return self.read_sql(sql)["name_genre"].to_list()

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
        is_wanted: bool | None = None,
        shown: int = QTY_PER_STEP,
    ) -> dict:
        """What is missing, those that most people at Discogs have first.

        Args:
            decade (int | None): The first year of the decade it came out in. None for any year,
                also an unknown one.
            genre (str | None): A genre of the album. When that is not known, one of the records in the
                collection by its artist counts.
            limit_artist (bool): Whether to give only the best known few of each artist.
            is_wanted (bool | None): Only what is on the wantlist, or only what is not. None for both.
            shown (int): How many to show as covers. Rounded up to a whole number of steps, one at least.

        Returns:
            dict: What is `shown`, each release once with all its `artists` in the collection, how many
                to show next (`more`, None when all are), and how many there are (`qty`).
                `qty_by_artist` is of how many the genre is that of the artist. `best` has the first of
                them for the radar and the stack, with what `_add_reasons` adds.
        """
        chosen = f"""
            {sql_missing(self)}, {self._sql_genres()}, {sql_wanted(self)}, {SQL_BY_ARTIST},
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
                        OR id_artist IN (SELECT id_artist FROM by_artist WHERE name_genre = :genre) AND NOT EXISTS (SELECT 1 FROM of_album g WHERE g.type = m.type AND g.id = m.id)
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
        steps = min(max(1, -(-shown // QTY_PER_STEP)), max(1, -(-qty // QTY_PER_STEP)))
        shown = steps * QTY_PER_STEP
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
            LIMIT {max(QTY_BEST, shown)}
        """
        releases = self.read_sql(sql, **choice).to_dicts()
        add_addresses(releases, with_details(self))
        add_wanted(releases, self)
        best = releases[:QTY_BEST]
        self._add_reasons(best)
        return {
            "shown": releases[:shown],
            "more": shown + QTY_PER_STEP if qty > shown else None,
            "best": best,
            "qty": qty,
            "qty_by_artist": qty_by_artist,
        }

    def _add_reasons(self, releases: list) -> None:
        """Adds why a release would suit the owner, as far as the collection says so.

        Args:
            releases (list): The releases. Each gets its place among them (`place`, from 1), the `artist`
                of it with the most records in the collection and how many that are (`qty_records`), the
                `people` on it who are also on records by others, as `People.on_albums` gives them, and
                its large cover as `url_cover`. Without details `people` is empty: who is on it is not
                known then.
        """
        sql = f"""
            SELECT ra.id_artist, COUNT(DISTINCT album.id_album) FROM release_artists ra
            INNER JOIN {SQL_ALBUM} album ON album.id_release = ra.id_release GROUP BY ra.id_artist
        """
        qty_records = dict(self.read_sql(sql).iter_rows())
        with_page = [release for release in releases if release["album"]]
        covers = self._covers() if with_page else {}
        people = People(file_db=self.file_db).on_albums(
            {(release["type"], release["id"]): [by["id_artist"] for by in release["artists"]] for release in with_page}
        )
        for place, release in enumerate(releases, start=1):
            key = release["type"], release["id"]
            release["place"] = place
            release["artist"] = max(release["artists"], key=lambda by: qty_records[by["id_artist"]])
            release["qty_records"] = qty_records[release["artist"]["id_artist"]]
            release["people"] = people.get(key, [])
            release["url_cover"] = covers.get(key) or release["url_thumb"]

    def _covers(self) -> dict:
        """The large covers of the albums with details, which the first loads with details did not keep."""
        if not self.column_exists("album", "url_cover"):
            return {}
        sql = "SELECT type, id_album, url_cover FROM album WHERE url_cover <> ''"
        return {(type_, id_): url for type_, id_, url in self.read_sql(sql).iter_rows()}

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


def what_is_missing(file_db: str, **choice) -> dict:
    """What is missing, as `Discover.missing` gives it, kept as long as nothing changes.

    Args:
        file_db (str): The database.
        **choice: What `Discover.missing` takes. What is None is as if it is not asked for.
    """
    asked = {name: value for name, value in choice.items() if value is not None}
    return keep("missed", file_db, lambda: Discover(file_db=file_db).missing(**asked), *sorted(asked.items()))


def look_for(
    file_db: str, genre: str | None = None, decade: int | None = None, wantlist: str | None = None,
    has_all: bool = False, qty: int = QTY_PER_STEP,
) -> dict:
    """Finds what **Discover** shows for a choice.

    Args:
        file_db (str): The database.
        genre (str | None): The genre, None for each.
        decade (int | None): The first year of the decade, None for any year.
        wantlist (str | None): `only` or `without` what is on the wantlist. Anything else is both, and
            so is a choice without a wantlist.
        has_all (bool): Whether there can be more than the best known few of an artist.
        qty (int): How many covers to show. Rounded up to a whole number of steps.

    Returns:
        dict: The choice as it belongs in an address (`chosen`), what is missing for it (`found`), as
            `Discover.missing` gives it, and what there is to choose from (`choices`): the `genres`,
            the `decades` and the `wantlist`, and whether the page `has_numbers`.
    """
    db_discover = Discover(file_db=file_db)
    choices = keep("choices", file_db, lambda: {
        "genres": db_discover.genres(),
        "decades": db_discover.decades(),
        "wantlist": db_discover.wantlist(),
        "has_numbers": db_discover.has_numbers(),
    })
    chosen = {
        "genre": genre or None,
        "decade": decade,
        "wantlist": wantlist if choices["wantlist"] and wantlist in ("only", "without") else None,
        "all": 1 if has_all else None,
    }
    found = what_is_missing(
        file_db,
        decade=decade,
        genre=chosen["genre"],
        limit_artist=False if has_all else None,
        is_wanted={"only": True, "without": False}.get(chosen["wantlist"]),
        # The first step is what the album of today asks for too
        shown=qty if qty > QTY_PER_STEP else None,
    )
    return {"chosen": chosen, "choices": choices, "found": found}


def radars(file_db: str, asked: dict) -> dict:
    """The radar of a choice, for a `wide` screen and for a `phone`.

    Args:
        file_db (str): The database.
        asked (dict): What `look_for` gave.
    """
    best = asked["found"]["best"]
    return keep(
        "radars", file_db, lambda: {"wide": radar(best), "phone": radar(best[:QTY_PHONE])}, *asked["chosen"].items()
    )
