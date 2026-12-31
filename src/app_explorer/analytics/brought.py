"""What each album brought to the collection, compared with everything that was there before it.

**Just in** on the first page asks it of one album, and `year_in_records` of a year.
"""

import datetime as dt
from collections import Counter

from app_explorer.discogs_extractor.albums import Albums

from .growth import ENTERED, Added
from .keep import keep
from .releases import Release

# What came in so many days is new, and so many albums are shown: in sight, and in all
DAYS, QTY_JUST_IN, QTY_ALL = 30, 3, 12


class Brought:
    """The albums in the order in which they came, and what was the first of its kind.

    An album has its number of `Albums`: a lower one came earlier. So what came before an album, or before
    a year, is all below a number.

    Attributes:
        albums (Albums): The albums, with their styles, their artists and the names.
        players (dict): Who plays or sings on each album, its artists included.
        leaders (dict): The artists of each album, where a group named after a member counts as that member.
        day (dict): The day that the first copy of each album was added, without those of which it is not known.
        entered (set): The days on which so many records were added that they were entered, not bought.
    """

    def __init__(self, file_db: str) -> None:
        """Reads the albums.

        Args:
            file_db (str): The database.
        """
        self.albums = Albums(file_db=file_db)
        self.players, self.leaders = self.albums.players(), self.albums.leaders()
        # Who each artist counts as, itself or the member that a group is named after
        everyone = {artist for by in self.albums.artists.values() for artist in by}
        self._counts_as = self.albums.leaders({artist: {artist} for artist in everyone})
        added = Added(file_db)
        self.day = {}
        for id_release, day in added.first_days().items():
            album = self.albums.album_of[id_release]
            self.day[album] = min(day, self.day.get(album, day))
        self.entered = {day for day, qty in Counter(added.days()).items() if qty >= ENTERED}
        self._first_style = _first(self.albums.styles)
        self._first_by = _first(self.leaders)
        self._on = {}
        for album, people in self.players.items():
            for person in people:
                self._on.setdefault(person, set()).add(album)

    def new_styles(self, album: int, before: int | None = None) -> list:
        """The styles of an album that no album below `before` has: its own number, unless it says otherwise."""
        before = album if before is None else before
        return sorted(style for style in self.albums.styles.get(album, ()) if self._first_style[style] >= before)

    def new_artists(self, album: int, before: int | None = None) -> list:
        """The artists of an album of whom there was nothing below `before`, by id. "Various" is never one.

        A group named after someone you had something by is not new either.
        """
        before = album if before is None else before
        heads = {head for head in self.leaders.get(album, ()) if self._first_by[head] >= before}
        by = self.albums.artists.get(album, set())
        return sorted((artist for artist in by if self._counts_as[artist] & heads), key=self._by_name)

    def known_player(self, album: int) -> tuple[int, int] | None:
        """Someone who plays on an album and on an earlier one by others.

        Returns:
            tuple[int, int] | None: The id of the one on the most albums by others, and on how many that is.
                The artists of the album itself do not count, as it says already that they are on it.
        """
        heads = self.leaders.get(album, set())
        found = []
        for person in self.players.get(album, set()) - heads - self.albums.artists.get(album, set()):
            by_others = [other for other in self._on[person] - {album} if not self.leaders.get(other, set()) & heads]
            if any(other < album for other in by_others):
                found.append((person, len(by_others)))
        return min(found, key=lambda one: (-one[1], self._by_name(one[0])), default=None)

    def _by_name(self, person: int) -> tuple:
        return self.albums.names.get(person, "").casefold(), person


def brought_of(file_db: str) -> Brought:
    """The albums with what they brought, kept until the collection changes. For who reads it only."""
    return keep("brought", file_db, lambda: Brought(file_db))


def _first(having: dict) -> dict:
    """Per thing that albums have, the lowest number of an album with it."""
    found = {}
    for album in sorted(having):
        for one in having[album]:
            found.setdefault(one, album)
    return found


def just_in(file_db: str, records: dict, day: dt.date) -> list:
    """The newest albums, each with one sentence about what it brought.

    Args:
        file_db (str): The database.
        records (dict): The collection, as `Tuner.records` gives it.
        day (dt.date): The day.

    Returns:
        list: The records, the newest first, each with what it `brought`: the first of `styles` that are new,
            `artists` that are new, a `player` with the number of albums by others (`qty`), and the record it is
            `close` to with the day that has been there `since`. The others are not in it, and without any it is
            empty.
    """
    return keep("just_in", file_db, lambda: _just_in(file_db, records, day), day)


def _just_in(file_db: str, records: dict, day: dt.date) -> list:
    # Most days there is nothing, and then the albums do not have to be read
    since = day - dt.timedelta(DAYS)
    if not any(since <= one <= day for one in Added(file_db).days()):
        return []
    all_ = brought_of(file_db)
    new = [album for album, came in all_.day.items() if since <= came <= day and came not in all_.entered]
    new = [album for album in sorted(new, reverse=True) if all_.albums.first[album] in records]
    return [records[all_.albums.first[album]] | {"brought": _brought(file_db, all_, records, album)} for album in new[:QTY_ALL]]


def _brought(file_db: str, all_: Brought, records: dict, album: int) -> dict:
    """The first of the sentences that is true of an album, as `just_in` gives it."""
    if styles := all_.new_styles(album):
        return {"styles": styles}
    new = all_.new_artists(album)
    if artists := [artist for artist in records[all_.albums.first[album]]["artists"] if artist["has_page"] and artist["id_artist"] in new]:
        return {"artists": artists}
    if found := all_.known_player(album):
        return {"player": {"id_artist": found[0], "name": all_.albums.names[found[0]]}, "qty": found[1]}
    # What is close came from the load, so it can be something that came later
    for other in Release(id_release=all_.albums.first[album], file_db=file_db).close(records, qty=None):
        number = all_.albums.album_of[other["id_release"]]
        if number < album:
            return {"close": other, "since": all_.day.get(number)}
    return {}
