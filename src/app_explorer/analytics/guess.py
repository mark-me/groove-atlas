"""Guess the record: a game with the covers and the players of the collection.

A game is a number. That and the number of the question give the question, so nothing has to be kept between two pages.
"""

import random
from collections import Counter, defaultdict
from itertools import combinations

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.instruments import SECTION_OF, in_a_sentence, played

from .keep import keep
from .tuner import records_of

COVER, BOTH = "cover", "both"
# Out of so many, and one answer is right
QTY_OPTIONS = 4
# The covers are of so many albums that the most people have, and the others from so many years before or after
QTY_COVERS, YEARS = 300, 8
# So many others are tried at least before a cover counts as one without enough of them
QTY_TRIES = 5000
# What a cover is worth for each time it was made sharper, and who plays on both
POINTS, POINTS_BOTH = (4, 3, 2, 1), 1
# Of someone who plays more on one record only so many instruments are named
QTY_INSTRUMENTS = 3
# These say nothing next to one of their kind, such as "Tenor Saxophone"
GENERAL = {"Saxophone", "Guitar", "Bass", "Organ"}
# What is said of a voice. Of any other it is that they sing
VOICES = {"Backing Vocals": "sings backing vocals", "Rap": "raps", "Whistling": "whistles", "Human Beatbox": "does the beatbox"}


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
            `records` in it, and the `options`, each a `name`, who it is `by`, and what they `did` on the records. The `answer`,
            the `right` one and what they did are None as long as there is no answer, and `points` has those of the answer in it.
            None when there is no game.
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
    shown, options, right = (play.which if kind == COVER else play.who)(some[number % len(some)], chance)
    if answer not in range(len(options)):
        answer = None
        options = [option | {"did": None} for option in options]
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
        # Those of the same moment, as a load can put others in their place
        self.records = records = records_of(file_db)
        # Who an album is by, and who belongs to them too: those would be too easy, or play on it without a credit
        self.by = {albums.first[album]: by for album, by in leaders.items() if by and albums.first[album] in records}
        band = albums.as_one({album: by.union(*(members.get(id_, ()) for id_ in by)) for album, by in albums.artists.items()})
        self.near = {albums.first[album]: band[album] | leaders[album] for album in band}
        self.players = {albums.first[album]: who for album, who in albums.players().items() if albums.first[album] in self.by}
        # What each of them plays, by the record and the person
        self.did = defaultdict(set)
        for id_release, id_artist, _, role in albums._credits():
            self.did[albums.first[albums.album_of[id_release]], albums.one.get(id_artist, id_artist)] |= played(role)
        self.on = defaultdict(set)
        for id_release, who in self.players.items():
            for id_artist in who - self.near[id_release]:
                self.on[id_artist].add(id_release)
        self.covers, self.people = [], []
        if any(self._others(id_, self.by) for id_ in self.by):
            self.covers = self._covers(albums)
            self.people = [id_ for id_ in sorted(self.on) if id_ in self.names and self._pair(id_, random.Random(id_))]

    def _others(self, id_release: int, order) -> list:
        """The first albums in an order that can be the wrong answers: by other artists, also than each other, and with other titles.

        Args:
            id_release (int): The album that is the right answer.
            order: The ids of all albums, those to prefer first.

        Returns:
            list: As many as it takes, empty when there are too few.
        """
        # Of albums by the same artists one is chosen at most, so a few with other titles will do
        some, qty, seen = [], Counter(), set()
        for id_ in order:
            by = frozenset(self.by[id_])
            one = by, _title(self.records[id_])
            if qty[by] < QTY_OPTIONS and one not in seen:
                qty[by] += 1
                seen.add(one)
                some.append(id_)
        # Where nearly all artists share records there can be very many ways that lead to nothing
        left = max(QTY_TRIES, 5 * len(some))

        def add(chosen: list, start: int) -> list:
            nonlocal left
            if len(chosen) == QTY_OPTIONS:
                return chosen
            taken = set().union(*(self.by[id_] for id_ in chosen))
            titles = {_title(self.records[id_]) for id_ in chosen}
            for place in range(start, len(some)):
                left -= 1
                if left < 0:
                    break
                if taken.isdisjoint(self.by[some[place]]) and _title(self.records[some[place]]) not in titles:
                    found = add([*chosen, some[place]], place + 1)
                    if found:
                        return found
            return []

        return add([id_release], 0)[1:]

    def _covers(self, albums: Albums) -> list:
        """The albums with a cover that the most people have, each with enough others to choose from."""
        have = defaultdict(int)
        if albums.table_exists("release_stats"):
            for id_release, one in albums.read_sql("SELECT id_release, ARG_MAX(qty_has, dt_loaded) FROM release_stats GROUP BY 1").iter_rows():
                if id_release in albums.album_of:
                    first = albums.first[albums.album_of[id_release]]
                    have[first] = max(have[first], one or 0)
        found = [id_ for id_ in self.by if self.records[id_]["url_cover"] and self._others(id_, self.by)]
        return sorted(found, key=lambda id_: (-have[id_], id_))[:QTY_COVERS]

    def which(self, id_release: int, chance: random.Random) -> tuple:
        """Which record a cover is of: the record, four to choose from, and the place of the right one."""
        records = self.records
        year = records[id_release]["year"]
        others = [id_ for id_ in sorted(self.by) if id_ != id_release]
        chance.shuffle(others)
        # Those of about that time first
        others.sort(key=lambda id_: not (year and records[id_]["year"] and abs(records[id_]["year"] - year) <= YEARS))
        # In the order of `_covers` they are there for sure
        chosen = [id_release, *(self._others(id_release, others) or self._others(id_release, self.by))]
        chance.shuffle(chosen)
        options = [{"name": records[id_]["title"], "by": _by(records[id_]), "did": None} for id_ in chosen]
        return [records[id_release]], options, chosen.index(id_release)

    def who(self, id_artist: int, chance: random.Random) -> tuple:
        """Who plays on both: the two records, four people to choose from, and the place of the right one."""
        pair, others = self._pair(id_artist, chance)
        chosen = [id_artist, *others]
        chance.shuffle(chosen)
        return [self.records[id_] for id_ in pair], [{"name": self.names[id_], "by": None, "id_artist": id_, "did": self._does(id_, pair)} for id_ in chosen], chosen.index(id_artist)

    def _does(self, id_artist: int, pair: tuple) -> str:
        """What someone does on the two records: "plays piano on both", or "sings on" the one they are on, by its title."""
        on = [id_ for id_ in pair if id_artist in self.players[id_]]
        one, *more = [_doing(self.did.get((id_, id_artist), set())) for id_ in on]
        if more == [one]:
            return f"{one} on both"
        titles = [(self.records[id_]["title"] or "").strip() for id_ in on]
        if _title(self.records[pair[0]]) == _title(self.records[pair[1]]):
            titles = [f"the one by {_by(self.records[id_])}" for id_ in on]
        return ", and ".join(f"{doing} on {title}" for doing, title in zip((one, *more), titles, strict=True))

    def _pair(self, id_artist: int, chance: random.Random) -> tuple | None:
        """Two albums by others that someone plays on, and three who play on just one of them. None without."""
        # One pair after the other, as someone on hundreds of albums has very many
        albums = sorted(self.on[id_artist])
        chance.shuffle(albums)
        for one, other in combinations(albums, 2):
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


def _doing(names: set) -> str:
    """What someone does on a record, from the instruments of their credits: "sings and plays guitar", or only "plays" without any."""
    names = sorted(name for name in names if name not in GENERAL or not any(other.endswith(f" {name}") for other in names))
    voices = [VOICES.get(name, "sings") for name in names if SECTION_OF[name] == "Voices"]
    instruments = [in_a_sentence(name) for name in names if SECTION_OF[name] != "Voices"]
    if len(instruments) > QTY_INSTRUMENTS:
        instruments[QTY_INSTRUMENTS:] = ["more"]
    *first, last = instruments or [""]
    playing = f"plays {', '.join(first)} and {last}" if first else f"plays {last}".strip()
    # Who sings with the others sings
    voices = ["sings"] if "sings" in voices else voices
    return " and ".join([*voices, *([playing] if instruments or not voices else [])])


def _title(record: dict) -> str:
    return (record["title"] or "").casefold()


def _by(record: dict) -> str:
    return ", ".join(artist["name"] for artist in record["artists"])
