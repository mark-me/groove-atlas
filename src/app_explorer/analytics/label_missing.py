"""What the page of a label says of the albums on it that are not in the collection."""

from app_explorer.label_choice import LabelsError, chosen_labels
from app_explorer.missing import add_addresses, add_wanted, missing_of_label, with_details
from db_operations import DBStorage

# So many albums at most, and so many of each row at first
QTY_OF_LABEL, QTY_ROW = 200, 12


def label_missing(file_db: str, id_label: int, is_on: bool) -> dict:
    """What the owner misses of a label.

    Args:
        file_db (str): The database.
        id_label (int): The id of the label at Discogs.
        is_on (bool): Whether the owner lets the app ask Wikidata.

    Returns:
        dict: Whether that `is_on`, whether the label `is_chosen`, and why its file cannot be used
            (`problem`, None when it can). For a label that is chosen also whether a load `is_asked`, and
            then `is_known`, `new` and `have`, as `missing_of_label` gives them, with what
            `add_addresses` and `add_wanted` add.
    """
    said = {"is_on": is_on, "is_chosen": False, "problem": None}
    if not is_on:
        return said
    try:
        said["is_chosen"] = id_label in chosen_labels(file_db)
    except LabelsError as e:
        said["problem"] = str(e)
    if not said["is_chosen"]:
        return said
    db = DBStorage(file_db=file_db)
    found = missing_of_label(db, id_label, QTY_OF_LABEL)
    if found is None:
        return said | {"is_asked": False}
    albums = found["new"] + found["have"]
    add_addresses(albums, with_details(db))
    add_wanted(albums, db)
    return said | {"is_asked": True} | found
