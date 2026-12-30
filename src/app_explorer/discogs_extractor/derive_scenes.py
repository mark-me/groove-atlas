"""Derives the scenes of the collection: people who kept playing together, on records by several artists."""

from db_operations import DBStorage

from .albums import Albums, middle_half
from .scenes import scenes


class DeriveScenes(DBStorage):
    """Derives the scenes, with who is in each and on which albums they are."""

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveScenes with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables scene, scene_person and scene_album."""
        albums = Albums(file_db=self.file_db)
        players, years = albums.players(), albums.years()
        found = scenes(players, albums.leaders(), years)
        # A scene has the id of who is on the most of its albums, so its address stays as long as they are
        rows = [
            (one["people"][0], len(one["albums"]), *middle_half([years[album] for album in one["albums"]]))
            for one in found
        ]
        columns = {"id_scene": "BIGINT", "qty_albums": "INT", "year_from": "INT", "year_to": "INT"}
        self.store_rows("scene", columns, rows)
        rows = [
            (one["people"][0], person, place, sum(person in players[album] for album in one["albums"]))
            for one in found
            for place, person in enumerate(one["people"])
        ]
        columns = {"id_scene": "BIGINT", "id_artist": "BIGINT", "place": "INT", "qty_albums": "INT"}
        self.store_rows("scene_person", columns, rows)
        rows = [
            (one["people"][0], albums.first[album], place, years[album], [p for p in one["people"] if p in players[album]])
            for one in found
            for place, album in enumerate(one["albums"])
        ]
        columns = {"id_scene": "BIGINT", "id_release": "BIGINT", "place": "INT", "year": "INT", "people": "BIGINT[]"}
        self.store_rows("scene_album", columns, rows)
