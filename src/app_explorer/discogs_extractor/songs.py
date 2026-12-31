"""Which tracks are the same song: by their title and who wrote them."""

import re
from collections import Counter, defaultdict

# As `folded` gives a title. What no song is called, or so many are that it says nothing
_NO_SONG = re.compile(
    r"(untitled|(band )?introductions?|intro|outro|interlude|prelude|prologue|epilogue|overture|finale|reprise|coda|instrumental"
    r"|bonus|bonus (tracks?|beats|disc|cd|dvd)|(hidden|blank|no|silent) track|silence|applause|encore|credits|theme|main title|medley"
    r"|(track|part|side|take|version|no) ?(one|two|three|four|[a-d])?|\d{0,2})( \d+)?|medley .*"
)
_IN_BRACKETS = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")
_BETWEEN_NAMES = re.compile(r"\s*(?:&|/|,|;|\+|\band\b)\s*", re.IGNORECASE)
_AFTER_A_NAME = {"jr", "sr", "ii", "iii", "iv"}


def bare_title(title: str | None) -> str:
    """A title without what is in brackets, such as "(Live)", unless nothing else is left."""
    before, bare = None, title or ""
    while bare != before:
        before, bare = bare, _IN_BRACKETS.sub(" ", bare)
    return bare.strip() or (title or "").strip()


def is_song(words: str) -> bool:
    """Whether a title, as `folded` gives it, says which song it is."""
    return any(letter.isalnum() for letter in words) and not _NO_SONG.fullmatch(words)


def single_names(name: str) -> list:
    """The names in one of Discogs, which can be of a pair.

    "Rodgers & Hart" are two last names, "Holland-Dozier-Holland" as well, and "George & Ira Gershwin" are
    one: a first name by itself says nothing.

    Args:
        name (str): The name, as it is shown.
    """
    parts = [part for part in _BETWEEN_NAMES.split(name) if part and part.strip(". ").casefold() not in _AFTER_A_NAME]
    if len(parts) == 1:
        # Between names, and not in one, as in "Jean-Jacques Goldman"
        divided = [part.strip() for part in name.split("-") if part.strip()]
        if " " not in name or all(" " in part for part in divided):
            parts = divided
    whole = [part for part in parts if " " in part]
    return whole or parts


def last_names(name: str, words: dict) -> set:
    """The last names in a name of Discogs, as they are compared.

    Args:
        name (str): The name, as it is shown.
        words (dict): What `folded` gives for each of its `single_names`.
    """
    found = set()
    for one in single_names(name):
        parts = words[one].split()
        while len(parts) > 1 and parts[-1] in _AFTER_A_NAME:
            parts.pop()
        found.update(parts[-1:])
    return found


def divide(versions: dict) -> tuple[list, set]:
    """Divides the albums that have a title over the songs with that title.

    Args:
        versions (dict): Per album the last names of who wrote it there, empty when that is not known.

    Returns:
        tuple[list, set]: The songs, each a set of albums that a writer ties together, the most albums
            first. And the albums of which the writer is not known, that belong to none of those by themselves.
    """
    songs = []
    for album, writers in sorted(versions.items()):
        if not writers:
            continue
        tied = [song for song in songs if song[1] & writers]
        songs = [song for song in songs if not song[1] & writers]
        songs.append(({album}.union(*(song[0] for song in tied)), writers.union(*(song[1] for song in tied))))
    songs = sorted((song[0] for song in songs), key=lambda song: (-len(song), min(song)))
    return songs, {album for album, writers in versions.items() if not writers}


def others(albums: set, leaders: dict) -> dict:
    """How many of these albums are by others, for each of them.

    Args:
        albums (set): The albums that have a song.
        leaders (dict): Per album who it is by, where a group and the one it is named after are the same.
    """
    by = defaultdict(set)
    for album in albums:
        for artist in leaders[album]:
            by[artist].add(album)
    return {album: len(albums - set().union(*(by[artist] for artist in leaders[album]))) for album in albums}


def names_of(names: Counter, words: dict) -> list:
    """Who wrote a song, each once.

    Args:
        names (Counter): On how many albums each name of Discogs is, also those of pairs.
        words (dict): What `folded` gives for each of their `single_names`.

    Returns:
        list: The names of one person, the one on the most albums first, and of pairs only who is not among them.
    """
    ordered = sorted(names, key=lambda name: (-names[name], name))
    shown = [name for name in ordered if single_names(name) == [name] and " " in name]
    has = set().union(*(last_names(name, words) for name in shown))
    # The largest group first, as it can have all of the others
    for name in sorted(ordered, key=lambda name: -len(last_names(name, words))):
        found = last_names(name, words)
        if not found & has:
            shown.append(name)
        else:
            shown.extend(one for one in single_names(name) if not last_names(one, words) & has)
        has |= found
    return shown
