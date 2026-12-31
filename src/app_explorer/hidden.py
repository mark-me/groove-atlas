"""The albums that the owner chose "Not for me" for, in hidden.yml next to the database."""

from pathlib import Path

from app_explorer.choices import AlbumChoices, ChoicesError

REMARK = (
    "# The albums that you chose Not for me for, the last one at the end. Take a line out to bring one back.\n"
    "# What counts is the type and the id at Discogs; the title and the artist are for who reads this.\n"
)


class HiddenError(ChoicesError):
    """The file cannot be used. The text says why."""


_file = AlbumChoices("hidden.yml", REMARK, HiddenError)


def load_hidden(file_db: str) -> list:
    """Reads what is hidden, as it is in the file now.

    Args:
        file_db (str): The database that the file is next to.

    Returns:
        list: The albums, each with a `type`, an `id`, a `title` and who it is `by`, the last hidden
            at the end.

    Raises:
        HiddenError: If the file cannot be opened, or something in it is wrong.
    """
    return _file.load(file_db)


def hidden_keys(file_db: str) -> set:
    """The type and the id of what is hidden. Nothing when the file cannot be used.

    Args:
        file_db (str): The database that the file is next to.
    """
    return _file.keys(file_db)


def hide(file_db: str, album: dict) -> None:
    """Hides an album. One that is hidden already stays where it is in the list.

    Args:
        file_db (str): The database that the file is next to.
        album (dict): Its `type`, `id` and `title`, and who it is `by`.

    Raises:
        HiddenError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    _file.add(file_db, album)


def bring_back(file_db: str, type_album: str, id_album: int) -> None:
    """Hides an album no longer.

    Args:
        file_db (str): The database that the file is next to.
        type_album (str): `master` or `release`.
        id_album (int): Its id at Discogs, among those of that type.

    Raises:
        HiddenError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    _file.take_out(file_db, type_album, id_album)


def hidden_file(file_db: str) -> Path:
    """Where the choices are: next to the database."""
    return _file.file(file_db)
