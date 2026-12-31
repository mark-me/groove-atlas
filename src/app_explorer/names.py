"""What the ids and names that Discogs gives to artists mean."""

import re

# Discogs' own artist for a compilation, with releases beyond counting and without a page
VARIOUS = 194
# Ids that stand for nobody in particular: a name without an artist at Discogs (0), "Various", "Unknown
# Artist" and "No Artist". The same one on two records says nothing about those records, and fetching all
# that is by one would never end. In a query: `NOT IN {NOBODY}`
NOBODY = (0, VARIOUS, 355, 118760)


def plain_name(name: str | None) -> str:
    """A name without the number that tells namesakes apart at Discogs.

    For showing it: in the database a name is as Discogs has it.

    Args:
        name (str | None): The name as Discogs has it, such as "Max (2)", or several in one
            text, such as "Max (2) & Ann".

    Returns:
        str: The name to show, "?" when there is none.
    """
    return re.sub(r" \(\d+\)", "", name or "?")


def name_without_page(id_artist: int) -> str:
    """What to call an artist that Discogs could not give, and that has no name and no page here.

    Args:
        id_artist (int): The artist. "Various" never has a page.
    """
    return "Various" if id_artist == VARIOUS else "Unknown artist"


def is_label(id_label: int | None, name: str | None) -> bool:
    """Whether this is a label. "Not On Label" is what Discogs has for a record without one, also with a name behind it.

    Args:
        id_label (int | None): Its id at Discogs.
        name (str | None): Its name there.
    """
    return bool(id_label and name) and not name.casefold().startswith("not on label")


def number_at_label(catno: str | None) -> str | None:
    """The number that a label gave a record. Discogs writes "none" for a record without one.

    Args:
        catno (str | None): The number as Discogs has it.
    """
    return None if (catno or "none").casefold() == "none" else catno


def called(text: str, names: dict) -> list:
    """Who is meant by a name.

    Args:
        text (str): The name, or words of it.
        names (dict): The names to look in, by id.

    Returns:
        list: The ids of who is called exactly that; otherwise of those with every word in their name.
    """
    text = text.strip().casefold()
    if not text:
        return []
    names = {id_: name.casefold() for id_, name in names.items()}
    exactly = [id_ for id_, name in names.items() if name == text]
    return exactly or [id_ for id_, name in names.items() if all(word in name for word in text.split())]
