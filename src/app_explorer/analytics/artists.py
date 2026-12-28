"""The queries behind the pages of artists."""

import datetime as dt

import polars as pl

from db_operations import DBStorage

from .profile import artist_ids, to_html

# One picture per artist: the primary one, or another when Discogs has no primary one
SQL_PICTURE = """(
    SELECT id_artist, url_image, url_image_150, width_image FROM artist_images
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY id_artist ORDER BY type = 'primary' DESC, url_image
    ) = 1
)"""

# What is in the collection, for after WITH. A master stands for all versions of an album: having one
# version is having the album.
SQL_OWNED = """
    owned AS (
        SELECT 'release' AS type, id_release AS id, id_release FROM collection_items
        UNION ALL
        SELECT 'master', id_master, id_release FROM collection_items
        UNION ALL
        SELECT 'master', r.id_master, r.id_release FROM release r
        INNER JOIN collection_items ci ON ci.id_release = r.id_release
    ),
    owned_once AS (
        SELECT type, id, MIN(id_release) AS id_release_owned FROM owned GROUP BY type, id
    )
"""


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
                COUNT(DISTINCT rf.id_release) AS qty_collection_items
            FROM collection.main.artist a
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            LEFT JOIN collection.main.release_artists ra
            ON ra.id_artist = a.id_artist
            INNER JOIN collection.main.collection_items ci
            ON ci.id_release = ra.id_release
            LEFT JOIN collection.main.release_formats rf
            ON rf.id_release = ci.id_release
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
            dict: The `missing` ones, those that most people at Discogs have first, and how many
                there are `in_collection`.
        """
        rows = [row for row in self._discography(id_artist) if row["is_own"]]
        missing = [row for row in rows if row["id_release_owned"] is None]
        return {"missing": missing, "in_collection": len(rows) - len(missing)}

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
            list: The releases, those that most people at Discogs have first. The ones in the
                collection have the id of the record there in `id_release_owned`.
        """
        return [row for row in self._discography(id_artist) if not row["is_own"]]

    def _discography(self, id_artist: int) -> list:
        """The releases an artist made or appears on, and which of them are in the collection.

        A master stands for all versions of an album: having one version is having the album. What
        came out in one version only has no master, and is listed as the release itself.

        Args:
            id_artist (int): The ID of the artist.

        Returns:
            list: Each release once, those that most people at Discogs have first. `is_own` is for
                those under the name of the artist, `id_release_owned` for those in the collection.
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
        for row in rows:
            row["url_discogs"] = f"https://www.discogs.com/{row['type']}/{row['id_master']}"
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
        if not self.table_exists("artist_community"):
            return False
        sql = """
            SELECT 1 FROM artist_edge
            WHERE id_artist_from = :id_artist OR id_artist_to = :id_artist LIMIT 1
        """
        return not self.read_sql(sql, id_artist=id_artist).is_empty()

    def artist(self, id_artist: int) -> dict | None:
        """Retrieves a specific artist by ID.

        This method retrieves a single artist from the database based on their ID.
        It includes nested information like formats, genres, styles, relationships, URLs,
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

    def all(self) -> list:
        """Retrieves all artists.

        This method retrieves all artists from the database, ordered alphabetically by name,
        and includes nested information such as formats, genres, styles, and relationships.

        Returns:
            list: A list of dictionaries, each containing information about an artist.
        """
        sql = (
            self.sql_all
            + """
        ORDER BY
            LTRIM(
                LTRIM(
                    LTRIM(
                    UPPER(a.name_artist),
                    '.'),
                    ''''
                    ), '"'
                    )"""
        )
        lst_artists = self.read_sql(sql=sql).to_dicts()
        lst_artists = self._add_nested_information(lst_artists=lst_artists)
        return lst_artists

    def all_top_10(self) -> list:
        """Retrieves the top 10 artists.

        This method retrieves the first 10 artists from the database, ordered alphabetically by name,
        and includes nested information such as formats, genres, styles, and relationships.

        Returns:
            list: A list of dictionaries, each containing information about an artist.
        """
        sql = (
            self.sql_all
            + """
        ORDER BY
            LTRIM(
                LTRIM(
                    LTRIM(
                    UPPER(a.name_artist),
                    '.'),
                    ''''
                    ), '"'
                    ) LIMIT 10"""
        )
        lst_artists = self.read_sql(sql=sql).to_dicts()
        lst_artists = self._add_nested_information(lst_artists=lst_artists)
        return lst_artists

    def random(self, qty_sample: int = 20) -> list:
        """Gives artists at random.

        Args:
            qty_sample (int): The most artists to give.

        Returns:
            list: The artists.
        """
        df = self.read_sql(sql=self.sql_all)
        lst_artists = df.sample(n=min(qty_sample, df.height)).to_dicts()
        lst_artists = self._add_nested_information(lst_artists=lst_artists)
        return lst_artists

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
                COUNT(DISTINCT rf.id_release) AS qty_collection_items
            FROM collection.main.artist a
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            LEFT JOIN collection.main.release_artists ra
            ON ra.id_artist = a.id_artist
            INNER JOIN collection.main.collection_items ci
            ON ci.id_release = ra.id_release
            LEFT JOIN collection.main.release_formats rf
            ON rf.id_release = ci.id_release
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

        Args:
            id_artist (int): The artist.

        Returns:
            list: The artists that are alike.
        """
        sql_similarity_threshold = f"""
            SELECT
                AVG((asg.similarity_jaccard + IFNULL(ass.similarity_jaccard, 0)) / 2) as perc_similarity_genre_style
            FROM artist_similarity_genres asg
            INNER JOIN artist_similarity_styles ass
            ON ass.id_artist = asg.id_artist
            AND ass.id_artist_1 = asg.id_artist_1
            WHERE
                asg.id_artist={id_artist}
        """
        similarity_threshold = self.read_sql(sql=sql_similarity_threshold).item(0, 0)
        if similarity_threshold is None:  # The only artist in the collection
            return []
        sql_similarity = f"""
            SELECT
                asg.id_artist_1 as id_artist,
                a.name_artist,
                img.url_image,
                img.url_image_150,
                img.width_image,
                asg.qty_all as qty_all_genres,
                asg.similarity_jaccard as perc_similarity_genres,
                IFNULL(ass.qty_all, 0) as qty_all_styles,
                IFNULL(ass.similarity_jaccard, 0) as perc_similarity_styles,
                (IFNULL(ass.similarity_jaccard, 0) + asg.similarity_jaccard)/2 as perc_similarity
            FROM artist_similarity_genres asg
            INNER JOIN artist_similarity_styles ass
            ON ass.id_artist = asg.id_artist
            AND ass.id_artist_1 = asg.id_artist_1
            INNER JOIN artist a
            ON a.id_artist = asg.id_artist_1
            LEFT JOIN {SQL_PICTURE} img
            ON img.id_artist = a.id_artist
            WHERE
                asg.id_artist={id_artist} AND
                (IFNULL(ass.similarity_jaccard, 0) + asg.similarity_jaccard)/2 > {similarity_threshold}
                AND EXISTS (
                    SELECT 1
                    FROM collection.main.release_artists ra
                    INNER JOIN collection.main.collection_items ci
                    ON ci.id_release = ra.id_release
                    WHERE ra.id_artist = asg.id_artist_1
                )
            ORDER BY
                asg.qty_all * perc_similarity_genres + IFNULL(ass.qty_all, 0) * IFNULL(perc_similarity_styles, 0) DESC
            LIMIT 25
        """
        lst_results = self.read_sql(sql=sql_similarity).to_dicts()
        return lst_results

    def _add_nested_information(self, lst_artists: list) -> list:
        """Adds artist information with a 1 to n relationship to the artist: formats, genres, styles and artist relationships.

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
        dict_member_of_group = self._member_of_group(str_artist_ids=str_artist_ids)
        dict_group_members = self._group_members(str_artist_ids=str_artist_ids)
        dict_offshoots = self._offshoots(str_artist_ids=str_artist_ids)

        # Adding nested information
        for i, artist in enumerate(lst_artists):
            id_artist = artist["id_artist"]
            if id_artist in dict_formats:
                lst_artists[i].update({"formats_collection": dict_formats[id_artist]})
            if id_artist in dict_genres:
                lst_artists[i].update({"genres_collection": dict_genres[id_artist]})
            if id_artist in dict_styles:
                lst_artists[i].update({"styles_collection": dict_styles[id_artist]})
            if id_artist in dict_member_of_group:
                lst_artists[i].update({"member_of_group": dict_member_of_group[id_artist]})
                lst_artists[i].update({"qty_member_of_group": len(dict_member_of_group[id_artist])})
            else:
                lst_artists[i].update({"qty_member_of_group": 0})
            if id_artist in dict_group_members:
                lst_artists[i].update({"group_members": dict_group_members[id_artist]})
                lst_artists[i].update({"qty_group_members": len(dict_group_members[id_artist])})
            else:
                lst_artists[i].update({"qty_group_members": 0})
            if id_artist in dict_offshoots:
                lst_artists[i].update({"offshoots": dict_offshoots[id_artist]})
                lst_artists[i].update({"qty_offshoots": len(dict_offshoots[id_artist])})
            else:
                lst_artists[i].update({"qty_offshoots": 0})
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

    def _related(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT
                a_from.id_artist,
                a_to.id_artist AS id_artist_to,
                a_to.name_artist,
                ar.relation_type,
                ai.url_image,
                ai.url_image_150,
                ai.width_image,
            FROM artist a_from
            INNER JOIN artist_relations ar
            ON ar.id_artist_from = a_from.id_artist
            INNER JOIN artist a_to
            ON a_to.id_artist = ar.id_artist_to
            LEFT JOIN {SQL_PICTURE} ai
            ON ai.id_artist = a_to.id_artist
            WHERE ( a_from.id_artist IN ({str_artist_ids}) OR
            a_to.id_artist IN ({str_artist_ids}))
        """
        lst_relations = self.read_sql(sql=sql).to_dicts()
        dict_relations = self._dicts_to_dict(key_field="id_artist", lst_dicts=lst_relations)
        for key, artists in dict_relations.items():
            new_list = []
            for artist in artists:
                artist["id_artist"] = artist.pop("id_artist_to")
                new_list.append(artist)
            dict_relations.update({key: new_list})
        return dict_relations

    def _member_of_group(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT
                ag.id_member,
                ag.id_group AS id_artist,
                g.name_artist AS name_artist,
                ai.url_image,
                ai.url_image_150,
                ai.width_image,
            FROM group_membership ag
            INNER JOIN artist g
            ON g.id_artist = ag.id_group
            LEFT JOIN {SQL_PICTURE} ai
            ON ai.id_artist = ag.id_group
            WHERE ( ag.id_member IN ({str_artist_ids}))
        """
        lst_groups = self.read_sql(sql=sql).to_dicts()
        dict_groups = self._dicts_to_dict(key_field="id_member", lst_dicts=lst_groups)
        return dict_groups

    def _group_members(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT
                am.id_artist AS id_group,
                am.id_member AS id_artist,
                m.name_artist AS name_artist,
                ai.url_image,
                ai.url_image_150,
                ai.width_image
            FROM artist_members am
            INNER JOIN artist m
            ON m.id_artist = am.id_member
            LEFT JOIN {SQL_PICTURE} ai
            ON ai.id_artist = m.id_artist
            WHERE ( am.id_artist IN ({str_artist_ids}))
        """
        lst_members = self.read_sql(sql=sql).to_dicts()
        dict_groups = self._dicts_to_dict(key_field="id_group", lst_dicts=lst_members)
        return dict_groups

    def _offshoots(self, str_artist_ids: str) -> dict:
        sql = f"""
            SELECT DISTINCT
                am.id_artist AS id_main,
                gm.id_group AS id_artist,
                a.name_artist,
                ai.url_image,
                ai.url_image_150,
                ai.width_image,
                qty_collection_items
            FROM artist_members am
            INNER JOIN group_membership gm
            ON gm.id_member = am.id_member
            INNER JOIN artist a
            ON a.id_artist = gm.id_group
            LEFT JOIN {SQL_PICTURE} ai
            ON ai.id_artist = gm.id_group
            WHERE am.id_artist <> gm.id_group
            AND ( am.id_artist IN ({str_artist_ids}))
        """
        lst_projects = self.read_sql(sql=sql).to_dicts()
        dict_projects = self._dicts_to_dict(key_field="id_main", lst_dicts=lst_projects)
        return dict_projects
