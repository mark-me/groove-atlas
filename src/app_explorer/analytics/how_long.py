"""Records that fit the time there is, by how long their tracks are."""

import random
from collections import defaultdict

from db_operations import DBStorage

from app_explorer.discogs_extractor.albums import Albums

from .keep import keep
from .tuner import records_of
from .turntable import seconds_of, side_of

# The times to choose from, by what they are called in the address: how many minutes, and the name on the button
SIDE = "side"
TIMES = {
    SIDE: (20, "One side"), "30": (30, "Half an hour"), "45": (45, "Three quarters"), "60": (60, "An hour"), "75": (75, "An hour and a quarter"),
}
# The one it opens with, as most albums are about as long
FIRST = "45"
# A record is at most so many seconds shorter than the time, and never longer
SHORTER = 5 * 60
QTY_SHOWN = 3


def lengths(tracks: list) -> dict | None:
    """How long a record takes, and each of its sides.

    Args:
        tracks (list): The position and the duration of each of its tracks, as Discogs has them. Without a position it is
            a heading, unless no track has any.

    Returns:
        dict | None: The `seconds` of all of it, and those of its `sides` by their name, such as "side A". Those are empty when
            the tracks are not numbered by side. None when the length of a track is not known.
    """
    tracks = [((position or "").strip(), duration) for position, duration in tracks]
    if any(position for position, _ in tracks):
        tracks = [track for track in tracks if track[0]]
    known = [(side_of(position), seconds_of(duration)) for position, duration in tracks]
    if not known or not all(seconds for _, seconds in known):
        return None
    sides = defaultdict(int)
    for name, seconds in known:
        sides[name] += seconds
    by_side = len(sides) > 1 and all(name and name.startswith("side ") for name in sides)
    return {"seconds": sum(sides.values()), "sides": dict(sides) if by_side else {}}


def fits(seconds: int, minutes: int) -> bool:
    """Whether music fits a time: it is a little shorter at most, and never longer."""
    return minutes * 60 - SHORTER <= seconds <= minutes * 60


class HowLong(DBStorage):
    """Finds the records of the collection that fit a time. An album is there once, as the pressing the owner has."""

    def are_there(self) -> bool:
        """Whether there is a time that any record fits."""
        return bool(self.times())

    def times(self) -> dict:
        """The times that any record fits: the name of each, by what it is called in the address."""
        return {time: name for time, (_, name) in TIMES.items() if self._fitting(time)}

    def three(self, time: str, not_these: set) -> dict:
        """Three records at random that fit a time, by three artists.

        Args:
            time (str): One of `TIMES`.
            not_these (set): The releases to leave out as long as there are others.

        Returns:
            dict: The `records`, the shortest first, each as `Tuner.records` gives it with the `id_release` of the pressing,
                how many `minutes` it takes, and the name of the `side`, or how many sides there are (`qty_sides`), 0 when that
                is not known. How many albums fit (`qty`), whether there are others (`has_others`), and how many there are
                of which not every length is known (`qty_unknown`), of how many (`qty_all`).
        """
        found = self._fitting(time)
        order = random.sample(found, len(found))
        order.sort(key=lambda album: album["id_release"] in not_these)
        chosen, by = [], set()
        for album in order:
            # Those by various artists are by nobody, and one of them is enough
            artists = album["artists"] or {None}
            if len(chosen) < QTY_SHOWN and not artists & by:
                chosen.append(self._shown(album, time))
                by |= artists
        known = self._known()
        return {
            "records": sorted(chosen, key=lambda record: record["minutes"]), "qty": len(found), "has_others": len(found) > len(chosen),
            "qty_unknown": known["qty_all"] - len(known["albums"]), "qty_all": known["qty_all"],
        }

    def _shown(self, album: dict, time: str) -> dict:
        """What the page shows of an album. Of its sides that fit it is one at random."""
        side, seconds = None, album["seconds"]
        if time == SIDE:
            side, seconds = random.choice([(name, long) for name, long in album["sides"].items() if fits(long, TIMES[SIDE][0])])
        return records_of(self.file_db)[album["id_first"]] | {
            "id_release": album["id_release"], "minutes": round(seconds / 60), "side": side, "qty_sides": len(album["sides"]),
        }

    def _fitting(self, time: str) -> list:
        """The albums that fit a time, of which one side does for `SIDE`."""
        minutes = TIMES[time][0]
        return [
            album for album in self._known()["albums"]
            if any(fits(long, minutes) for long in (album["sides"].values() if time == SIDE else [album["seconds"]]))
        ]

    def _known(self) -> dict:
        return keep("how long", self.file_db, self._read)

    def _read(self) -> dict:
        """The `albums` of which a pressing has every length, and how many there are in all (`qty_all`)."""
        albums, tracks = Albums(file_db=self.file_db), defaultdict(list)
        for id_release, position, duration in self.read_sql("SELECT id_release, position, duration FROM release_tracks ORDER BY rowid").iter_rows():
            tracks[id_release].append((position, duration))
        leaders, found = albums.leaders(), {}
        # In the order in which they were added, so the first with every length counts
        for id_release, album in albums.album_of.items():
            if album not in found and (long := lengths(tracks[id_release])):
                found[album] = long | {"id_release": id_release, "id_first": albums.first[album], "artists": leaders.get(album, set())}
        return {"albums": list(found.values()), "qty_all": len(albums.first)}
