"""Derives which names are of one artist."""

from collections import Counter

from app_explorer.names import NOBODY
from db_operations import DBStorage

from .albums import Albums
from .same_artist import one_each


class DeriveSameArtist(DBStorage):
    """Finds the names that are of one artist. Runs before all that reads `Albums`, as that counts them as one."""

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveSameArtist with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the table same_artist, with the names that count as another one."""
        albums = Albums(file_db=self.file_db, by_name=True)
        sql = f"""
            SELECT DISTINCT id_artist, id_alias FROM artist_aliases
            WHERE id_artist <> id_alias AND id_artist NOT IN {NOBODY} AND id_alias NOT IN {NOBODY}
        """
        on = Counter(id_ for people in albums.people.values() for id_ in people)
        one = one_each(self.read_sql(sql).rows(), albums.members(), albums.groups(), albums.named_after(), on)
        self.store_rows("same_artist", {"id_artist": "BIGINT", "id_one": "BIGINT"}, sorted(one.items()))
