import polars as pl
from celery import Celery

from db_operations import DBStorage
from log_config import logging

logger = logging.getLogger(__name__)


class DiscogsETL:
    """Base class for Discogs ETL processes.

    This class provides common functionality for extracting, transforming, and loading
    Discogs data, including database connection, Celery app integration, and progress tracking.
    """
    def __init__(self, file_db: str, app_celery: Celery, progress: dict) -> None:
        """Initializes the DiscogsETL class.

        This method sets up the database connection, Celery app, and progress
        dictionary for the ETL process.
        """
        self.file_db = file_db
        self.celery = app_celery
        self.progress = progress
        self.db = DBStorage(file_db=file_db)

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
