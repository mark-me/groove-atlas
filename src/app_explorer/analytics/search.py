"""The search on the first page: artists and records together."""

from app_explorer.names import plain_name

from .artists import Artists
from .collection import Collection

# More than this of each is a long page, while another letter makes it short
QTY_FOUND = 12


def best_first(found: list, name: str, text: str) -> list:
    """Puts what starts with the text first, then what has a word that does, then the rest.

    Args:
        found (list): What was found, in an order that stays among equals.
        name (str): The key of the name that was searched.
        text (str): The text that was searched for.

    Returns:
        list: The same, in the new order.
    """
    text = text.lower()

    def place(item: dict) -> int:
        lower = item[name].lower()
        return 0 if lower.startswith(text) else 1 if f" {text}" in lower else 2

    return sorted(found, key=place)


def search(file_db: str, text: str) -> dict | None:
    """Finds the artists and records in the collection with a text in their name.

    Args:
        file_db (str): The database.
        text (str): The text.

    Returns:
        dict | None: The `text`, the first `artists` and `records`, and how many there are of each:
            `qty_artists` and `qty_records`. None without a text.
    """
    text = text.strip()
    if not text:
        return None
    # The number of a namesake is not shown, so it does not count as a match either
    artists = [
        artist for artist in Artists(file_db=file_db).search(text)
        if text.lower() in plain_name(artist["name_artist"]).lower()
    ]
    # A record that is there twice is one record to open
    records = {item["id_release"]: item for item in Collection(file_db=file_db).search(text)}
    return {
        "text": text,
        "artists": best_first(artists, "name_artist", text)[:QTY_FOUND],
        "qty_artists": len(artists),
        "records": best_first(list(records.values()), "title", text)[:QTY_FOUND],
        "qty_records": len(records),
    }
