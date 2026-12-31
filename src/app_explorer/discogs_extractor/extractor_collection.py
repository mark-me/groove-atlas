"""Loads the collection: its value, and its records one by one."""

import datetime as dt

import polars as pl
from discogs_client import Client, models
from requests.exceptions import RequestException

from app_explorer.names import NOBODY, plain_name
from log_config import logging
from utils.manage_db import TABLE_DONE

from .extractor import CANNOT_GIVE, DiscogsETL
from .extractor_artist import ETLArtist
from .extractor_album import ALBUMS_PER_LOAD, ETLAlbums
from .extractor_picture import PICTURES_PER_LOAD, ETLPictures
from .extractor_release import ETLRelease
from .progress import Progress
from .schema import create_tables

logger = logging.getLogger(__name__)

# How many artists get their list of releases again in one load, so that it does not take hours
LISTS_PER_LOAD = 50
# The most that Discogs gives at once
WANTS_PER_PAGE = 100


class ETLCollection(DiscogsETL):
    """Extracts, transforms, and loads Discogs collection data.

    This class handles the ETL process for a user's Discogs collection,
    including collection value, items, and artists.
    """
    def __init__(
        self, discogs_client: Client, file_db: str, progress: Progress, currency: str | None = None
    ):
        """Initializes ETLCollection with Discogs client and database information.

        This method sets up the Discogs client, database connection,
        where to report progress for collection data extraction, and the currency to ask prices in:
        None for that of the account.
        """
        super().__init__(file_db, progress=progress)
        self.discogs_client = discogs_client
        self.currency = currency
        self.user = discogs_client.identity()

    def process(self):
        """Processes collection value and items.

        This method orchestrates the extraction and loading of collection value
        and collection items data, reads the wantlist, refreshes the oldest lists of releases, and fetches some of
        the pictures and of the details of albums that are missing.
        """
        logger.info("Started ETL for collection")
        self.db.drop_table(name_table="collection_items")
        create_tables(self.db)
        if not self._is_done("collection_value"):
            self.collection_value(target_table="collection_value")
            self._set_done("collection_value")
        self.progress.plan(releases=self._qty_to_refresh(), pictures=PICTURES_PER_LOAD, albums=ALBUMS_PER_LOAD)
        self.collection_items(target_table="collection_items")
        self.keep_copies()
        try:
            self.wantlist()
            self.refresh_releases()
            ETLPictures(self.discogs_client, file_db=self.file_db, progress=self.progress).process()
            ETLAlbums(self.discogs_client, file_db=self.file_db, progress=self.progress).process()
        except RequestException as e:
            # All records are in, and those should not wait for this. The next load tries again
            logger.error(f"Discogs does not answer, so not the wantlist and all lists, pictures and albums are fetched: {e}")
            self.progress.wait(False)

    def collection_value(self, target_table: str) -> None:
        """Extracts and stores the user's collection value.

        This method retrieves the user's collection value statistics, such as
        minimum, median, and maximum values, and stores them in the specified table.

        Args:
            target_table (str): The name of the table to store the data in.
        """
        logger.info("Retrieve collection value")
        self.progress.step("value")
        collection_value = self.user.collection_value
        df_stats = pl.DataFrame(
            [
                {
                    "dt_loaded": dt.datetime.now(),
                    "qty_collection_items": self.user.num_collection,
                    "amt_maximum": collection_value.maximum,
                    "amt_median": collection_value.median,
                    "amt_minimum": collection_value.minimum,
                }
            ]
        )
        self.db.store_append(df=df_stats, name_table=target_table)

    def collection_items(self, target_table: str) -> None:
        """Extracts and stores the user's collection items.

        This method retrieves the user's collection items, including details like
        release ID, date added, title, and rating, and stores them in the specified table.

        Args:
            target_table (str): The name of the table to store the data in.
        """
        logger.info("Process collection items")
        folder_all = self.user.collection_folders[0]
        qty_items = folder_all.count
        self.progress.step("records")
        lst_releases = folder_all.releases
        for i, item in enumerate(lst_releases):
            self.progress.record(i + 1, qty_items, item.data["basic_information"]["title"])
            self._collection_item(collection_item=item, target_table=target_table)

    def keep_copies(self) -> None:
        """Keeps which copies there are at this load, as the next one makes `collection_items` anew.

        A load that was stopped comes here again, with the list as it is by then, so what it has
        kept before is replaced.
        """
        this_load = "(SELECT MAX(dt_loaded) FROM collection_value)"
        self.db.execute_sql(f"DELETE FROM collection_copies WHERE dt_loaded = {this_load}")
        self.db.execute_sql(
            f"""
            INSERT INTO collection_copies (dt_loaded, id_instance, id_release, date_added)
            SELECT {this_load}, id_instance, id_release, date_added FROM collection_items
            """
        )

    def _collection_item(
        self, collection_item: models.CollectionItemInstance, target_table: str
    ) -> None:
        """Extracts and stores a single collection item.

        This method retrieves details for a specific collection item, such as
        release ID, date added, title, and rating, and stores them in the specified table.
        It also triggers the extraction of release details, unless this load did that before it was
        stopped.

        Args:
            collection_item (models.CollectionItemInstance): The collection item object.
            target_table (str): The name of the table to store the data in.
        """
        data = collection_item.data
        logger.info(f"Extracting collection item {data['basic_information']['title']}")
        dict_item = {
            "id_release": data["id"],
            "date_added": data["date_added"],
            "id_instance": data["instance_id"],
            "title": data["basic_information"]["title"],
            "id_master": data["basic_information"]["master_id"],
            "api_master": data["basic_information"]["master_url"],
            "api_release": data["basic_information"]["resource_url"],
            "url_thumbnail": data["basic_information"]["thumb"],
            "url_cover": data["basic_information"]["cover_image"],
            "year_released": data["basic_information"]["year"],
            "rating": data["rating"],
            "dt_loaded": dt.datetime.now(),
        }
        df = pl.DataFrame([dict_item])
        self.db.store_append(df, name_table=target_table)
        part = f"release {dict_item['id_release']}"
        if self._is_done(part):
            self.progress.skip_record()
            return
        try:
            release = ETLRelease(
                collection_item.release,
                file_db=self.file_db,
                progress=self.progress,
                currency=self.currency,
            )
            release.process()
            self._set_done(part)
        except CANNOT_GIVE as e:
            # One record that Discogs can't give should not end a load of hours
            logger.error(f"Could not extract release '{dict_item['title']}': {e}")

    def wantlist(self) -> None:
        """Reads the wantlist of the account, in the place of the one from the load before.

        When Discogs does not give all of it, the one that is there stays.
        """
        if self._is_done("wantlist"):
            return
        self.progress.now("Your wantlist")
        wants = self.user.wantlist
        wants.per_page = WANTS_PER_PAGE
        loaded = dt.datetime.now()
        try:
            rows = [
                {
                    "id_release": want.data["id"],
                    # 0 for what came out in one version only
                    "id_master": about.get("master_id") or None,
                    "title": about.get("title"),
                    "dt_loaded": loaded,
                    "name_artist": ", ".join(plain_name(by.get("name")) for by in about.get("artists") or []) or None,
                    "year": about.get("year") or None,
                    "url_thumb": about.get("thumb") or None,
                }
                for want in wants
                for about in [want.data["basic_information"]]
            ]
        except CANNOT_GIVE as e:
            logger.error(f"Discogs does not give the wantlist, so the one of before stays: {e}")
            return
        schema = {
            "id_release": pl.Int64, "id_master": pl.Int64, "title": pl.String, "dt_loaded": pl.Datetime,
            "name_artist": pl.String, "year": pl.Int64, "url_thumb": pl.String,
        }
        self.db.replace_all(pl.DataFrame(rows, schema=schema) if rows else None, name_table="wantlist")
        self._set_done("wantlist")
        logger.info(f"The wantlist has {len(rows)} releases")

    def _qty_to_refresh(self) -> int:
        """How many lists `refresh_releases` will fetch at most: none in a first load, which fetches all itself."""
        qty_known = self.db.read_sql(
            f"SELECT count(*) FROM artist WHERE 'artist ' || id_artist NOT IN (SELECT part FROM {TABLE_DONE})"
        ).item()
        return min(qty_known, LISTS_PER_LOAD)

    def refresh_releases(self) -> None:
        """Fetches the releases of some artists again, those that were asked for longest ago first.

        Not of the artists that this load has fetched or refreshed itself, before it was stopped or
        after.
        """
        qty_done = self.db.read_sql(
            f"SELECT count(*) FROM {TABLE_DONE} WHERE part LIKE 'refresh %'"
        ).item()
        # A database from before the moment was kept has it with the releases, if there are any
        artists = self.db.read_sql(
            f"""
            SELECT id_artist, name_artist FROM artist
            WHERE id_artist IN (
                    SELECT ra.id_artist FROM release_artists ra
                    INNER JOIN collection_items ci ON ci.id_release = ra.id_release
                )
                AND id_artist NOT IN {NOBODY}
                AND NOT EXISTS (
                    SELECT 1 FROM {TABLE_DONE}
                    WHERE part IN ('artist ' || id_artist, 'refresh ' || id_artist)
                )
            ORDER BY COALESCE(
                dt_releases_asked,
                (SELECT MAX(am.dt_loaded) FROM artist_masters am WHERE am.id_artist = artist.id_artist)
            ) NULLS FIRST, id_artist
            LIMIT {max(LISTS_PER_LOAD - qty_done, 0)}
            """
        ).to_dicts()
        if not artists:
            return
        logger.info(f"Refresh the releases of {len(artists)} artists")
        self.progress.step("releases")
        etl = ETLArtist(artists=[], file_db=self.file_db, progress=self.progress)
        for number, row in enumerate(artists, start=qty_done + 1):
            self.progress.artist(number, qty_done + len(artists), row["name_artist"])
            etl.refresh(
                models.Artist(
                    self.discogs_client, {"id": row["id_artist"], "name": row["name_artist"]}
                )
            )
            # Also when Discogs failed to give them: the next load tries again, this one does not
            self._set_done(f"refresh {row['id_artist']}")
