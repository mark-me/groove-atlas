"""The login at Discogs, and the start of a load."""

from pathlib import Path

from discogs_client import Client, models
from discogs_client.exceptions import DiscogsAPIError, HTTPError
from requests.exceptions import RequestException

from app_explorer.load_version import keep_version
from db_operations import DBStorage
from log_config import logging
from utils import SecretsYAML

from .answers import keep_answers
from .derive import DiscogsDerive
from .extractor_collection import ETLCollection
from .extractor_kinds import ETLKinds
from .extractor_label import ETLLabels
from .extractor_places import ETLPlaces
from .extractor_wikidata import ask_all
from .patience import TIMEOUTS_PAGE, be_patient
from .progress import Progress
from .schema import create_tables

logger = logging.getLogger(__name__)

# In seconds, for what a page can do without: to make a connection, and for the answer. The app shows one page at a time
TIMEOUTS_EXTRA = (3, 5)


class Discogs:
    """Handles Discogs API authentication and initiates the ETL process.

    This class manages user authentication with the Discogs API, including
    checking for existing tokens, requesting user access, and saving user tokens.
    It also starts the ETL process for extracting and processing Discogs data.
    """
    def __init__(
        self,
        file_secrets: str,
        file_db: str,
        consumer_key: str | None,
        consumer_secret: str | None,
        currency: str | None = None,
    ) -> None:
        """Initializes Discogs API client and checks for user tokens.

        This method sets up the Discogs API client with consumer key and secret,
        initializes user secrets, and checks for existing user tokens.

        Args:
            file_secrets (str): File containing user secrets
            file_db (str): File location of the duckdb
            consumer_key (str | None): The key of this app at Discogs
            consumer_secret (str | None): The secret that belongs to the key
            currency (str | None): The one to ask prices in, None for that of the user's account
        """
        self.file_db = file_db
        self.currency = currency
        self.secrets = {"name": None, "secret": None, "token": None, "user": None}
        self.user_secrets_file = SecretsYAML(
            file_path=file_secrets,
            app="discogs",
            expected_keys=set(self.secrets.keys()),
        )
        self.user_agent = "boelmuziek"
        # The login at Discogs that is under way: its client, and the key it is for
        self._login = None
        self._set_keys(consumer_key, consumer_secret)
        if self.has_keys():
            self.check_user_tokens()

    def _set_keys(self, consumer_key: str | None, consumer_secret: str | None) -> None:
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.client_discogs = self._client()

    def _client(self) -> Client:
        client = Client(self.user_agent, consumer_key=self.consumer_key, consumer_secret=self.consumer_secret)
        client.set_timeout(*TIMEOUTS_PAGE)
        return client

    def use_keys(self, consumer_key: str | None, consumer_secret: str | None) -> None:
        """Goes on with another key and secret, when they have changed.

        Args:
            consumer_key (str | None): The key of this app at Discogs
            consumer_secret (str | None): The secret that belongs to the key
        """
        if (consumer_key, consumer_secret) != (self.consumer_key, self.consumer_secret):
            self._write_down_key()
            self._set_keys(consumer_key, consumer_secret)

    def _write_down_key(self) -> None:
        """Keeps with the access which key it was given to, when an earlier version did not."""
        if self.has_keys() and (access := self.user_secrets_file.read_secrets()) and "key" not in access:
            self.user_secrets_file.write_secrets(dict_secrets=access | {"key": self.consumer_key})

    def has_keys(self) -> bool:
        """Checks whether the app has the key and secret to identify itself to Discogs.

        Returns:
            bool: True if both are there.
        """
        return bool(self.consumer_key and self.consumer_secret)

    def user_name(self) -> str | None:
        """The name of the user at Discogs, None when the app has never had access or cannot read it."""
        try:
            access = self.user_secrets_file.read_secrets()
        except OSError as e:
            logger.warning(f"Cannot read whose collection it is: {e.strerror}")
            return None
        return access["user"] if access else None

    def check_user_tokens(self) -> bool:
        """Checks for existing user tokens and sets them in the Discogs client.

        This method reads user secrets from the secrets file and, if found,
        sets the token and secret in the Discogs client.

        Returns:
            bool: True if user tokens are found and set, False otherwise.
        """
        if not self.has_keys():
            logger.warning("No key and secret for Discogs in settings.yml")
            return False
        result = self.user_secrets_file.read_secrets()
        if result is None:
            logger.warning("No user token found, user needs to authenticate the app use on Discogs")
            return False
        # Without a key it is from before v0.7.0, when that was not kept
        if result.get("key", self.consumer_key) != self.consumer_key:
            logger.warning("The access to Discogs was given to another key, so the user has to give it again")
            return False
        logger.info("Found user token in the secrets file")
        self.client_discogs.set_token(token=result["token"], secret=result["secret"])
        return True

    def request_user_access(self, url_callback: str = None) -> str:
        """Requests user access to their Discogs account.

        This method initiates the OAuth flow by requesting an authorization URL
        from the Discogs API. This URL is then used to redirect the user to
        Discogs for authentication.

        Args:
            url_callback (str, optional): The callback URL to redirect to after
                authentication. Defaults to None.

        Returns:
            str: The authorization URL.
        """
        logger.info(f"Requesting user access to Discogs account with callback {url_callback}")
        # A client of its own, or reading the access of now would take the place of this login
        client = self._client()
        _, _, url = client.get_authorize_url(callback_url=url_callback)
        self._login = client, self.consumer_key
        return url

    def save_user_token(self, verification_code: str) -> bool:
        """Saves the user token and secret after successful authentication.

        This method receives the verification code from Discogs, exchanges it for
        an access token and secret, and saves these credentials to the secrets file.

        Args:
            verification_code (str): The verification code received from Discogs.

        Returns:
            bool: Whether the app has got access. If not, what there was stays.
        """
        if self._login is None:
            logger.error("Discogs gives access, but the app has started again since it was asked for")
            return False
        client, key = self._login
        try:
            logger.info("Receiving confirmation of access to the user's Discogs account")
            token, secret = client.get_access_token(verification_code)
            user = client.identity()
            access = {"token": token, "secret": secret, "user": user.username, "name": user.name, "key": key}
        except (DiscogsAPIError, RequestException) as e:
            # Not the error itself, as that can have the token in it
            logger.error(f"Discogs did not give access: {type(e).__name__}")
            return False
        self._login = None
        self.user_secrets_file.write_secrets(dict_secrets=access)
        logger.info(f"Connected and written user credentials of {user.name}.")
        return True

    def album(self, type_album: str, id_album: int) -> dict | None:
        """Asks Discogs for an album, once and without waiting long, as a page can do without it.

        Args:
            type_album (str): `master`, or `release` for what came out in one version only.
            id_album (int): Its id at Discogs, among those of that type.

        Returns:
            dict | None: What Discogs has of it, empty when it does not have the album. None when it does not answer now, or the app has no access.
        """
        try:
            if not self.check_user_tokens():
                return None
        except OSError as e:
            logger.warning(f"Cannot read the access to Discogs: {e.strerror}")
            return None
        # A load has a client of its own, in the worker
        client = self.client_discogs
        client.set_timeout(*TIMEOUTS_EXTRA)
        # When Discogs wants fewer questions, this is one to leave out
        client.backoff_enabled = False
        album = (models.Master if type_album == "master" else models.Release)(client, {"id": id_album})
        try:
            album.refresh()
        except (DiscogsAPIError, RequestException, ValueError) as e:
            if isinstance(e, HTTPError) and e.status_code == 404:
                return {}
            logger.warning(f"Discogs does not give {type_album} {id_album}: {type(e).__name__}")
            return None
        return album.data

    def start_ETL(self, progress: Progress, with_wikidata: bool = False) -> dict:
        """Loads the collection and derives the rest.

        Args:
            progress (Progress): Where to report how far the load is.
            with_wikidata (bool): Whether Wikidata may be asked where the artists come from, which of
                their albums are studio albums, and what the labels released that are turned on.

        Returns:
            dict: How many records and artists the collection has, `with_wikidata`, and
                `wikidata_missing`: whether Wikidata was asked and did not answer everything.
        """
        labels, *questions = (
            kind(file_db=self.file_db, progress=progress) for kind in (ETLLabels, ETLPlaces, ETLKinds)
        )
        # What the labels released is asked for first, so that this load gets the covers of it from Discogs
        create_tables(DBStorage(self.file_db))
        # One that goes on keeps the version it began with, as that fetched a part of it
        if not progress.state["continued"]:
            keep_version(self.file_db)
        has_labels = labels.process() if with_wikidata else True
        be_patient(self.client_discogs, on_wait=progress.wait)
        with keep_answers(self.client_discogs, Path(self.file_db).parent):
            ETLCollection(
                discogs_client=self.client_discogs,
                file_db=self.file_db,
                progress=progress,
                currency=self.currency,
            ).process()
        DiscogsDerive(file_db=self.file_db).start(progress)
        # Last, so that all of Discogs is there whatever Wikidata does
        if with_wikidata:
            has_answers = ask_all(questions, progress) and has_labels
        else:
            for question in (labels, *questions):
                question.forget()
        counts = (
            DBStorage(self.file_db)
            .read_sql(
                """
                SELECT count(DISTINCT items.id_release) AS records,
                       count(DISTINCT artists.id_artist) AS artists
                FROM collection_items items
                LEFT JOIN release_artists artists ON artists.id_release = items.id_release
                """
            )
            .to_dicts()[0]
        )
        return counts | {"with_wikidata": with_wikidata, "wikidata_missing": with_wikidata and not has_answers}
