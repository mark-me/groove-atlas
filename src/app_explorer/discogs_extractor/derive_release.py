"""Derives the roles in the credits of records."""

import polars as pl

from db_operations import DBStorage

from app_explorer.roles import on_the_record


class DeriveRelease(DBStorage):
    """Derives and stores release-related information.

    This class handles the derivation and storage of release data, including loading release roles
    and processing artist information derived from groups and memberships.
    """
    def __init__(self, file_db: str) -> None:
        """Initializes DeriveRelease with database information.

        This method sets up the database connection for release data derivation.

        Args:
            file_db (str): Path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Processes release data derivations.

        This method loads release roles and processes artist information derived from groups and memberships.
        """
        self._load_release_roles()

    def _load_release_roles(self) -> None:
        """Loads release roles into the 'role' table.

        This method creates and populates the 'role' table with distinct roles from release credits,
        marking specific roles as edges in the artist collaboration network.
        """
        roles = self.read_sql(
            "SELECT DISTINCT role FROM (SELECT role FROM release_credits UNION "
            "SELECT role FROM release_track_artists) WHERE role IS NOT NULL ORDER BY role"
        )["role"].to_list()
        self.drop_table(name_table="role")
        self.execute_sql("CREATE TABLE role (role VARCHAR, as_edge INT)")
        if roles:
            df = pl.DataFrame({"role": roles, "as_edge": [int(bool(on_the_record(r))) for r in roles]})
            self.store_append(df=df, name_table="role")
