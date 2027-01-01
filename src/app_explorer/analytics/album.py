"""The queries behind the page of an album that is missing."""

from app_explorer.hidden import hidden_keys
from app_explorer.missing import SQL_OWNED, SQL_YOURS, add_addresses, add_wanted, sql_missing, with_details
from app_explorer.names import plain_name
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

    def listed(self) -> dict | None:
        """What the lists of the artists and of the labels have of it, with or without details.

        Returns:
            dict | None: The `type`, `id`, `title`, who it is `by` as text, `url_discogs`, and whether
                it is on the wantlist (`is_wanted`). None when it is in none of those lists.
        """
        sql = """
            SELECT am.type, am.id_master AS id, MAX(am.title) AS title,
                LIST(DISTINCT a.name_artist ORDER BY a.name_artist) FILTER (am.role = 'Main') AS artists,
                -- Of an album by someone else, which one of yours is on
                MIN(am.name_artist) AS name_other
            FROM artist_masters am LEFT JOIN artist a ON a.id_artist = am.id_artist
            WHERE am.type = :type AND am.id_master = :id GROUP BY am.type, am.id_master
        """
        rows = self.read_sql(sql, **self.key).to_dicts()
        of_label = self._of_label()
        if of_label and not (rows and rows[0]["artists"]):
            rows = [self.key | {"title": of_label["title"], "artists": [by["name_artist"] for by in of_label["artists"]]}]
        # From what the list says, and not from what someone put in the address of the page
        add_addresses(rows, set())
        add_wanted(rows, self)
        for row in rows:
            other = row.pop("name_other", None)
            row["by"] = ", ".join(plain_name(name) for name in row.pop("artists") or filter(None, [other]))
        return rows[0] if rows else None

    def is_hidden(self) -> bool:
        """Whether the owner chose "Not for me" for it."""
        return (self.key["type"], self.key["id"]) in hidden_keys(self.file_db)

    def data(self) -> dict | None:
        """What is known of it.

        Returns:
            dict | None: The `title`, `year`, `url_cover`, `name_format` and `qty_has`, the `artists`
                of the collection it is by, all who it is `by`, each with a `name` and whether they have a
                page (`has_page`), its `genres` and `styles`, each with a `name` and whether
                the collection has it (`is_owned`), and its `tracks`, `credits` and `videos`. None
                when it is not missing, or without details.
        """
        if (self.key["type"], self.key["id"]) not in with_details(self):
            return None
        sql = f"""
            {sql_missing(self, with_hidden=True)}
            SELECT MAX(title) AS title, MIN(year) AS year, MAX(NULLIF(url_thumb, '')) AS url_cover,
                MAX(name_format) AS name_format, MAX(qty_has) AS qty_has,
                LIST({{'id_artist': id_artist, 'name_artist': name_artist}} ORDER BY name_artist, id_artist) AS artists
            FROM missing WHERE type = :type AND id = :id GROUP BY type, id
        """
        found = self.read_sql(sql, **self.key).to_dicts()
        if found:
            by = [{"id_artist": one["id_artist"], "name": plain_name(one["name_artist"]), "has_page": True} for one in found[0]["artists"]]
        elif of_label := self._of_label():
            # On a label that is turned on, and by nobody of the collection
            by = [{"id_artist": one["id_artist"], "name": plain_name(one["name_artist"]), "has_page": one["is_yours"]} for one in of_label["artists"]]
            found = [of_label | {"url_cover": None, "name_format": None, "qty_has": None, "artists": [one for one in of_label["artists"] if one["is_yours"]]}]
        else:
            return None
        return found[0] | {
            "by": by,
            "url_cover": self._cover() or found[0]["url_cover"],
            "genres": self._labels("genre"),
            "styles": self._labels("style"),
            "tracks": self._rows("album_tracks", "position, title, duration"),
            "credits": self._rows("album_track_artists", "id_artist, name_artist, role"),
            "videos": self._rows("album_videos", "url_video, title"),
        }

    def _of_label(self) -> dict | None:
        """The `title`, the `year` and the `artists` of an album on a label that is turned on, None for another."""
        if self.key["type"] != "master" or not self.table_exists("label_album"):
            return None
        sql = f"""
            SELECT DISTINCT la.title, la.year, la.id_artist, COALESCE(yours.name_artist, la.name_artist) AS name_artist,
                yours.id_artist IS NOT NULL AS is_yours
            FROM label_album la LEFT JOIN ({SQL_YOURS}) yours ON yours.id_artist = la.id_artist
            WHERE la.id_master = :id ORDER BY name_artist
        """
        rows = self.read_sql(sql, id=self.key["id"]).to_dicts()
        if not rows:
            return None
        # Two labels can have it, asked for at another time
        artists = {row["name_artist"]: {name: row[name] for name in ("id_artist", "name_artist", "is_yours")} for row in rows if row["name_artist"]}
        return {"title": rows[0]["title"], "year": rows[0]["year"], "artists": list(artists.values())}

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
