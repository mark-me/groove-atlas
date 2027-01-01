"""Guess the record: a game with the covers and the players of the collection.

A game is a number. That and the number of the question give the question, so nothing has to be kept between two pages.
"""

import random
from collections import defaultdict
from itertools import combinations

from app_explorer.discogs_extractor.albums import Albums

from .keep import keep
from .tuner import records_of

COVER, BOTH = "cover", "both"
# Out of so many, and one answer is right
QTY_OPTIONS = 4
# The covers are of so many albums that the most people have, and the others from so many years before or after
QTY_COVERS, YEARS = 300, 8
# What a cover is worth for each time it was made sharper, and who plays on both
POINTS, POINTS_BOTH = (4, 3, 2, 1), 1


def guess(file_db: str, kind: str, game: int, number: int = 0, step: int = 0, answer: int | None = None, points: int = 0) -> dict | None:
    """A question of a game.

    Args:
        file_db (str): The database.
        kind (str): `COVER` for which record it is, `BOTH` for who plays on two. The other one when there is none of it.
        game (int): The number of the game, which decides the questions.
        number (int): Which question, from 0.
        step (int): How many times the cover was made sharper.
        answer (int | None): The place of the answer that was given, None as long as there is none.
        points (int): The points before this question.

    Returns:
        dict | None: The `kinds` there are and the `kind` of this one, the `game`, `number` and `step`, what it is `worth`, the
            `records` in it, and the `options`, each a `name` and who it is `by`. The `answer` and the `right` one are None
            as long as there is no answer, and `points` has those of the answer in it. None when there is no game.
    """
    play = keep("guess", file_db, lambda: Play(file_db))
    questions = {COVER: play.covers, BOTH: play.people}
    kinds = [one for one, some in questions.items() if some]
    if not kinds:
        return None
    kind = kind if kind in kinds else kinds[0]
    number, step = max(number, 0), min(max(step, 0), len(POINTS) - 1) if kind == COVER else 0
    # All have been there once before one comes back
    some = questions[kind].copy()
    random.Random(f"{kind} {game}").shuffle(some)
    chance = random.Random(f"{kind} {game} {number}")
    records = records_of(file_db)
    shown, options, right = (play.which if kind == COVER else play.who)(some[number % len(some)], records, chance)
    if answer not in range(len(options)):
        answer = None
    worth = POINTS[step] if kind == COVER else POINTS_BOTH
    return {
        "kinds": kinds, "kind": kind, "game": game, "number": number, "step": step, "worth": worth,
        "has_sharper": kind == COVER and step < len(POINTS) - 1,
        "records": shown, "options": options, "answer": answer, "right": None if answer is None else right,
        "points": max(points, 0) + (worth if answer == right else 0),
    }


class Play:
    """What the questions are made of. An album goes by its pressing that was added first."""

    def __init__(self, file_db: str) -> None:
        """Reads the collection.

        Args:
            file_db (str): The path to the database file.
        """
        albums = Albums(file_db=file_db)
        members = albums.members()
        leaders = albums.leaders()
        self.names = albums.names
        # Who an album is by, and who belongs to them too: those would be too easy, or play on it without a credit
        self.by = {albums.first[album]: by for album, by in leaders.items() if by}
        band = albums.as_one({album: by.union(*(members.get(id_, ()) for id_ in by)) for album, by in albums.artists.items()})
        self.near = {albums.first[album]: band[album] | leaders[album] for album in band}
        self.players = {albums.first[album]: who for album, who in albums.players().items() if albums.first[album] in self.by}
        self.on = defaultdict(set)
        for id_release, who in self.players.items():
            for id_artist in who - self.near[id_release]:
                self.on[id_artist].add(id_release)
        self.covers, self.people = [], []
        if self._has_enough():
            self.covers = self._covers(albums, records_of(file_db))
            self.people = [id_ for id_ in sorted(self.on) if id_ in self.names and self._pair(id_, random.Random(id_))]

    def _has_enough(self) -> bool:
        """Whether there are as many records by different artists as there are answers to a question."""
        artists, qty = set(), 0
        for by in self.by.values():
            if artists.isdisjoint(by):
                artists |= by
                qty += 1
        return qty >= QTY_OPTIONS

    def _covers(self, albums: Albums, records: dict) -> list:
        """The albums with a cover that the most people have."""
        have = defaultdict(int)
        if albums.table_exists("release_stats"):
            for id_release, one in albums.read_sql("SELECT id_release, ARG_MAX(qty_has, dt_loaded) FROM release_stats GROUP BY 1").iter_rows():
                if id_release in albums.album_of:
                    first = albums.first[albums.album_of[id_release]]
                    have[first] = max(have[first], one or 0)
        found = [id_ for id_ in self.by if id_ in records and records[id_]["url_cover"]]
        return sorted(found, key=lambda id_: (-have[id_], id_))[:QTY_COVERS]

    def which(self, id_release: int, records: dict, chance: random.Random) -> tuple:
        """Which record a cover is of: the record, four to choose from, and the place of the right one."""
        year = records[id_release]["year"]
        others = [id_ for id_ in sorted(self.by) if id_ in records and id_ != id_release]
        chance.shuffle(others)
        # Those of about that time first
        others.sort(key=lambda id_: not (year and records[id_]["year"] and abs(records[id_]["year"] - year) <= YEARS))
        chosen = [id_release]
        taken, titles = set(self.by[id_release]), {_title(records[id_release])}
        for id_ in others:
            if len(chosen) < QTY_OPTIONS and taken.isdisjoint(self.by[id_]) and _title(records[id_]) not in titles:
                chosen.append(id_)
                taken |= self.by[id_]
                titles.add(_title(records[id_]))
        chance.shuffle(chosen)
        options = [{"name": records[id_]["title"], "by": _by(records[id_])} for id_ in chosen]
        return [records[id_release]], options, chosen.index(id_release)

    def who(self, id_artist: int, records: dict, chance: random.Random) -> tuple:
        """Who plays on both: the two records, four people to choose from, and the place of the right one."""
        pair, others = self._pair(id_artist, chance)
        chosen = [id_artist, *others]
        chance.shuffle(chosen)
        return [records[id_] for id_ in pair], [{"name": self.names[id_], "by": None, "id_artist": id_} for id_ in chosen], chosen.index(id_artist)

    def _pair(self, id_artist: int, chance: random.Random) -> tuple | None:
        """Two albums by others that someone plays on, and three who play on just one of them. None without."""
        pairs = list(combinations(sorted(self.on[id_artist]), 2))
        chance.shuffle(pairs)
        for one, other in pairs:
            if not self.by[one].isdisjoint(self.by[other]):
                continue
            near = self.near[one] | self.near[other]
            others = [id_ for id_ in sorted(self.players[one] ^ self.players[other]) if id_ not in near and id_ in self.names]
            chance.shuffle(others)
            # Who is on other records too is no stranger
            others.sort(key=lambda id_: len(self.on[id_]) < 2)
            found = {self.names[id_artist]: id_artist}
            for id_ in others:
                found.setdefault(self.names[id_], id_)
            if len(found) >= QTY_OPTIONS:
                return (one, other), list(found.values())[1:QTY_OPTIONS]
        return None


def _title(record: dict) -> str:
    return (record["title"] or "").casefold()


def _by(record: dict) -> str:
    return ", ".join(artist["name"] for artist in record["artists"])
