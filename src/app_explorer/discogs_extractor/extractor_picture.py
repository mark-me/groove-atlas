"""Loads the pictures of the people on the records, a part of them in each load."""

from collections import defaultdict

from discogs_client import Client, models

from app_explorer.names import VARIOUS
from app_explorer.roles import on_the_record
from log_config import logging
from utils.manage_db import TABLE_DONE

from .extractor import DiscogsETL
from .extractor_artist import ETLArtist
from .progress import Progress

logger = logging.getLogger(__name__)

# How many people get a picture in one load. Each takes a question to Discogs, and those are limited
# to about one per second
PICTURES_PER_LOAD = 200
# On this many records, someone gets one
QTY_RECORDS = 2


class ETLPictures(DiscogsETL):
    """Fetches the pictures of who is on the records without being an artist of the collection.

    Those of the artists come along with the artists themselves.
    """

    def __init__(self, discogs_client: Client, file_db: str, progress: Progress) -> None:
        """Initializes ETLPictures.

        Args:
            discogs_client (Client): The client of Discogs.
            file_db (str): The path to the database file.
            progress (Progress): Where to report how far the load is.
        """
        super().__init__(file_db, progress=progress)
        self.discogs_client = discogs_client

    def process(self) -> None:
        """Fetches the pictures that are missing, of who is on the most records first."""
        qty_done = self.db.read_sql(
            f"SELECT count(*) FROM {TABLE_DONE} WHERE part LIKE 'picture %'"
        ).item()
        people = self._without_picture()[: max(PICTURES_PER_LOAD - qty_done, 0)]
        if not people:
            return
        logger.info(f"Fetch the pictures of {len(people)} people")
        self.progress.step("pictures")
        etl = ETLArtist(artists=[], file_db=self.file_db, progress=self.progress)
        for number, (id_artist, name) in enumerate(people, start=qty_done + 1):
            self.progress.artist(number, qty_done + len(people), name)
            etl.picture(models.Artist(self.discogs_client, {"id": id_artist, "name": name}))
            # Also when Discogs failed to give it: the next load tries again, this one does not
            self._set_done(f"picture {id_artist}")

    def _without_picture(self) -> list:
        """Who is on several records, and was not asked for yet.

        Returns:
            list: The id and the name of each, those on the most records first.
        """
        credits = self.db.read_sql(
            f"""
            SELECT id_artist, name_artist, role, id_release FROM (
                SELECT id_artist, name_artist, role, id_release FROM release_credits
                UNION
                SELECT id_artist, name_artist, role, id_release FROM release_track_artists
            )
            WHERE id_artist NOT IN (0, {VARIOUS})
                AND id_release IN (SELECT id_release FROM collection_items)
                AND id_artist NOT IN (SELECT id_artist FROM artist)
                AND id_artist NOT IN (SELECT id_artist FROM picture_asked)
                AND 'picture ' || id_artist NOT IN (SELECT part FROM {TABLE_DONE})
            ORDER BY ALL
            """
        )
        names, records, counts = {}, defaultdict(set), {}
        for id_artist, name, role, id_release in credits.iter_rows():
            if role not in counts:  # The same few thousand, on many records
                counts[role] = bool(on_the_record(role))
            if counts[role]:
                names[id_artist] = name
                records[id_artist].add(id_release)
        found = [id_ for id_, releases in records.items() if len(releases) >= QTY_RECORDS]
        return [(id_, names[id_]) for id_ in sorted(found, key=lambda i: (-len(records[i]), i))]
