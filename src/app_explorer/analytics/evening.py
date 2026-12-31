"""An evening of records: from an album by one artist to one by another, each with something of the one before."""

import datetime as dt
import random
from collections import defaultdict
from heapq import nsmallest

from db_operations import DBStorage

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.names import called

from .keep import keep
from .releases import reasons
from .tuner import Tuner

# So many records, the first that works. Seven take about five hours
LENGTHS = (7, 6, 8, 5, 9)
# What a step costs: someone on both is better than a style, and each place further away a little worse
BY_SOMEONE, BY_STYLE, PER_PLACE = 1, 1.8, 0.03
# At each step so many beginnings go on, the best
MOST = 1500
# The evening of today is between two of so many artists, those with the most albums, and so many pairs are tried
KNOWN_BEST, PAIRS = 24, 12


class Evening(DBStorage):
    """Finds the records of an evening."""

    def are_there(self) -> bool:
        """Whether there are enough records that have something of each other. A database from before `album_close` has none."""
        if not self.table_exists("album_close"):
            return False
        sql = """
            SELECT COUNT(DISTINCT id) FROM (
                SELECT UNNEST([id_release, id_release_other]) AS id FROM album_close WHERE LEN(people) > 0 OR LEN(styles) > 0
            )
        """
        return self.read_sql(sql).item() >= min(LENGTHS)

    def artists(self) -> dict:
        """The artists of the collection, to choose from: the name by the id, in the order of the name."""
        return self._shelf().artists

    def find(self, text: str) -> list:
        """The artists with a name like this.

        Args:
            text (str): The name, or words of it.

        Returns:
            list: The ids of who is called exactly that; otherwise of those with every word in their name.
        """
        return called(text, self.artists())

    def between(self, id_from: int, id_to: int) -> dict:
        """The evening from one artist to another.

        Args:
            id_from (int): The artist to start with, one of `artists`.
            id_to (int): The artist to end with, also one of those.

        Returns:
            dict: Its `records`, as `Tuner.records` gives them, each with its `reasons`: what it has of
                the one before. Without an evening they are empty, and `why_not` is `same`, `alone`
                with the name of `who` has only records that nothing is close to, or `apart`.
        """
        return keep("evening", self.file_db, lambda: self._between(id_from, id_to), id_from, id_to)

    def of_today(self, day: dt.date) -> tuple[int, int] | None:
        """Two artists with many albums and an evening between them, others each day. None when there are no such two."""
        return keep("evening of today", self.file_db, lambda: self._of_today(day), day)

    def _of_today(self, day: dt.date) -> tuple[int, int] | None:
        known = self._shelf().known_best()
        dice = random.Random(f"evening {day}")
        pairs = [(a, b) for a in known for b in known if a != b]
        dice.shuffle(pairs)
        return next((pair for pair in pairs[:PAIRS] if self.between(*pair)["records"]), None)

    def _between(self, id_from: int, id_to: int) -> dict:
        shelf = self._shelf()
        if shelf.leader[id_from] == shelf.leader[id_to]:
            return {"records": [], "why_not": "same"}
        for id_artist in (id_from, id_to):
            if not shelf.is_tied(id_artist):
                return {"records": [], "why_not": "alone", "who": shelf.artists[id_artist]}
        way = next(filter(None, (shelf.way(id_from, id_to, qty) for qty in LENGTHS)), None)
        if way is None:
            return {"records": [], "why_not": "apart"}
        steps = [[]] + [shelf.reasons(*pair) for pair in zip(way, way[1:], strict=False)]
        return {"records": [shelf.records[shelf.first[album]] | {"reasons": why} for album, why in zip(way, steps, strict=True)]}

    def _shelf(self) -> "_Shelf":
        return keep("shelf", self.file_db, lambda: _Shelf(self.file_db))


class _Shelf:
    """The albums of the collection, and what ties them."""

    def __init__(self, file_db: str) -> None:
        albums, tuner = Albums(file_db=file_db), Tuner(file_db=file_db)
        self.first, self.records = albums.first, tuner.records()
        ids = {id_ for by in albums.artists.values() for id_ in by if albums.names.get(id_)}
        self.artists = {id_: albums.names[id_] for id_ in sorted(ids, key=lambda id_: (albums.names[id_].casefold(), id_))}
        # A group named after a member is that member, and all names of someone are one: per artist, per album, and the albums of each
        self.leader = {id_: next(iter(found)) for id_, found in albums.leaders({id_: {id_} for id_ in ids}).items()}
        self.leaders = albums.leaders()
        self.albums = defaultdict(set)
        for album, by in self.leaders.items():
            for id_artist in by:
                self.albums[id_artist].add(album)
        self.ties = self._ties(tuner, albums.album_of)

    def _ties(self, tuner: Tuner, album_of: dict) -> dict:
        """Per album those it has something of: what the step costs, who is on both, and the styles of both.

        That one is close to the other is enough. An album by nobody, such as a compilation, is not among them.
        """
        ties = defaultdict(dict)
        rows = tuner.read_sql("SELECT id_release, id_release_other, place, people, styles FROM album_close ORDER BY ALL").rows()
        for release, other, place, people, styles in rows:
            pair = album_of.get(release), album_of.get(other)
            if not (people or styles) or not all(self.leaders.get(album) for album in pair):
                continue
            cost = (BY_SOMEONE if people else BY_STYLE) + place * PER_PLACE
            for one, two in (pair, pair[::-1]):
                if two not in ties[one] or cost < ties[one][two][0]:
                    ties[one][two] = cost, people, styles
        return dict(ties)

    def is_tied(self, id_artist: int) -> bool:
        return any(album in self.ties for album in self.albums[self.leader[id_artist]])

    def known_best(self) -> list:
        """The artists with the most albums that have something of another."""
        # Each once: under the name that the others count as, when that has albums of its own
        names = {}
        for id_ in sorted(self.artists, key=lambda id_: (self.leader[id_] != id_, id_)):
            names.setdefault(self.leader[id_], id_)
        able = [id_ for id_ in names.values() if self.is_tied(id_)]
        return sorted(able, key=lambda id_: (-len(self.albums[self.leader[id_]]), id_))[:KNOWN_BEST]

    def reasons(self, album: int, after: int) -> list:
        """What an album has of the one before: who is on both, and otherwise the styles."""
        _, people, styles = self.ties[album][after]
        return reasons(people, [] if people else styles, [])

    def way(self, id_from: int, id_to: int, qty: int) -> tuple | None:
        """The best way in so many albums, without anyone twice.

        It goes on from the best beginnings only, and not from one that can no longer reach the end.
        """
        start, end = self.leader[id_from], self.leader[id_to]
        goal = {album for album in self.albums[end] if start not in self.leaders[album]}
        steps = self._steps_to(goal)
        # What it cost, the albums, and who they are by
        ways = [
            (0, (album,), frozenset(self.leaders[album]))
            for album in self.albums[start]
            if end not in self.leaders[album] and steps.get(album, qty) < qty
        ]
        for left in range(qty - 2, -1, -1):
            ways = nsmallest(MOST, (
                (cost + tie[0], (*albums, album), by | self.leaders[album])
                for cost, albums, by in ways
                for album, tie in self.ties.get(albums[-1], {}).items()
                if steps.get(album, qty) <= left and not self.leaders[album] & by
                # The one to end with is there at the end only
                and (album in goal) == (left == 0)
            ), key=lambda way: way[:2])
        return ways[0][1] if ways else None

    def _steps_to(self, goal: set) -> dict:
        """How many steps each album is from the nearest of these."""
        steps, line = dict.fromkeys(goal, 0), sorted(goal)
        for album in line:
            for other in self.ties.get(album, ()):
                if other not in steps:
                    steps[other] = steps[album] + 1
                    line.append(other)
        return steps
