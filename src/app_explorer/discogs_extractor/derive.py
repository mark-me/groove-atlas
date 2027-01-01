"""Runs the steps that derive data after a load, in their order."""

from .derive_alike import DeriveAlike
from .derive_artist_network import DeriveArtistNetwork
from .derive_artists import DeriveArtist
from .derive_families import DeriveFamilies
from .derive_open_stars import DeriveOpenStars
from .derive_same_artist import DeriveSameArtist
from .derive_scenes import DeriveScenes
from .derive_songs import DeriveSongs
from .derive_stars import DeriveStars
from .derive_style_map import DeriveStyleMap
from .derive_universe import DeriveUniverse
from .progress import Progress


class DiscogsDerive:
    """Orchestrates the derivation of Discogs data.

    This class initializes and runs the derivation processes: what the pages show of each artist,
    who is alike, which names are of one artist, the network of artists, which albums are close to each other, the map of styles,
    the galaxies the albums are in, where the albums you miss belong, the scenes of people who kept playing together,
    the families of bands that members went between, which songs are there by more than one artist, and the stars of the explorer.
    """
    def __init__(self, file_db: str) -> None:
        """Initializes DiscogsDerive with database information.

        This method sets up the classes that derive data.

        Args:
            file_db (str): The path to the database file.
        """
        self.artist = DeriveArtist(file_db=file_db)
        self.same_artist = DeriveSameArtist(file_db=file_db)
        self.artist_network = DeriveArtistNetwork(file_db=file_db)
        self.alike = DeriveAlike(file_db=file_db)
        self.style_map = DeriveStyleMap(file_db=file_db)
        self.universe = DeriveUniverse(file_db=file_db)
        self.open_stars = DeriveOpenStars(file_db=file_db)
        self.scenes = DeriveScenes(file_db=file_db)
        self.families = DeriveFamilies(file_db=file_db)
        self.songs = DeriveSongs(file_db=file_db)
        self.stars = DeriveStars(file_db=file_db)

    def start(self, progress: Progress) -> None:
        """Starts the derivation processes.

        This method triggers the data derivation for artists, for the network of them, and for the albums.

        Args:
            progress (Progress): Where to report how far the load is.
        """
        progress.step("connections")
        progress.now("which artists belong together")
        self.artist.process()
        self.same_artist.process()
        progress.now("who played with whom")
        self.artist_network.process()
        progress.now("which albums are close to each other")
        self.alike.process()
        progress.now("which styles are family")
        self.style_map.process()
        progress.now("which galaxies the albums are in")
        self.universe.process()
        progress.now("where the albums you miss belong")
        self.open_stars.process()
        progress.now("who kept playing together")
        self.scenes.process()
        progress.now("who went from band to band")
        self.families.process()
        progress.now("which songs are there by others too")
        self.songs.process()
        progress.now("who is around your artists")
        self.stars.process()
