"""The labels of which the owner wants to see what they miss, in labels.yml next to the database."""

from app_explorer.choices import Choices, ChoicesError

REMARK = (
    "# The labels of which you chose to see what you miss. Take a line out to stop that.\n"
    "# What counts is the id at Discogs; the name is for who reads this.\n"
)


class LabelsError(ChoicesError):
    """The file cannot be used. The text says why."""


def _check(labels: list) -> list:
    if not isinstance(labels, list):
        raise LabelsError("The file has to be a list, with a line for each label.")
    for number, label in enumerate(labels, start=1):
        if not (isinstance(label, dict) and type(label.get("id")) is int and label["id"] > 0):
            raise LabelsError(f"Label {number} in the list needs a number as its id.")
    return [label | {"name": str(label.get("name") or "?")} for label in labels]


_file = Choices("labels.yml", REMARK, _check, LabelsError)


def chosen_labels(file_db: str) -> list:
    """The ids of the labels that are turned on, the last one at the end.

    Args:
        file_db (str): The database that the file is next to.

    Raises:
        LabelsError: If the file cannot be used.
    """
    return list(dict.fromkeys(label["id"] for label in _file.load(file_db)))


def turn_on(file_db: str, id_label: int, name: str) -> None:
    """Turns a label on. One that is on stays where it is in the list.

    Args:
        file_db (str): The database that the file is next to.
        id_label (int): The id of the label at Discogs.
        name (str): Its name.

    Raises:
        LabelsError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _file.changing(file_db) as labels:
        if id_label not in {label["id"] for label in labels}:
            labels.append({"id": id_label, "name": name})


def turn_off(file_db: str, id_label: int) -> None:
    """Turns a label off.

    Args:
        file_db (str): The database that the file is next to.
        id_label (int): The id of the label at Discogs.

    Raises:
        LabelsError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _file.changing(file_db) as labels:
        labels[:] = [label for label in labels if label["id"] != id_label]
