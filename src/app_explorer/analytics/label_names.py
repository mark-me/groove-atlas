"""What the labels are called, and which ones some releases are on."""

from app_explorer.missing import SQL_ALBUM
from app_explorer.names import is_label, plain_name
from db_operations import DBStorage

# What a label is called. Discogs can have it in more than one way, such as "DOL" and "Dol": then the most common
SQL_NAMES = """(
    SELECT id_label, name_label FROM release_labels GROUP BY id_label, name_label
    QUALIFY ROW_NUMBER() OVER (PARTITION BY id_label ORDER BY COUNT(*) DESC, name_label) = 1
)"""


def labels_of(db: DBStorage, releases: list | None = None) -> list:
    """The labels in the collection.

    Args:
        db (DBStorage): The database.
        releases (list | None): Only by these releases. None for all.

    Returns:
        list: Those with the most albums first, each with its `id_label`, its `name` and its `qty_albums`.
    """
    only = "" if releases is None else f"WHERE rl.id_release IN ({', '.join(map(str, releases)) or 'NULL'})"
    sql = f"""
        SELECT rl.id_label, name.name_label AS name, COUNT(DISTINCT album.id_album) AS qty_albums
        FROM release_labels rl
        INNER JOIN {SQL_ALBUM} album ON album.id_release = rl.id_release
        INNER JOIN {SQL_NAMES} name ON name.id_label = rl.id_label
        {only}
        GROUP BY rl.id_label, name.name_label
    """
    found = [row | {"name": plain_name(row["name"])} for row in db.read_sql(sql).to_dicts() if is_label(row["id_label"], row["name"])]
    return sorted(found, key=lambda row: (-row["qty_albums"], row["name"].casefold(), row["id_label"]))
