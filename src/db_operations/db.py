"""The connections to the DuckDB files, and the operations on them."""

import gc
import os
import threading
import warnings
from collections import defaultdict
import polars as pl
from sqlalchemy import Engine, create_engine, text

# While one join hands a filter to the scan of a table, DuckDB can read that filter in another thread,
# without a lock. Now and then that ends a query with an internal error, and then the database
# refuses everything until the process is started again. Queries give the same without these filters.
CONFIG = {"disabled_optimizers": "join_filter_pushdown"}

# Advice of DuckDB about speed, with each query. Polars chooses how it reads, not the app.
warnings.filterwarnings("ignore", message="Arrow output on a DB-API result", category=UserWarning)

# The open databases: per file its engine, and which file on disk that was
_engines: dict[str, tuple[Engine, int | None]] = {}
# One at a time opens or closes a file
_opening = threading.RLock()


def _file_id(file_db: str) -> int | None:
    return os.stat(file_db).st_ino if os.path.exists(file_db) else None


def _get_engine(file_db: str) -> Engine:
    """Gives the engine for a database file, shared as opening a file for each query is slow.

    When a load has put a new file in place, the old one is closed and the new one opened. Not while something still
    reads the old one: DuckDB has one database per path in a process, and would open that one again under the new name.
    Until then everyone gets the old one.

    Args:
        file_db (str): The path to the DuckDB database file.

    Returns:
        Engine: The engine.
    """
    with _opening:
        if file_db in _engines:
            engine, file_id = _engines[file_db]
            if file_id == _file_id(file_db) or engine.pool.checkedout():
                return engine
            close_database(file_db)
        # Before it is opened: when another takes its place in between, the next one who asks sees that
        file_id = _file_id(file_db)
        engine = create_engine(f"duckdb:///{file_db}", connect_args={"config": CONFIG})
        with engine.connect():  # Makes the file when it is not there yet
            pass
        _engines[file_db] = (engine, file_id or _file_id(file_db))
        return engine


def opened_file(file_db: str) -> int | None:
    """Tells which file on disk is read under this name, which can be the one from before a load for a moment.

    Args:
        file_db (str): The path to the DuckDB database file.

    Returns:
        int | None: The number of the file, None when there is none.
    """
    if not os.path.exists(file_db):
        return None
    with _opening:
        _get_engine(file_db)
        return _engines[file_db][1]


def close_database(file_db: str) -> None:
    """Closes a database file, which writes everything to it, so it can be moved or removed.

    Args:
        file_db (str): The path to the DuckDB database file.
    """
    with _opening:
        if file_db in _engines:
            engine, _ = _engines.pop(file_db)
            engine.dispose()
            # A connection that nobody uses any more keeps the file open until Python clears it away
            del engine
            gc.collect()


class DBStorage:
    """Provides methods for interacting with a DuckDB database.

    This class simplifies common database operations such as creating views, executing SQL queries,
    reading and writing data, checking for table/column existence, and managing database schemas.
    """
    def __init__(self, file_db, schema: str = "main") -> None:
        """Initializes a DBStorage instance.

        Args:
            file_db: The path to the DuckDB database file.
            schema (str, optional): The database schema to use. Defaults to "main".
        """
        self.file_db = file_db
        self.schema = schema
        _get_engine(file_db)

    @property
    def engine(self) -> Engine:
        """The open database. Asked for each time, as one that is kept would hold on to the file from before a load."""
        return _get_engine(self.file_db)

    def create_view(self, name_view: str, sql_definition: str) -> None:
        """Creates a database view.

        This method creates a new view in the database with the specified name and SQL definition.

        Args:
            name_view (str): The name of the view to create.
            sql_definition (str): The SQL query that defines the view.
        """
        sql = text(f"CREATE VIEW {self.schema}.{name_view} AS {sql_definition};")
        with self.engine.connect() as con:
            con.execute(sql)
            con.commit()

    def drop_view(self, name_view: str) -> None:
        """Drops a database view if it exists.

        Args:
            name_view (str): The name of the view to drop.
        """
        sql = text(f"DROP VIEW IF EXISTS {self.schema}.{name_view};")
        with self.engine.connect() as con:
            con.execute(sql)
            con.commit()

    def execute_sql(self, sql: str) -> None:
        """Executes a SQL query.

        This method executes a given SQL query against the database that doesn't return data.

        Args:
            sql (str): The SQL query to execute.
        """
        sql = text(sql)
        with self.engine.connect() as con:
            con.execute(sql)
            con.commit()

    def execute_sql_file(self, file_name: str) -> None:
        """Executes a SQL file.

        This method reads and executes a SQL query from the specified file against the database and doesn't return data.

        Args:
            file_name (str): The path to the SQL file.
        """
        with open(file_name) as sql_file:
            sql = text(sql_file.read())
        with self.engine.connect() as con:
            con.execute(sql)
            con.commit()

    def table_exists(self, name_table: str) -> bool:
        """Checks if a table exists in the database.

        Args:
            name_table (str): The name of the table to check.

        Returns:
            bool: True if the table exists, False otherwise.
        """
        sql = f"SELECT count(name) AS is_present FROM sqlite_master WHERE type='table' AND name='{name_table}'"
        with self.engine.connect() as con:
            df = pl.read_database(sql, connection=con)
        does_exist = df.item(0, 0) > 0
        return does_exist

    def columns(self, name_table: str) -> list:
        """The names of the columns of a table.

        Args:
            name_table (str): The name of the table.

        Returns:
            list: The names, in their order.
        """
        with self.engine.connect() as con:
            return pl.read_database(f"PRAGMA table_info({name_table})", connection=con)["name"].to_list()

    def column_exists(self, name_table: str, name_column: str) -> bool:
        """Checks if a column exists in a table.

        Args:
            name_table (str): The name of the table.
            name_column (str): The name of the column.

        Returns:
            bool: True if the column exists, False otherwise.
        """
        return name_column in self.columns(name_table)

    def column_add(self, name_table: str, name_column: str, type_data: str) -> None:
        """Adds a column to a table if it doesn't exist.

        Args:
            name_table (str): The name of the table.
            name_column (str): The name of the column to add.
            type_data (str): The data type of the column.
        """
        if not self.column_exists(name_table=name_table, name_column=name_column):
            sql = text(f"ALTER TABLE {name_table} ADD COLUMN {name_column} {type_data}")
            with self.engine.connect() as con:
                con.execute(sql)
                con.commit()

    def view_exists(self, name_view: str) -> bool:
        """Checks if a view exists in the database.

        Args:
            name_view (str): The name of the view to check.

        Returns:
            bool: True if the view exists, False otherwise.
        """
        sql = f"SELECT count(name) FROM sqlite_master WHERE type='view' AND name='{name_view}'"
        with self.engine.connect() as con:
            df = pl.read_database(sql, connection=con)
        does_exist = not df.is_empty()
        return does_exist

    def drop_table(self, name_table: str) -> None:
        """Drops a table from the database if it exists.

        Args:
            name_table (str): The name of the table to drop.
        """
        if self.table_exists(name_table):
            sql = text(f"DROP TABLE {name_table};")
            with self.engine.connect() as con:
                con.execute(sql)
                con.commit()

    def store_replace(self, df: pl.DataFrame, name_table: str) -> None:
        """Stores a DataFrame into a table, replacing the existing table.

        Args:
            df (pl.DataFrame): The DataFrame to store.
            name_table (str): The name of the table to store the data in.
        """
        with self.engine.connect() as con:
            df.write_database(table_name=name_table, connection=con, if_table_exists="replace")

    def store_append(self, df: pl.DataFrame, name_table: str) -> None:
        """Stores a DataFrame into a table, appending to existing data.

        Args:
            df (pl.DataFrame): The DataFrame to store.
            name_table (str): The name of the table to store the data in.
        """
        with self.engine.connect() as con:
            df.write_database(table_name=name_table, connection=con, if_table_exists="append")

    def store_rows(self, name_table: str, columns: dict, rows: list) -> None:
        """Makes a table anew with these rows, in the place of what was there.

        Args:
            name_table (str): The name of the table.
            columns (dict): The type of each column, by its name.
            rows (list): The rows, with a value for each column.
        """
        self.drop_table(name_table=name_table)
        self.execute_sql(f"CREATE TABLE {name_table} ({', '.join(f'{name} {type_}' for name, type_ in columns.items())})")
        if rows:
            df = pl.DataFrame(rows, schema=list(columns), orient="row", infer_schema_length=None)
            self.store_append(df=df, name_table=name_table)

    def replace_all(self, df: pl.DataFrame | None, name_table: str) -> None:
        """Puts new rows in the place of all that a table has, all of it or nothing.

        Args:
            df (pl.DataFrame | None): The new rows, or None when there are none.
            name_table (str): The name of the table, which has to be there.
        """
        with self.engine.begin() as con:
            con.execute(text(f"DELETE FROM {name_table}"))
            if df is not None:
                df.write_database(table_name=name_table, connection=con, if_table_exists="append")

    def replace_rows(
        self, df: pl.DataFrame | None, name_table: str, name_column: str, value: int | list
    ) -> None:
        """Puts new rows in the place of those with a value in a column, all of it or nothing.

        Args:
            df (pl.DataFrame | None): The new rows, or None when there are none.
            name_table (str): The name of the table.
            name_column (str): The column that tells which rows go.
            value (int | list): Its value in those rows, or several.
        """
        values = ", ".join(str(int(one)) for one in (value if isinstance(value, list) else [value]))
        with self.engine.begin() as con:
            con.execute(text(f"DELETE FROM {name_table} WHERE {name_column} IN ({values or 'NULL'})"))
            if df is not None:
                df.write_database(table_name=name_table, connection=con, if_table_exists="append")

    def read_view(self, name_view: str) -> pl.DataFrame:
        """Reads data from a database view.

        Args:
            name_view (str): The name of the view to read.

        Returns:
            pl.DataFrame: A DataFrame containing the data from the view.
        """
        return self.read_table(name_table=name_view)

    def read_table(self, name_table: str) -> pl.DataFrame:
        """Reads data from a database table.

        Args:
            name_table (str): The name of the table to read.

        Returns:
            pl.DataFrame: A DataFrame containing the data from the table.
        """
        sql = f"SELECT * FROM {name_table}"
        with self.engine.connect() as con:
            df = pl.read_database(sql, connection=con)
        return df

    def read_sql(self, sql: str, **parameters) -> pl.DataFrame:
        """Reads data from the database using a SQL query.

        Args:
            sql (str): The SQL query to execute.
            **parameters: The value of each `:name` in the query. Text from a user goes in here,
                never into the query itself.

        Returns:
            pl.DataFrame: A DataFrame containing the results of the query.
        """
        with self.engine.connect() as con:
            df = pl.read_database(
                sql, connection=con, execute_options={"parameters": parameters}
            )
        return df

    def is_value_present(self, name_table: str, name_column: str, value: str) -> bool:
        """Checks if a value exists in a specific column of a table.

        Args:
            name_table (str): The name of the table.
            name_column (str): The name of the column.
            value (str): The value to check for.

        Returns:
            bool: True if the value is present, False otherwise.
        """
        is_present = False
        if self.table_exists(name_table=name_table):
            if isinstance(value, str):
                sql = f"SELECT COUNT(*) AS qty_present FROM {name_table} WHERE {name_column}='{value}'"
            elif isinstance(value, int):
                sql = f"SELECT COUNT(*) AS qty_present FROM {name_table} WHERE {name_column}={value}"
            with self.engine.connect() as con:
                df = pl.read_database(sql, connection=con)
            is_present = df.item(0, 0) > 0
        return is_present

    def _dicts_to_dict(self, key_field: str, lst_dicts: list) -> dict:
        """Converts a list of dictionaries to a dictionary of lists, grouped by a key field.

        Args:
            key_field (str): The field to group the dictionaries by.
            lst_dicts (list): The list of dictionaries to convert.

        Returns:
            dict: A dictionary where keys are the unique values of the key field and values
                are lists of dictionaries with that key value.
        """
        dict_results = defaultdict(list)
        for entry in lst_dicts:
            key_value = entry[key_field]
            del entry[key_field]
            dict_results[key_value].append(entry)
        # Convert defaultdict to a regular dict
        dict_results = dict(dict_results)
        return dict_results
