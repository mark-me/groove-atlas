"""The search on the first page: artists, records, people and labels together."""

from app_explorer.names import plain_name

from .artists import Artists
from .labels import Labels
from .people import People
from .tuner import Tuner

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


def titled(records: dict, text: str) -> list:
    """The albums with a text in the title of any of their pressings, the best match first.

    Args:
        records (dict): The albums, as `Tuner.records` gives them.
        text (str): The text.
    """
    found = [record for record in records.values() if any(text.lower() in title.lower() for title in record["titles"])]
    return best_first(found, "title", text)


def search(file_db: str, text: str) -> dict | None:
    """Finds the artists, records, people and labels in the collection with a text in their name.

    Args:
        file_db (str): The database.
        text (str): The text.

    Returns:
        dict | None: The `text`, the first `artists`, `records`, `people` and `labels`, and how many there
            are of each: `qty_artists`, `qty_records`, `qty_people` and `qty_labels`. None without a text.
    """
    text = text.strip()
    if not text:
        return None
    # The number of a namesake is not shown, so it does not count as a match either
    artists = [
        artist for artist in Artists(file_db=file_db).search(text)
        if text.lower() in plain_name(artist["name_artist"]).lower()
    ]
    records = titled(Tuner(file_db=file_db).records(), text)
    labels = best_first(Labels(file_db=file_db).named(text), "name", text)
    people = best_first(People(file_db=file_db).named(text), "name_artist", text)
    return {
        "text": text,
        "artists": best_first(artists, "name_artist", text)[:QTY_FOUND],
        "qty_artists": len(artists),
        "records": records[:QTY_FOUND],
        "qty_records": len(records),
        "people": people[:QTY_FOUND],
        "qty_people": len(people),
        "labels": labels[:QTY_FOUND],
        "qty_labels": len(labels),
    }
