"""Runs the steps that derive data after a load, in their order."""

from .derive_artist_network import DeriveArtistNetwork
from .derive_artists import DeriveArtist
from .derive_release import DeriveRelease
from .progress import Progress


class DiscogsDerive:
    """Orchestrates the derivation of Discogs data.

    This class initializes and runs derivation processes for artists and releases,
    generating derived data like artist statistics and release details,
    and the network of artists.
    """
    def __init__(self, file_db: str) -> None:
        """Initializes DiscogsDerive with database information.

        This method sets up the derivation classes for artists and releases,
        preparing for data derivation processes.

        Args:
            file_db (str): The path to the database file.
        """
        self.artist = DeriveArtist(file_db=file_db)
        self.release = DeriveRelease(file_db=file_db)
        self.artist_network = DeriveArtistNetwork(file_db=file_db)

    def start(self, progress: Progress) -> None:
        """Starts the derivation processes.

        This method triggers the data derivation for releases and artists. The releases go first: the
        relations between artists use their roles.

        Args:
            progress (Progress): Where to report how far the load is.
        """
        progress.step("connections")
        progress.now("who did what on each record")
        self.release.process()
        progress.now("which artists belong together")
        self.artist.process()
        progress.now("who played with whom")
        self.artist_network.process()
