"""What the ids and names that Discogs gives to artists mean."""

import re

# Discogs' own artist for a compilation, with releases beyond counting and without a page
VARIOUS = 194


def plain_name(name: str | None) -> str:
    """A name without the number that tells namesakes apart at Discogs.

    Args:
        name (str | None): The name as Discogs has it, such as "Max (2)".

    Returns:
        str: The name to show, "?" when there is none.
    """
    return re.sub(r" \(\d+\)$", "", name or "?")
