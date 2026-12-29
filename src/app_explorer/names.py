"""What the ids and names that Discogs gives to artists mean."""

import re

# Discogs' own artist for a compilation, with releases beyond counting and without a page
VARIOUS = 194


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
