"""Derives what the pages show of artists, such as their picture and who is alike."""

from db_operations import DBStorage


class DeriveArtist(DBStorage):
    """Derives and adds artist-related information to the database.

    This class handles the derivation of artist data, including adding flags for groups,
    thumbnails, collection item counts, and creating the tables with who is alike.
    """
    def __init__(self, file_db: str) -> None:
        """Initializes DeriveArtist with database information.

        This method sets up the database connection for artist data derivation.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Processes artist data derivations.

        This method executes a series of derivations, including identifying groups,
        adding thumbnails, calculating collection item counts, and creating the tables with
        who is alike.
        """
        self._add_column_is_groups()
        self._add_column_thumbnails()
        self._add_column_qty_collection_items()
        self._create_tables_genre_style_similarity()

    def _add_column_is_groups(self) -> None:
        """Adds 'is_group' column to the 'artist' table.

        This method adds a boolean column 'is_group' to the 'artist' table and
        populates it based on whether the artist is present in the 'artist_members' table,
        indicating if they are part of a group.
        """
        self.column_add(name_table="artist", name_column="is_group", type_data="INT")
        # sql = "CREATE INDEX IF NOT EXISTS idx_artist_members_id_artist ON artist_members (id_artist);"
        # self.execute_sql(sql=sql)
        sql = """
        UPDATE artist
        SET is_group = (SELECT 1 FROM artist_members WHERE id_artist = artist.id_artist LIMIT 1);
        """
        self.execute_sql(sql=sql)
        sql = """
        UPDATE artist
        SET is_group = 0
        WHERE is_group IS NULL;
        """
        self.execute_sql(sql=sql)

    def _add_column_thumbnails(self) -> None:
        """Adds 'url_thumbnail' column to the 'artist' table.

        This method adds a thumbnail URL column to the 'artist' table and populates it
        by combining thumbnail URLs from related tables like artist aliases, members, and groups.
        """
        self.column_add(name_table="artist", name_column="url_thumbnail", type_data="VARCHAR")
        self.drop_table(name_table="thumbnails")
        sql_statement = """
            CREATE TABLE thumbnails AS
            SELECT id_alias AS id_artist, url_thumbnail FROM artist_aliases
            UNION
            SELECT id_member, url_thumbnail FROM artist_members
            UNION
            SELECT id_group, url_thumbnail FROM artist_groups;
        """
        self.execute_sql(sql=sql_statement)
        sql_statement = """
            UPDATE artist
            SET url_thumbnail = ( SELECT MAX(thumbnails.url_thumbnail)
                                  FROM thumbnails
                                  WHERE thumbnails.id_artist = artist.id_artist );
        """
        self.execute_sql(sql=sql_statement)
        self.drop_table(name_table="thumbnails")

    def _add_column_qty_collection_items(self) -> None:
        """Adds 'qty_collection_items' column to the 'artist' table.

        This method adds a column 'qty_collection_items' to the 'artist' table, representing
        the number of collection items associated with each artist. It calculates this count
        based on the 'collection_items' and 'release_artists' tables.
        """
        self.column_add(name_table="artist", name_column="qty_collection_items", type_data="INT")

        self.drop_table(name_table="qty_collection_items")
        sql_statement = """
            CREATE TABLE qty_collection_items AS
                SELECT release_artists.id_artist AS id_artist, COUNT(*) AS qty_items
                FROM collection_items
                INNER JOIN release_artists
                    ON release_artists.id_release = collection_items.id_release
                GROUP BY release_artists.id_artist;
        """

        self.execute_sql(sql=sql_statement)
        sql_statement = """
            UPDATE artist
            SET qty_collection_items = (SELECT qty_items
                                        FROM qty_collection_items
                                        WHERE  qty_collection_items.id_artist = artist.id_artist);
        """
        self.execute_sql(sql=sql_statement)
        self.drop_table(name_table="qty_collection_items")

    def _create_tables_genre_style_similarity(self) -> None:
        """Creates the tables with how alike two artists are, by the genres and styles of your records.

        'artist_similarity_genres' and 'artist_similarity_styles' have every pair of artists, also those
        that share nothing. How alike they are is the Jaccard index: how many genres they share, divided
        by how many different ones they have together. Two with the same ones score 1.
        """
        for kind in ("genre", "style"):
            sql = f"""
                CREATE OR REPLACE TABLE artist_similarity_{kind}s AS
                WITH has AS (
                    SELECT DISTINCT ra.id_artist, rk.name_{kind} AS name
                    FROM collection_items ci
                    INNER JOIN release_artists ra
                    ON ra.id_release = ci.id_release
                    LEFT JOIN release_{kind}s rk
                    ON rk.id_release = ci.id_release
                ),
                counted AS (
                    SELECT id_artist, COUNT(name) AS qty
                    FROM has
                    GROUP BY id_artist
                ),
                shared AS (
                    SELECT a.id_artist, b.id_artist AS id_artist_1, COUNT(*) AS qty
                    FROM has a
                    INNER JOIN has b
                    ON b.name = a.name AND b.id_artist <> a.id_artist
                    GROUP BY a.id_artist, b.id_artist
                )
                SELECT
                    a.id_artist,
                    b.id_artist AS id_artist_1,
                    IFNULL(shared.qty, 0) AS qty_similar,
                    a.qty + b.qty - IFNULL(shared.qty, 0) AS qty_all,
                    IFNULL(qty_similar / NULLIF(qty_all, 0), 0) AS similarity_jaccard
                FROM counted a
                INNER JOIN counted b
                ON b.id_artist <> a.id_artist
                LEFT JOIN shared
                ON shared.id_artist = a.id_artist AND shared.id_artist_1 = b.id_artist
            """
            self.execute_sql(sql=sql)
