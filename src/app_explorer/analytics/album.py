"""The queries behind the page of an album that is missing."""

from app_explorer.missing import SQL_OWNED, add_addresses, sql_missing, with_details
from db_operations import DBStorage


class Album(DBStorage):
    """What a load has stored of an album that is not in the collection."""

    def __init__(self, type_album: str, id_album: int, file_db: str) -> None:
        """Initializes Album.

        Args:
            type_album (str): `master`, or `release` for what came out in one version only.
            id_album (int): Its id at Discogs, among those of that type.
            file_db (str): Path to the database file.
        """
        super().__init__(file_db)
        self.key = {"type": type_album, "id": id_album}

    def owned(self) -> int | None:
        """The record in the collection that is a version of it, None without one."""
        sql = f"WITH {SQL_OWNED} SELECT MIN(id_release_owned) FROM owned_once WHERE type = :type AND id = :id"
        return self.read_sql(sql, **self.key).item()

    def url_discogs(self) -> str | None:
        """Its address at Discogs, None when it is not in the list of any artist."""
        sql = "SELECT type, id_master FROM artist_masters WHERE type = :type AND id_master = :id LIMIT 1"
        rows = self.read_sql(sql, **self.key).to_dicts()
        # From what the list says, and not from what someone put in the address of the page
        add_addresses(rows, set(), name_id="id_master")
        return rows[0]["url_discogs"] if rows else None

    def data(self) -> dict | None:
        """What is known of it.

        Returns:
            dict | None: The `title`, `year`, `url_cover`, `name_format` and `qty_has`, the `artists`
                of the collection it is by, its `genres` and `styles`, each with a `name` and whether
                the collection has it (`is_owned`), and its `tracks`, `credits` and `videos`. None
                when it is not missing, or without details.
        """
        if (self.key["type"], self.key["id"]) not in with_details(self):
            return None
        sql = f"""
            {sql_missing(self)}
            SELECT MAX(title) AS title, MIN(year) AS year, MAX(NULLIF(url_thumb, '')) AS url_cover,
                MAX(name_format) AS name_format, MAX(qty_has) AS qty_has,
                LIST({{'id_artist': id_artist, 'name_artist': name_artist}} ORDER BY name_artist, id_artist) AS artists
            FROM missing WHERE type = :type AND id = :id GROUP BY type, id
        """
        found = self.read_sql(sql, **self.key).to_dicts()
        if not found:
            return None
        return found[0] | {
            "url_cover": self._cover() or found[0]["url_cover"],
            "genres": self._labels("genre"),
            "styles": self._labels("style"),
            "tracks": self._rows("album_tracks", "position, title, duration"),
            "credits": self._rows("album_track_artists", "id_artist, name_artist, role"),
            "videos": self._rows("album_videos", "url_video, title"),
        }

    def _cover(self) -> str | None:
        """The large cover, which the first loads with details did not keep."""
        if not self.column_exists("album", "url_cover"):
            return None
        sql = "SELECT MAX(url_cover) FROM album WHERE type = :type AND id_album = :id"
        return self.read_sql(sql, **self.key).item()

    def _labels(self, kind: str) -> list:
        """Its genres or styles, in the order of Discogs."""
        sql = f"""
            SELECT name_{kind} AS name, name_{kind} IN (
                SELECT r.name_{kind} FROM release_{kind}s r
                INNER JOIN collection_items ci ON ci.id_release = r.id_release
            ) AS is_owned
            FROM album_{kind}s WHERE type = :type AND id_album = :id ORDER BY rowid
        """
        return self.read_sql(sql, **self.key).to_dicts()

    def _rows(self, name_table: str, columns: str) -> list:
        """What a table with details has of it, in the order of Discogs."""
        sql = f"SELECT {columns} FROM {name_table} WHERE type = :type AND id_album = :id ORDER BY rowid"
        return self.read_sql(sql, **self.key).to_dicts()
