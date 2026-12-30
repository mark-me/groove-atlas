"""Loads artists."""

import datetime as dt

import polars as pl
from discogs_client import models
from discogs_client.exceptions import HTTPError, MalformedResponseError

from app_explorer.names import NOBODY
from log_config import logging

from .extractor import CANNOT_GIVE, DiscogsETL
from .progress import Progress

logger = logging.getLogger(__name__)

# What is stored of an artist, next to the row in `artist`
TABLES_ARTIST = (
    "artist_masters",
    "artist_images",
    "artist_aliases",
    "artist_groups",
    "artist_members",
    "artist_urls",
)


class ETLArtist(DiscogsETL):
    """Extracts, transforms, and loads Discogs artist data.

    This class handles the ETL process for Discogs artist information,
    including details like profile, masters, images, aliases, groups, members, and URLs.
    """

    def __init__(
        self, artists: models.Artist, file_db: str, progress: Progress
    ) -> None:
        """Initializes ETLArtist with artist data and database information.

        This method sets up the artist object, database connection,
        and where to report progress for artist data extraction.

        Args:
            artists (models.Artist): The artist object to extract data from.
            file_db (str): The path to the database file.
            progress (Progress): Where to report how far the load is.
        """
        super().__init__(file_db, progress=progress)
        self.obj_discogs = artists
        self.process_masters = True

    def process(self) -> None:
        """Processes artist data and stores it in the database.

        This method iterates through a list of artists, checks if they already exist
        in the database, and if not, extracts and stores their information,
        including masters, images, aliases, groups, members, and URLs.
        """
        for artist in self.obj_discogs:
            exists = self.db.is_value_present(
                name_table="artist", name_column="id_artist", value=artist.id
            )
            if not exists:
                logger.info(f"Started processing data for artist '{artist.name}'")
                self.progress.now(artist.name)
                profile = self.profile(artist=artist)
                if profile is None:
                    continue
                self._clear(TABLES_ARTIST, name_column="id_artist", value=artist.id)
                # Fetching everything by "Various" and the like would never end
                if self.process_masters and artist.id not in NOBODY:
                    if not self.masters(artist=artist, target_table="artist_masters"):
                        # Without its row in `artist`, the next load asks again
                        continue
                self.images(artist=artist, target_table="artist_images")
                self.aliases(artist=artist, target_table="artist_aliases")
                self.groups(artist=artist, target_table="artist_groups")
                self.members(artist=artist, target_table="artist_members")
                self.urls(artist=artist, target_table="artist_urls")
                # Its releases are new, so this load has no need to refresh them
                self._set_done(f"artist {artist.id}")
                # Last, as this row says that the artist is complete
                self.db.store_append(df=profile, name_table="artist")
            else:
                logger.info(f"Previously processed data for artist '{artist.name}', skipping")

    def profile(self, artist: models.Artist) -> pl.DataFrame | None:
        """Extracts basic artist information.

        Args:
            artist (models.Artist): The artist object.

        Returns:
            pl.DataFrame | None: The row for `artist`: ID, name, profile and the moment. None if
                Discogs cannot give the artist.
        """
        try:
            profile = artist.profile
        except MalformedResponseError:
            logger.error(f"Could not parse artist profile of '{artist.name}' on Discogs")
            return None
        except HTTPError:
            logger.error(f"Could not find artist '{artist.name}' on Discogs")
            return None
        return pl.DataFrame(
            [
                {
                    "id_artist": artist.id,
                    "name_artist": artist.name,
                    "profile": profile,
                    "dt_releases_asked": dt.datetime.now(),
                }
            ]
        )

    def masters(self, artist: models.Artist, target_table: str) -> bool:
        """Extracts and stores what an artist released, in the place of what was there.

        What was there stays until all pages are in, and when Discogs does not give them.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.

        Returns:
            bool: False if Discogs failed to give them, and may do so another time. True also when
                it says that it does not have them.
        """
        try:
            df = self._releases(artist)
        except CANNOT_GIVE as e:
            logger.error(f"Discogs does not give the releases of artist '{artist.name}': {e}")
            return self._is_final(e)
        self.db.replace_rows(df, name_table=target_table, name_column="id_artist", value=artist.id)
        return True

    def refresh(self, artist: models.Artist) -> None:
        """Fetches the releases of an artist again, for one that was loaded before.

        Args:
            artist (models.Artist): The artist object.
        """
        if self.masters(artist=artist, target_table="artist_masters"):
            self.db.execute_sql(
                f"UPDATE artist SET dt_releases_asked = '{dt.datetime.now()}' "
                f"WHERE id_artist = {int(artist.id)}"
            )

    def _releases(self, artist: models.Artist) -> pl.DataFrame | None:
        """Fetches all pages with the releases of an artist.

        Args:
            artist (models.Artist): The artist object.

        Returns:
            pl.DataFrame | None: The rows for `artist_masters`, or None when there are none.
        """
        releases = artist.releases
        releases.per_page = 100  # The most that Discogs gives at once
        qty_pages = releases.pages
        rows = []
        for page_no in range(1, qty_pages + 1):
            self.progress.now(f"{artist.name}, releases, page {page_no} of {qty_pages}")
            rows += [release.data for release in releases.page(page_no)]
        if not rows:
            return None
        dt_loaded = dt.datetime.now()
        return self._to_frame(
            [
                dict(row, id_artist=artist.id, dt_loaded=dt_loaded, **self._community(row))
                for row in rows
            ],
            {
                "id_artist": "id_artist",
                "id": "id_master",
                "title": "title",
                "type": "type",
                "main_release": "id_main_release",
                "artist": "name_artist",
                "role": "role",
                "year": "year",
                "thumb": "url_thumb",
                "dt_loaded": "dt_loaded",
                "format": "name_format",
                "in_collection": "qty_has",
                "in_wantlist": "qty_want",
            },
        )

    @staticmethod
    def _is_final(error: Exception) -> bool:
        """Tells a no of Discogs, such as "not found", from a failure that may pass."""
        return isinstance(error, HTTPError) and error.status_code < 500

    @staticmethod
    def _community(item: dict) -> dict:
        """How many people at Discogs have a release, and how many want it.

        Args:
            item (dict): The release as Discogs lists it with an artist.

        Returns:
            dict: The numbers that Discogs gives, by its own names for them.
        """
        community = (item.get("stats") or {}).get("community") or {}
        return {key: community.get(key) for key in ("in_collection", "in_wantlist")}

    def images(self, artist: models.Artist, target_table: str) -> None:
        """Extracts and stores artist images.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.
        """
        try:
            df = self._images(artist)
        except CANNOT_GIVE:
            logger.warning(f"Artist not found '{artist.name}'")
            return
        if df is None:
            logger.warning(f"No images found for artist '{artist.name}'")
            return
        self.db.store_append(df=df, name_table=target_table)

    def picture(self, artist: models.Artist) -> None:
        """Stores the images of someone who is not an artist of the collection.

        That Discogs has none is stored too, so the next load does not ask again.

        Args:
            artist (models.Artist): The person.
        """
        try:
            df = self._images(artist)
        except CANNOT_GIVE as e:
            logger.error(f"Discogs does not give the picture of '{artist.name}': {e}")
            if not self._is_final(e):
                return
            df = None
        self.db.replace_rows(df, name_table="artist_images", name_column="id_artist", value=artist.id)
        # Last, so a load that is stopped in between asks again
        self.db.store_append(
            pl.DataFrame([{"id_artist": artist.id, "dt_asked": dt.datetime.now()}]),
            name_table="picture_asked",
        )

    def _images(self, artist: models.Artist) -> pl.DataFrame | None:
        """Fetches the images of an artist.

        Args:
            artist (models.Artist): The artist object.

        Returns:
            pl.DataFrame | None: The rows for `artist_images`, or None when there are none.
        """
        if not artist.images:
            return None
        dt_loaded = dt.datetime.now()
        return self._to_frame(
            [dict(image, id_artist=artist.id, dt_loaded=dt_loaded) for image in artist.images],
            {
                "id_artist": "id_artist",
                "type": "type",
                "uri": "url_image",
                "uri150": "url_image_150",
                "width": "width_image",
                "height": "height_image",
                "dt_loaded": "dt_loaded",
            },
        )

    def groups(self, artist: models.Artist, target_table: str) -> None:
        """Extracts and stores artist's groups.

        This method retrieves the groups the artist is a member of, adds artist ID and load timestamp,
        and stores them in the specified table.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.
        """
        lst_groups = []
        try:
            for group in artist.groups:
                data = group.data
                data.update({"id_artist": artist.id, "dt_loaded": dt.datetime.now()})
                lst_groups.append(data)
        except CANNOT_GIVE:
            logger.warning(f"Group not found for '{artist.name}'")
            return
        if lst_groups:
            df = self._to_frame(
                lst_groups,
                {
                    "id_artist": "id_artist",
                    "id": "id_group",
                    "name": "name_group",
                    "resource_url": "api_group",
                    "active": "is_active",
                    "thumbnail_url": "url_thumbnail",
                    "dt_loaded": "dt_loaded",
                },
            )
            self.db.store_append(df=df, name_table=target_table)

    def aliases(self, artist: models.Artist, target_table: str) -> None:
        """Extracts and stores artist aliases.

        This method retrieves the artist's aliases, adds artist ID and load timestamp,
        and stores them in the specified table.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.
        """
        lst_aliases = []
        try:
            for alias in artist.aliases:
                data = alias.data
                data.update({"id_artist": artist.id, "dt_loaded": dt.datetime.now()})
                lst_aliases.append(data)
        except CANNOT_GIVE:
            logger.error(f"Could not find artist {artist.name} for aliases.")
            return
        if lst_aliases:
            df = self._to_frame(
                lst_aliases,
                {
                    "id_artist": "id_artist",
                    "id": "id_alias",
                    "name": "name_alias",
                    "resource_url": "api_alias",
                    "thumbnail_url": "url_thumbnail",
                    "dt_loaded": "dt_loaded",
                },
            )
            self.db.store_append(df=df, name_table=target_table)

    def members(self, artist: models.Artist, target_table: str) -> None:
        """Extracts and stores artist members.

        This method retrieves the members of the artist, adds artist ID and load timestamp,
        and stores them in the specified table.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.
        """
        lst_members = []
        try:
            for member in artist.members:
                data = member.data
                data.update({"id_artist": artist.id, "dt_loaded": dt.datetime.now()})
                lst_members.append(data)
        except CANNOT_GIVE:
            logger.error(f"Could not find artist {artist.name} for members.")
            return
        if lst_members:
            df = self._to_frame(
                lst_members,
                {
                    "id_artist": "id_artist",
                    "id": "id_member",
                    "name": "name_member",
                    "resource_url": "api_member",
                    "active": "is_active",
                    "thumbnail_url": "url_thumbnail",
                    "dt_loaded": "dt_loaded",
                },
            )
            self.db.store_append(df=df, name_table=target_table)

    def urls(self, artist: models.Artist, target_table: str) -> None:
        """Extracts and stores artist URLs.

        This method retrieves the artist's URLs, adds artist ID and load timestamp,
        and stores them in the specified table.

        Args:
            artist (models.Artist): The artist object.
            target_table (str): The name of the table to store the data in.
        """
        try:
            if artist.urls is None:
                logger.warning(f"None URLs found for {artist.name}")
                return
        except CANNOT_GIVE:
            logger.error(f"Could not find artist {artist.name} for urls.")
            return
        if lst_urls := [
            {"id_artist": artist.id, "url": url, "dt_loaded": dt.datetime.now()}
            for url in artist.urls
        ]:
            df = pl.DataFrame(lst_urls)
            self.db.store_append(df=df, name_table=target_table)
