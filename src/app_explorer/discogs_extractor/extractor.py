"""What the parts of a load have in common."""

import polars as pl
from discogs_client.exceptions import HTTPError, MalformedResponseError

from db_operations import DBStorage
from log_config import logging
from utils.manage_db import TABLE_DONE

from .progress import Progress

logger = logging.getLogger(__name__)

# Discogs cannot give this one thing: an error, or an answer that is not JSON. No reason to end a
# load of hours
CANNOT_GIVE = (HTTPError, MalformedResponseError)


class DiscogsETL:
    """Base class for Discogs ETL processes.

    This class provides common functionality for extracting, transforming, and loading
    Discogs data, including the database connection and reporting progress.
    """
    def __init__(self, file_db: str, progress: Progress) -> None:
        """Initializes the DiscogsETL class.

        This method sets up the database connection, and where to report progress.
        """
        self.file_db = file_db
        self.progress = progress
        self.db = DBStorage(file_db=file_db)

    def _is_done(self, part: str) -> bool:
        """Checks whether this load has finished a part, before it was stopped.

        Args:
            part (str): The name of the part.

        Returns:
            bool: True if there is nothing left to do for it.
        """
        return self.db.is_value_present(name_table=TABLE_DONE, name_column="part", value=part)

    def _set_done(self, part: str) -> None:
        """Remembers that this load has finished a part.

        Args:
            part (str): The name of the part.
        """
        self.db.store_append(pl.DataFrame([{"part": part}]), name_table=TABLE_DONE)

    def _clear(self, tables: tuple, name_column: str, value: int) -> None:
        """Removes what a load that was stopped halfway has stored of a release or an artist.

        Args:
            tables (tuple): The names of the tables.
            name_column (str): The column with the id.
            value (int): The id.
        """
        for name_table in tables:
            self.db.execute_sql(f"DELETE FROM {name_table} WHERE {name_column} = {int(value)}")

    def _to_frame(self, rows: list, columns: dict) -> pl.DataFrame:
        """Turns rows from Discogs into a DataFrame with the columns of a table.

        Discogs leaves out a field that has no value, so a missing one becomes empty.

        Args:
            rows (list): The rows as dictionaries.
            columns (dict): The name of each field at Discogs, with its column in the table.

        Returns:
            pl.DataFrame: The rows, with only those columns.
        """
        return pl.DataFrame(
            [{column: row.get(field) for field, column in columns.items()} for row in rows],
            infer_schema_length=None,
        )
