"""The queries behind the pages of artists."""

import datetime as dt

import polars as pl

from app_explorer.hidden import hidden_keys
from app_explorer.missing import SQL_OWNED, SQL_PRESSINGS, add_addresses, add_wanted, with_details
from db_operations import DBStorage

from .profile import artist_ids, to_html

# One picture per artist: the primary one, or another when Discogs has no primary one
SQL_PICTURE = """(
    SELECT id_artist, url_image, url_image_150, width_image FROM artist_images
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY id_artist ORDER BY type = 'primary' DESC, url_image
    ) = 1
)"""

# Who is or was in which group. Discogs says it with the group, with the member, or with both
SQL_MEMBERS = """(
    SELECT id_artist AS id_group, id_member FROM artist_members
    UNION SELECT id_group, id_artist FROM artist_groups
)"""

# The year of the music on each record of the collection: that of the first pressing, which the lists
# of the artists have, or else of this one. NULL when neither is known.
# `is_of_music` says which of the two it is. `year_pressing` is that of this one, NULL when not known.
SQL_YEAR = """(
    SELECT ci.id_release,
        COALESCE(MIN(NULLIF(am.year, 0)), MAX(NULLIF(ci.year_released, 0))) AS year,
        MIN(NULLIF(am.year, 0)) IS NOT NULL AS is_of_music,
        MAX(NULLIF(ci.year_released, 0)) AS year_pressing
    FROM collection_items ci
    LEFT JOIN release r ON r.id_release = ci.id_release
    LEFT JOIN artist_masters am
    ON am.type = 'master' AND am.id_master = COALESCE(NULLIF(ci.id_master, 0), r.id_master)
    GROUP BY ci.id_release
)"""

# The albums of the collection, each once however many pressings and copies of it there are. The
# release, the title and the cover are those of the pressing that was added first. `year_pressing` is
# NULL when there are several.
SQL_ALBUMS = f"""(
    SELECT pressing.id_first AS id_release, pressing.id_album,
        MAX(ci.title) FILTER (ci.id_release = pressing.id_first) AS title,
        LIST(DISTINCT ci.title) AS titles,
        COALESCE(
            MAX(NULLIF(ci.url_cover, '')) FILTER (ci.id_release = pressing.id_first), MAX(NULLIF(ci.url_cover, ''))
        ) AS url_cover,
        COALESCE(
            MAX(NULLIF(ci.url_thumbnail, '')) FILTER (ci.id_release = pressing.id_first), MAX(NULLIF(ci.url_thumbnail, ''))
        ) AS url_thumb,
        COALESCE(MIN(y.year) FILTER (y.is_of_music), MIN(y.year)) AS year,
        BOOL_OR(y.is_of_music) AS is_of_music,
        CASE WHEN COUNT(DISTINCT ci.id_release) = 1 THEN MAX(y.year_pressing) END AS year_pressing,
        COUNT(DISTINCT ci.id_release) AS qty_pressings,
        COUNT(DISTINCT ci.id_instance) AS qty_copies
    FROM collection_items ci
    INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ci.id_release
    INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
    GROUP BY pressing.id_first, pressing.id_album
)"""


class Artists(DBStorage):
    """Provides methods for accessing and analyzing artist data.

    This class interacts with the database to retrieve and process artist information,
    including details like names, images, collection items, related artists, and similarity metrics.
    """
    def __init__(self, file_db, schema="main"):
        """Initializes the Artists class with database connection details.

        Args:
            file_db: Path to the database file.
            schema (str, optional): The database schema to use. Defaults to "main".
        """
        super().__init__(file_db, schema)
        self.sql_all = f"""
            SELECT
                a.id_artist,
                a.name_artist,
                a.profile,
                img.url_image,
                img.url_image_150,
                img.width_image,
                COUNT(DISTINCT pressing.id_album) AS qty_collection_items
            FROM collection.main.artist a
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            LEFT JOIN collection.main.release_artists ra
            ON ra.id_artist = a.id_artist
            INNER JOIN {SQL_PRESSINGS} pressing
            ON pressing.id_release = ra.id_release
            GROUP BY
                a.id_artist,
                a.name_artist,
                a.profile,
                img.url_image,
                img.url_image_150,
                img.width_image
        """

    def not_in_collection(self, id_artist: int) -> dict:
        """What the artist made that is not in the collection.

        Records the artist only appears on, and unofficial ones, are left out.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            dict: The `missing` ones, those that most people at Discogs have first, how many
                there are `in_collection`, and `all` of them together. What the owner has hidden is
                in none of them: `qty_hidden` is how many those are.
        """
        found = [row for row in self._discography(id_artist) if row["is_own"]]
        rows = [row for row in found if not row["is_hidden"]]
        missing = [row for row in rows if row["id_release_owned"] is None]
        return {"missing": missing, "in_collection": len(rows) - len(missing), "all": rows, "qty_hidden": len(found) - len(rows)}

    def records(self, id_artist: int) -> list:
        """The albums in the collection by the artist, each once.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            list: Each with an `id_release`, `id_master`, `title`, `url_cover`, the `year` of the
                music, `qty_pressings` and `qty_copies`. What is not known is None.
        """
        sql = f"""
            SELECT album.id_release, album.title, COALESCE(album.url_cover, album.url_thumb) AS url_cover,
                CASE WHEN album.id_album > 0 THEN album.id_album END AS id_master, album.year,
                album.qty_pressings, album.qty_copies
            FROM {SQL_ALBUMS} album
            WHERE album.id_album IN (
                SELECT pressing.id_album FROM {SQL_PRESSINGS} pressing
                INNER JOIN release_artists ra ON ra.id_release = pressing.id_release WHERE ra.id_artist = :id_artist
            )
            ORDER BY album.id_release
        """
        return self.read_sql(sql, id_artist=id_artist).to_dicts()

    def releases_loaded(self, id_artist: int) -> dt.datetime | None:
        """From when the list of what an artist released is.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            dt.datetime | None: When it was loaded, or None when there is nothing in it.
        """
        sql = "SELECT MAX(dt_loaded) FROM artist_masters WHERE id_artist = :id_artist"
        return self.read_sql(sql, id_artist=id_artist).item()

    def appears_on(self, id_artist: int) -> list:
        """The releases of others that the artist is on, as a guest or on a compilation.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            list: The releases, those that most people at Discogs have first, without what the owner
                has hidden. The ones in the collection have the id of the record there in
                `id_release_owned`.
        """
        return [row for row in self._discography(id_artist) if not row["is_own"] and not row["is_hidden"]]

    def _discography(self, id_artist: int) -> list:
        """The releases an artist made or appears on, and which of them are in the collection.

        A master stands for all versions of an album: having one version is having the album. What
        came out in one version only has no master, and is listed as the release itself.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            list: Each release once, those that most people at Discogs have first. `is_own` is for
                those under the name of the artist, `id_release_owned` for those in the collection,
                and `is_hidden` for those that are not, and that the owner has hidden.
        """
        sql = f"""
            WITH {SQL_OWNED}
            SELECT am.*, am.role = 'Main' AS is_own, o.id_release_owned
            FROM artist_masters am
            LEFT JOIN owned_once o ON o.type = am.type AND o.id = am.id_master
            WHERE am.id_artist = :id_artist
                AND am.role IN ('Main', 'Appearance', 'TrackAppearance')
        """
        # Discogs lists a release once for each role: one of the artist's own is not a guest role
        rows = (
            self.read_sql(sql, id_artist=id_artist)
            .sort("is_own", descending=True)
            .unique(["type", "id_master"], keep="first", maintain_order=True)
            .to_dicts()
        )
        add_addresses(rows, with_details(self), name_id="id_master")
        add_wanted(rows, self, name_id="id_master")
        hidden = hidden_keys(self.file_db)
        for row in rows:
            row["is_hidden"] = row["id_release_owned"] is None and (row["type"], row["id_master"]) in hidden
        rows.sort(
            key=lambda row: (
                # A database from before the numbers were kept has no such column
                -(row.get("qty_has") or 0),
                row["type"] != "master",
                row["year"] or 9999,
                row["title"] or "",
                row["id_master"],
            )
        )
        return rows

    def has_connections(self, id_artist: int) -> bool:
        """Whether something ties the artist to another one in the network.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            bool: False too when the database is from before there was a network.
        """
        if not self.table_exists("artist_edge"):
            return False
        sql = """
            SELECT 1 FROM artist_edge
            WHERE id_artist_from = :id_artist OR id_artist_to = :id_artist LIMIT 1
        """
        return not self.read_sql(sql, id_artist=id_artist).is_empty()

    def artist(self, id_artist: int) -> dict | None:
        """Retrieves a specific artist by ID.

        This method retrieves a single artist from the database based on their ID.
        It includes nested information like formats, genres, styles, URLs,
        and similar artists based on shared genres and styles.

        Args:
            id_artist (int): The ID of the artist to retrieve.

        Returns:
            dict | None: A dictionary containing information about the artist, or None when the
                collection has nothing by them.
        """
        df = self.read_sql(sql=self.sql_all)
        lst_artists = df.filter(pl.col("id_artist") == id_artist).to_dicts()
        if not lst_artists:
            return None
        lst_artists = self._add_nested_information(lst_artists=lst_artists)
        lst_artists = lst_artists[0]
        lst_artists["profile"] = self._readable(lst_artists["profile"])
        lst_artists["labels"] = self._labels(lst_artists)
        # Add urls
        sql_urls = f"SELECT url FROM artist_urls WHERE id_artist={id_artist}"
        lst_urls = self.read_sql(sql=sql_urls).to_dicts()
        lst_artists.update({"urls": lst_urls})
        # Add similar artists based on genre and style
        lst_artists_similar = self.similar_genre_style(id_artist=id_artist)
        lst_artists.update({"artists_similar": lst_artists_similar})
        return lst_artists

    def _readable(self, profile: str | None) -> str:
        """The profile without the codes of Discogs, as HTML.

        Args:
            profile (str | None): The text as Discogs has it.
        """
        ids = artist_ids(profile)
        names = {}
        if ids:
            sql = f"""
                SELECT id, MIN(name) FROM (
                    SELECT id_artist AS id, name_artist AS name FROM artist
                    UNION SELECT id_member, name_member FROM artist_members
                    UNION SELECT id_group, name_group FROM artist_groups
                    UNION SELECT id_alias, name_alias FROM artist_aliases
                    UNION SELECT id_artist, name_artist FROM release_credits
                )
                WHERE id IN ({", ".join(map(str, ids))}) GROUP BY id
            """
            names = dict(self.read_sql(sql).iter_rows())
        return to_html(profile, names)

    @staticmethod
    def _labels(artist: dict) -> list:
        """The genres and then the styles, each with those of the most records first.

        Args:
            artist (dict): The artist, with what `_add_nested_information` adds.

        Returns:
            list: Each with a `name`, and whether it `is_genre`.
        """
        kinds = (("genres_collection", "name_genre"), ("styles_collection", "name_style"))
        return [
            {"name": label[name], "is_genre": name == "name_genre"}
            for key, name in kinds
            for label in sorted(
                artist.get(key, []), key=lambda label: (-label["qty_collection_items"], label[name])
            )
        ]

    def search(self, text_search: str) -> list:
        """Gives the artists with this text in their name.

        Args:
            text_search (str): The text.

        Returns:
            list: The artists.
        """
        sql_search = f"""
            SELECT
                a.id_artist,
                a.name_artist,
                a.profile,
                img.url_image,
                img.url_image_150,
                img.width_image,
                COUNT(DISTINCT pressing.id_album) AS qty_collection_items
            FROM collection.main.artist a
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            LEFT JOIN collection.main.release_artists ra
            ON ra.id_artist = a.id_artist
            INNER JOIN {SQL_PRESSINGS} pressing
            ON pressing.id_release = ra.id_release
            WHERE contains(LOWER(a.name_artist), LOWER(:text_search))
            GROUP BY
                a.id_artist,
                a.name_artist,
                a.profile,
                img.url_image,
                img.url_image_150,
                img.width_image
            ORDER BY
                LTRIM(
                    LTRIM(
                        LTRIM(
                        UPPER(a.name_artist),
                        '.'),
                        ''''
                        ), '"'
                        )
        """
        lst_artists = self.read_sql(sql=sql_search, text_search=text_search).to_dicts()
        lst_artists = self._add_nested_information(lst_artists=lst_artists)
        return lst_artists

    def similar_genre_style(self, id_artist: int) -> list:
        """Gives the artists that share the most genres and styles with this one.

        Many are equally alike. Who goes first is then settled down to the id, and how alike they are is
        a decimal, as the average of floats depends on the order they are added in: the database gives
        rows in any order, and the same artists have to come back each time.

        Args:
            id_artist (int): The artist.

        Returns:
            list: The artists that are more alike than average, at most 25, the most alike first.
        """
        sql_similar = f"""
            WITH alike AS (
                SELECT
                    asg.id_artist_1 AS id_artist,
                    asg.qty_similar + IFNULL(ass.qty_similar, 0) AS qty_shared,
                    CAST((asg.similarity_jaccard + IFNULL(ass.similarity_jaccard, 0)) / 2 AS DECIMAL(10, 9)) AS similarity
                FROM artist_similarity_genres asg
                INNER JOIN artist_similarity_styles ass
                ON ass.id_artist = asg.id_artist
                AND ass.id_artist_1 = asg.id_artist_1
                WHERE asg.id_artist = :id_artist
            )
            SELECT
                a.id_artist,
                a.name_artist,
                img.url_image,
                img.url_image_150,
                img.width_image
            FROM alike
            INNER JOIN artist a
            ON a.id_artist = alike.id_artist
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            WHERE
                alike.similarity > (SELECT CAST(AVG(similarity) AS DECIMAL(10, 9)) FROM alike)
                AND EXISTS (
                    SELECT 1
                    FROM collection.main.release_artists ra
                    INNER JOIN collection.main.collection_items ci
                    ON ci.id_release = ra.id_release
                    WHERE ra.id_artist = alike.id_artist
                )
            ORDER BY
                alike.qty_shared DESC, alike.similarity DESC, a.qty_collection_items DESC NULLS LAST, a.name_artist, a.id_artist
            LIMIT 25
        """
        return self.read_sql(sql=sql_similar, id_artist=id_artist).to_dicts()

    def _add_nested_information(self, lst_artists: list) -> list:
        """Adds artist information with a 1 to n relationship to the artist: formats, genres and styles.

        Args:
            lst_artists (list): Artist dicts to which you want to added information

        Returns:
            list: Artist dicts with added information
        """
        if not lst_artists:
            return []
        str_artist_ids = ", ".join([str(i["id_artist"]) for i in lst_artists])
        dict_formats = self._formats(str_artist_ids=str_artist_ids)
        dict_genres = self._genres(str_artist_ids=str_artist_ids)
        dict_styles = self._styles(str_artist_ids=str_artist_ids)

        # Adding nested information
        for i, artist in enumerate(lst_artists):
            id_artist = artist["id_artist"]
            if id_artist in dict_formats:
                lst_artists[i].update({"formats_collection": dict_formats[id_artist]})
            if id_artist in dict_genres:
                lst_artists[i].update({"genres_collection": dict_genres[id_artist]})
            if id_artist in dict_styles:
                lst_artists[i].update({"styles_collection": dict_styles[id_artist]})
        return lst_artists

    def _formats(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT
                ra.id_artist,
                rf.name_format,
                COUNT(*) AS qty_collection_items
            FROM collection_items ci
            INNER JOIN release_artists ra
            ON ra.id_release = ci.id_release
            INNER JOIN release_formats rf
            ON rf.id_release = ci.id_release
            WHERE ra.id_artist IN ({str_artist_ids})
            GROUP BY
                ra.id_artist,
                rf.name_format
        """
        lst_formats = self.read_sql(sql=sql).to_dicts()
        dict_formats = self._dicts_to_dict(key_field="id_artist", lst_dicts=lst_formats)
        return dict_formats

    def _genres(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT
                ra.id_artist,
                rg.name_genre,
                COUNT(*) AS qty_collection_items
            FROM collection_items ci
            INNER JOIN release_artists ra
            ON ra.id_release = ci.id_release
            INNER JOIN release_genres rg
            ON rg.id_release = ci.id_release
            WHERE ra.id_artist IN ({str_artist_ids})
            GROUP BY
                ra.id_artist,
                rg.name_genre
        """
        lst_genres = self.read_sql(sql=sql).to_dicts()
        dict_genres = self._dicts_to_dict(key_field="id_artist", lst_dicts=lst_genres)
        return dict_genres

    def _styles(self, str_artist_ids: str) -> dict:
        # Formats
        sql = f"""
            SELECT
                ra.id_artist,
                rs.name_style,
                COUNT(*) AS qty_collection_items
            FROM collection_items ci
            INNER JOIN release_artists ra
            ON ra.id_release = ci.id_release
            INNER JOIN release_styles rs
            ON rs.id_release = ci.id_release
            WHERE ra.id_artist IN ({str_artist_ids})
            GROUP BY
                ra.id_artist,
                rs.name_style
        """
        lst_styles = self.read_sql(sql=sql).to_dicts()
        dict_styles = self._dicts_to_dict(key_field="id_artist", lst_dicts=lst_styles)
        return dict_styles
