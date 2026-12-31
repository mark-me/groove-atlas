"""Loads the details of the albums that are missing, a part of them in each load."""

import datetime as dt

import polars as pl
from discogs_client import Client, models
from discogs_client.exceptions import HTTPError

from app_explorer.missing import missing_of_label, sql_to_fetch
from log_config import logging
from utils.manage_db import TABLE_DONE

from .extractor import CANNOT_GIVE, DiscogsETL
from .progress import Progress

logger = logging.getLogger(__name__)

# How many albums get their details in one load. Each takes a question to Discogs, and those are
# limited to about one per second
ALBUMS_PER_LOAD = 500
# Of those at most so many for the labels that are turned on, the best known of each
FOR_LABELS, ALBUMS_PER_LABEL = 250, 50
# What is stored of an album, next to its row in `album`
TABLES_ALBUM = ("album_genres", "album_styles", "album_tracks", "album_track_artists", "album_videos")


class ETLAlbums(DiscogsETL):
    """Fetches the genres, styles, tracks and videos of what is missing, once for each album."""

    def __init__(self, discogs_client: Client, file_db: str, progress: Progress) -> None:
        """Initializes ETLAlbums.

        Args:
            discogs_client (Client): The client of Discogs.
            file_db (str): The path to the database file.
            progress (Progress): Where to report how far the load is.
        """
        super().__init__(file_db, progress=progress)
        self.discogs_client = discogs_client

    def process(self) -> None:
        """Fetches the details that are not there yet, of what most people have first."""
        qty_done = self.db.read_sql(
            f"SELECT count(*) FROM {TABLE_DONE} WHERE part LIKE 'album %'"
        ).item()
        albums = self._without_details(max(ALBUMS_PER_LOAD - qty_done, 0))
        if not albums:
            return
        logger.info(f"Fetch the details of {len(albums)} albums that are missing")
        self.progress.step("albums")
        for number, (type_album, id_album, title) in enumerate(albums, start=qty_done + 1):
            self.progress.artist(number, qty_done + len(albums), title)
            self._album(type_album, id_album, title)
            # Also when Discogs failed to give it: the next load tries again, this one does not
            self._set_done(f"album {type_album} {id_album}")

    def _without_details(self, qty: int) -> list:
        """The best known of the labels that are turned on and of each artist, that were not asked for yet.

        Args:
            qty (int): How many at most.

        Returns:
            list: The type, the id and the title of each. First those of the labels, as the owner asked for
                them, and then those of the artists, what most people have first.
        """
        of_labels = self._of_labels()[:qty]
        keys = {(type_album, id_album) for type_album, id_album, _ in of_labels}
        of_artists = self.db.read_sql(
            f"""
            {sql_to_fetch(self.db)}
            SELECT type, id, title FROM to_fetch
            WHERE 'album ' || type || ' ' || id NOT IN (SELECT part FROM {TABLE_DONE})
            ORDER BY qty_has DESC, type, id
            LIMIT {qty}
            """
        ).rows()
        return (of_labels + [row for row in of_artists if row[:2] not in keys])[:qty]

    def _of_labels(self) -> list:
        """The best known of each label that is turned on, as `_without_details` gives them."""
        asked = set(self.db.read_sql("SELECT type, id_album FROM album").iter_rows())
        done = set(self.db.read_sql(f"SELECT part FROM {TABLE_DONE}")["part"])
        found = {}
        for id_label in self.db.read_sql("SELECT DISTINCT id_label FROM label_album ORDER BY id_label")["id_label"]:
            of_label = missing_of_label(self.db, id_label, ALBUMS_PER_LABEL)
            for album in of_label["new"] + of_label["have"]:
                key = album["type"], album["id"]
                if key not in asked and f"album {key[0]} {key[1]}" not in done:
                    found[key] = (*key, album["title"])
        return list(found.values())[:FOR_LABELS]

    def _album(self, type_album: str, id_album: int, title: str) -> None:
        """Stores the details of an album, or that Discogs does not have it.

        Args:
            type_album (str): `master`, or `release` for what came out in one version only.
            id_album (int): Its id at Discogs, among those of that type.
            title (str): Its title.
        """
        model = models.Master if type_album == "master" else models.Release
        album = model(self.discogs_client, {"id": id_album})
        try:
            album.refresh()
        except CANNOT_GIVE as e:
            logger.error(f"Discogs does not give the details of '{title}': {e}")
            if not (isinstance(e, HTTPError) and e.status_code == 404):
                return
            details = None
        else:
            details = album.data
        # What a load that was stopped halfway has left
        for name_table in TABLES_ALBUM:
            self.db.execute_sql(
                f"DELETE FROM {name_table} WHERE type = '{type_album}' AND id_album = {int(id_album)}"
            )
        key = {"type": type_album, "id_album": id_album}
        if details is not None:
            self._details(key, details)
        # Last, as this row says that the album is complete
        self.db.store_append(
            pl.DataFrame(
                [key | {"is_known": details is not None, "dt_asked": dt.datetime.now(), "url_cover": _cover(details or {})}],
                schema_overrides={"url_cover": pl.String},
            ),
            name_table="album",
        )

    def _details(self, key: dict, details: dict) -> None:
        """Stores what Discogs has of an album.

        Args:
            key (dict): The `type` and the `id_album`.
            details (dict): The answer of Discogs, which leaves out what it does not know.
        """
        tracks = details.get("tracklist") or []
        players = [
            person | {"position": track.get("position")} for track in tracks for person in track.get("extraartists") or []
        ]
        keys = {name: name for name in key}
        for name_table, rows, columns in (
            ("album_genres", [{"name": name} for name in details.get("genres") or []], {"name": "name_genre"}),
            ("album_styles", [{"name": name} for name in details.get("styles") or []], {"name": "name_style"}),
            ("album_tracks", tracks, {"position": "position", "title": "title", "duration": "duration"}),
            ("album_track_artists", players, {"name": "name_artist", "role": "role", "id": "id_artist", "position": "position"}),
            ("album_videos", details.get("videos") or [], {"uri": "url_video", "title": "title", "duration": "duration"}),
        ):
            if rows:
                self.db.store_append(
                    self._to_frame([row | key for row in rows], keys | columns), name_table=name_table
                )


def _cover(details: dict) -> str | None:
    """The address of the cover: the image that Discogs calls the primary one, or else the first."""
    images = sorted(details.get("images") or [], key=lambda image: image.get("type") != "primary")
    return next((image["uri"] for image in images if image.get("uri")), None)
