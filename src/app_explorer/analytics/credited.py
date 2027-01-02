"""What someone is credited for, in one word for a sentence: what they did the most, on your records or on one album."""

from collections import Counter

from app_explorer.instruments import played
from app_explorer.roles import is_producer, plays, wrote

from .reasons import is_played


def parts_of(role: str) -> list:
    """What someone plays by a role: the instruments, or "plays" when it does not say which. Empty for who does not play."""
    if not plays(role):
        return []
    return [one for one in sorted(played(role)) if is_played(one)] or ["plays"]


def did_most(roles: dict) -> str | None:
    """What someone did the most: an instrument or a voice first, then producing, then writing.

    Args:
        roles (dict): How many times they have each role, as Discogs words it.

    Returns:
        str | None: An instrument, or `producer`, `wrote` or `plays` as `reasons.py` has them. None when it is nothing of these.
    """
    parts, kinds = Counter(), set()
    for role, qty in roles.items():
        parts.update(dict.fromkeys(parts_of(role), qty))
        kinds |= {kind for kind, fits in (("producer", is_producer), ("wrote", wrote)) if fits(role or "")}
    is_known = parts.pop("plays", 0)
    if parts:
        return min(parts, key=lambda part: (-parts[part], part))
    return next((kind for kind in ("producer", "wrote") if kind in kinds), "plays" if is_known else None)


def on_album(credits: list | None) -> dict | None:
    """What someone did on an album, by the credits that Discogs gives with it.

    Args:
        credits (list | None): Of each credit the role and the title of its track, None for one of the whole album.

    Returns:
        dict | None: What they `did`, the `title` of the first track of that, None when it is of the whole album, and on how many tracks (`qty`).
            None when Discogs does not say.
    """
    did = did_most(Counter(role for role, _ in credits or []))
    if did is None:
        return None
    titles = [title for role, title in credits if did_most({role: 1}) == did or did in parts_of(role) or (did == "wrote" and wrote(role))]
    titles = [] if None in titles else list(dict.fromkeys(titles))
    return {"did": did, "title": titles[0] if titles else None, "qty": len(titles)}
