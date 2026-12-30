"""Derives the map of the styles of the collection."""

from collections import Counter

from db_operations import DBStorage

from .albums import Albums
from .alike import style_kinship
from .style_map import places, ties


class DeriveStyleMap(DBStorage):
    """Derives where each style is on the map, and which are the closest family."""

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveStyleMap with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables style_place and style_line."""
        albums = Albums(file_db=self.file_db)
        qty = Counter(style for found in albums.styles.values() for style in found)
        shown, lines = ties(*style_kinship(albums.styles, albums.artists), qty)
        spots = places(shown, lines, self._last())
        columns = {"name_style": "VARCHAR", "qty_albums": "INT", "x": "DOUBLE", "y": "DOUBLE"}
        self.store_rows("style_place", columns, [(style, qty[style], *spots[style]) for style in shown])
        columns = {"name_style": "VARCHAR", "name_other": "VARCHAR", "kinship": "DOUBLE"}
        self.store_rows("style_line", columns, [(*pair, float(much)) for pair, much in lines.items()])

    def _last(self) -> dict:
        """Where the last load left each style."""
        if not self.table_exists("style_place"):
            return {}
        return {style: (x, y) for style, x, y in self.read_sql("SELECT name_style, x, y FROM style_place").rows()}
