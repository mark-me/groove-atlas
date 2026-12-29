"""Runs the steps that derive data after a load, in their order."""

from .derive_artist_network import DeriveArtistNetwork
from .derive_artists import DeriveArtist
from .progress import Progress


class DiscogsDerive:
    """Orchestrates the derivation of Discogs data.

    This class initializes and runs the derivation processes for artists: what the pages show of
    each, who is alike, and the network of artists.
    """
    def __init__(self, file_db: str) -> None:
        """Initializes DiscogsDerive with database information.

        This method sets up the classes that derive data.

        Args:
            file_db (str): The path to the database file.
        """
        self.artist = DeriveArtist(file_db=file_db)
        self.artist_network = DeriveArtistNetwork(file_db=file_db)

    def start(self, progress: Progress) -> None:
        """Starts the derivation processes.

        This method triggers the data derivation for artists, and then for the network of them.

        Args:
            progress (Progress): Where to report how far the load is.
        """
        progress.step("connections")
        progress.now("which artists belong together")
        self.artist.process()
        progress.now("who played with whom")
        self.artist_network.process()
