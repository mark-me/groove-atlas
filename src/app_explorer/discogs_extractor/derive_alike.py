"""Derives which albums of the collection are close to each other, and why."""

import numpy as np

from db_operations import DBStorage

from .albums import Albums
from .alike import alike_by_people, alike_by_style, close_to, rarity, style_kinship

# A reason names at most so many people, and so many styles
QTY_NAMED = 3


class DeriveAlike(DBStorage):
    """Derives the albums that are close to each album, by who is on them and by style.

    An album is there once, however many pressings of it are in the collection.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveAlike with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the table album_close."""
        albums = Albums(file_db=self.file_db)
        first, styles, artists, people = albums.first, albums.styles, albums.artists, albums.people
        qty = len(first)
        rows = []
        if qty > 1:
            style_names, kin = style_kinship(styles, artists)
            by_style = alike_by_style(styles, style_names, kin, qty)
            alike = (by_style + alike_by_people(people, qty)) / 2
            why = Why(styles, people, albums.names, style_names, kin, qty)
            close = [
                [(first[other], place, *why.close(album, other)) for place, other in enumerate(close_to(album, alike, artists), start=1)]
                for album in range(qty)
            ]
            rows = [(id_release, *row) for id_release, album in albums.album_of.items() for row in close[album]]
        columns = {
            "id_release": "BIGINT", "id_release_other": "BIGINT", "place": "INT",
            "people": "VARCHAR[]", "styles": "VARCHAR[]", "related": "VARCHAR[]",
        }
        self.store_rows("album_close", columns, rows)


class Why:
    """Says why two albums are close, with what is rare in the collection first."""

    def __init__(self, styles: dict, people: dict, names: dict, style_names: list, kin: np.ndarray, qty: int) -> None:
        self.styles, self.people, self.names = styles, people, names
        self.style_names, self.kin = style_names, kin
        self.rare_people, self.rare_styles = rarity(people, qty), rarity(styles, qty)
        self.column = {name: i for i, name in enumerate(style_names)}

    def add(self, album: int, styles: set, people: set) -> None:
        """Adds an album that is not in the collection. What is rare stays that of the collection."""
        self.styles = self.styles | {album: styles & self.column.keys()}
        self.people = self.people | {album: people}

    def close(self, album: int, other: int) -> tuple[list, list, list]:
        """The people on both, the styles of both, and without such a style the two that are the closest family."""
        people = self._shared(self.people, self.rare_people, album, other)
        people = [self.names[id_] for id_ in people if id_ in self.names][:QTY_NAMED]
        styles = self._shared(self.styles, self.rare_styles, album, other)[:QTY_NAMED]
        return people, styles, [] if styles else self._family(album, other)

    @staticmethod
    def _shared(having: dict, rare: dict, album: int, other: int) -> list:
        return sorted(having.get(album, set()) & having.get(other, set()), key=lambda one: (-rare[one], one))

    def _family(self, album: int, other: int) -> list:
        pairs = [
            (-self.kin[self.column[mine], self.column[theirs]], mine, theirs)
            for mine in self.styles.get(album, ())
            for theirs in self.styles.get(other, ())
        ]
        kin, *pair = min(pairs, default=(0,))
        return pair if kin < 0 else []
