"""The sets of the owner and of the guests: tracks to play after each other, in sets.yml next to the database."""

import re
from collections.abc import Callable

from app_explorer.choices import TYPES, Choices, ChoicesError

REMARK = (
    "# Your sets, the one you changed last at the end, each with its tracks in the order you play them.\n"
    "# What counts for a track is the type and the id of its record at Discogs, and its title. The rest is for when that\n"
    "# record has left your collection. A set with guests: true was made by a guest, and is one that guests can change.\n"
)
NAME, STARTS = "My set", "20:00"
# What a track has besides its `key`, and what that has to be
_TRACK = {"type": str, "id": int, "title": str, "position": str, "seconds": int, "is_estimate": bool, "record": str, "by": str}
_TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
MOST_LETTERS = 80


class SetsError(ChoicesError):
    """The file cannot be used. The text says why."""


class GoneError(LookupError):
    """The set or the track is not there any more, as it was taken out in another window."""


class NotYoursError(Exception):
    """A guest wants to change a set of the owner."""


def is_time(text: str | None) -> bool:
    """Whether this is a time of the day, such as "20:30"."""
    return bool(_TIME.fullmatch(text or ""))


def _check(sets: list) -> list:
    if not isinstance(sets, list):
        raise SetsError("The file has to be a list of sets.")
    found = []
    for number, one in enumerate(sets, start=1):
        if not (isinstance(one, dict) and type(one.get("id")) is int and isinstance(one.get("tracks", []), list)):
            raise SetsError(f"Set {number} needs a number as its id, and a list of tracks.")
        # YAML reads 20:30 without quotes as a number
        starts = one.get("starts")
        if type(starts) is int and 0 <= starts < 1440:
            starts = f"{starts // 60:02}:{starts % 60:02}"
        found.append({
            "id": one["id"], "name": str(one.get("name") or NAME), "starts": starts if isinstance(starts, str) and is_time(starts) else STARTS,
            "others": one.get("others") is True, "guests": one.get("guests") is True, "tracks": [_checked(track, number, place) for place, track in enumerate(one.get("tracks", []), start=1)],
        })
    if len({one["id"] for one in found}) < len(found):
        raise SetsError("Two sets have the same id.")
    for number, one in enumerate(found, start=1):
        if len({track["key"] for track in one["tracks"]}) < len(one["tracks"]):
            raise SetsError(f"Two tracks of set {number} have the same key.")
    return found


def _checked(track: dict, number: int, place: int) -> dict:
    if not (isinstance(track, dict) and track.get("type") in TYPES and type(track.get("id")) is int and type(track.get("key")) is int):
        raise SetsError(f"Track {place} of set {number} needs a type, master or release, and a number as its id and its key.")
    seconds = track.get("seconds")
    return {
        "key": track["key"], "type": track["type"], "id": track["id"], "title": str(track.get("title") or "?"), "position": str(track.get("position") or ""),
        "seconds": seconds if type(seconds) is int and seconds > 0 else None, "is_estimate": track.get("is_estimate") is True,
        "record": str(track.get("record") or "?"), "by": str(track.get("by") or "?"),
    }


_file = Choices("sets.yml", REMARK, _check, SetsError)

# The one that changed last at the end. SetsError says what is wrong
load_sets = _file.load


def set_of(file_db: str, id_set: int) -> dict:
    """One set. GoneError when there is none with this id, SetsError when the file cannot be used."""
    return _find(load_sets(file_db), id_set)


def check_whose(one: dict, guests: bool) -> None:
    """NotYoursError when a guest (`guests`) cannot change this set, as a guest only does so with those that guests made."""
    if guests and not one["guests"]:
        raise NotYoursError("This set is not of a guest, so nothing has changed.")


# Of each change `guests` says whether a guest makes it. NotYoursError when they cannot, and then the file is as it was


def new_set(file_db: str, guests: bool, name: str = NAME) -> int:
    """Makes an empty set, and gives its id."""
    with _file.changing(file_db) as sets:
        sets.append(_empty(sets, name, guests))
        return sets[-1]["id"]


def delete_set(file_db: str, guests: bool, id_set: int) -> None:
    """Takes a set out, with its tracks."""
    with _file.changing(file_db) as sets:
        sets.remove(_to_change(sets, id_set, guests))


def change_about(file_db: str, guests: bool, id_set: int, **changed) -> None:
    """Changes the `name`, when it `starts` or whether records of `others` can be in it. An empty name or no time leaves it as it was."""
    if "name" in changed and not (changed["name"] or "").strip() or "starts" in changed and not is_time(changed["starts"]):
        return
    if "name" in changed:
        changed["name"] = " ".join(changed["name"].split())[:MOST_LETTERS]
    _change(file_db, guests, id_set, lambda one: one | changed)


def add_track(file_db: str, guests: bool, id_set: int | None, track: dict, name: str = NAME, before: int | None = None, instead_of: int | None = None) -> int:
    """Puts a track in a set.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether a guest does it. A new set is then one of guests.
        id_set (int | None): The set, None for a new one.
        track (dict): What `_TRACK` names.
        name (str): What a new set is called.
        before (int | None): The key of the track it goes before. Without it the track comes last.
        instead_of (int | None): The key of the track whose place it takes.

    Returns:
        int: The id of the set.

    Raises:
        GoneError: If that set or track is not there any more.
        NotYoursError: If a guest wants to put it in a set of the owner.
        SetsError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    track = {name_: track[name_] for name_ in _TRACK}

    def put(one: dict) -> dict:
        tracks = list(one["tracks"])
        if instead_of is not None:
            place = _place(tracks, instead_of)
            # Its own key, so what is open in another window still means this one
            tracks[place] = {"key": instead_of} | track
        else:
            place = len(tracks) if before is None else _place(tracks, before)
            tracks.insert(place, {"key": max((other["key"] for other in tracks), default=0) + 1} | track)
        return one | {"tracks": tracks}

    with _file.changing(file_db) as sets:
        if id_set is None:
            sets.append(_empty(sets, name, guests))
            id_set = sets[-1]["id"]
        _put(sets, guests, id_set, put)
    return id_set


def take_out(file_db: str, guests: bool, id_set: int, key: int) -> None:
    """Takes a track out of a set."""

    def without(one: dict) -> dict:
        _place(one["tracks"], key)
        return one | {"tracks": [track for track in one["tracks"] if track["key"] != key]}

    _change(file_db, guests, id_set, without)


def move(file_db: str, guests: bool, id_set: int, key: int, to: int) -> None:
    """Moves a track to a place in the order, from 0. Past an end it becomes the first or the last."""

    def moved(one: dict) -> dict:
        tracks = list(one["tracks"])
        track = tracks.pop(_place(tracks, key))
        tracks.insert(max(0, to), track)
        return one | {"tracks": tracks}

    _change(file_db, guests, id_set, moved)


def same_track(one: dict, other: dict) -> bool:
    """Whether two tracks are the same one of the same record."""
    return all(one[name] == other[name] for name in ("type", "id", "position", "title"))


def _empty(sets: list, name: str, guests: bool) -> dict:
    return {"id": max((one["id"] for one in sets), default=0) + 1, "name": name, "starts": STARTS, "others": False, "guests": guests, "tracks": []}


def _find(sets: list, id_set: int) -> dict:
    found = next((one for one in sets if one["id"] == id_set), None)
    if found is None:
        raise GoneError("This set is not there any more.")
    return found


def _to_change(sets: list, id_set: int, guests: bool) -> dict:
    found = _find(sets, id_set)
    check_whose(found, guests)
    return found


def _place(tracks: list, key: int) -> int:
    place = next((place for place, track in enumerate(tracks) if track["key"] == key), None)
    if place is None:
        raise GoneError("This track is not in the set any more.")
    return place


def _change(file_db: str, guests: bool, id_set: int, change: Callable[[dict], dict]) -> None:
    with _file.changing(file_db) as sets:
        _put(sets, guests, id_set, change)


def _put(sets: list, guests: bool, id_set: int, change: Callable[[dict], dict]) -> None:
    """Changes a set, and puts it at the end as the last one. In a new dict: what was read is kept for the other pages."""
    one = _to_change(sets, id_set, guests)
    after = change(one)
    if after != one:
        sets.remove(one)
        sets.append(after)
