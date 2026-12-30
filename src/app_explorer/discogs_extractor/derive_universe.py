"""Derives the galaxies that the albums of the collection are in, their groups, and the lines between them."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from db_operations import DBStorage

from . import universe
from .albums import Albums
from .alike import alike_by_people, alike_by_style, style_kinship
from .universe import ALONE

# A galaxy or group is named after so many artists, and a line after at most so many people
QTY_ARTISTS, QTY_PEOPLE = 2, 3


@dataclass
class _Division:
    """Where each album is, by its number. ALONE is for one without a galaxy or group."""

    galaxy: np.ndarray
    group: np.ndarray
    is_outsider: np.ndarray
    # Came after everything was divided
    is_new: np.ndarray
    # The lower, the closer to the middle of its group; infinite for one that has no place yet
    place: np.ndarray


class DeriveUniverse(DBStorage):
    """Derives the universe: the albums in about ten galaxies, those in groups, and what ties the galaxies.

    A load leaves every album where it was, and only finds a place for the new ones. When too many are
    new, everything is divided again. The load works in a copy of the last database, so the last
    division is in there.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveUniverse with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables album_place, galaxy and galaxy_line."""
        albums = Albums(file_db=self.file_db)
        qty = len(albums.ids)
        names, kin = style_kinship(albums.styles, albums.artists)
        by_style = alike_by_style(albums.styles, names, kin, qty)
        by_people = alike_by_people(albums.people, qty)
        tied = universe.ties(by_style) + universe.ties(by_people)
        related = _related(albums.styles, names, kin, qty) | (by_people > 0)

        last = self._last(albums.ids)
        if universe.is_outdated(qty, int(last.is_new.sum())):
            now = _divide(tied, related, last)
        else:
            now = _go_on(tied, related, last)
        _set_places(now, (by_style + by_people) / 2)
        self._store(albums, now)

    def _last(self, ids: list) -> _Division:
        """Where the last load left each album. One that was not there is new."""
        rows = {}
        if self.table_exists("album_place"):
            sql = "SELECT id_album, id_galaxy, id_group, is_outsider, is_new, place FROM album_place"
            rows = {id_album: row for id_album, *row in self.read_sql(sql).rows()}
        found = [rows.get(id_album, (None, None, False, True, None)) for id_album in ids]
        galaxy, group, is_outsider, is_new, place = zip(*found) if found else ((),) * 5
        return _Division(
            galaxy=np.array([ALONE if one is None else one for one in galaxy], int),
            group=np.array([ALONE if one is None else one for one in group], int),
            is_outsider=np.array(is_outsider, bool),
            is_new=np.array(is_new, bool),
            place=np.array([np.inf if one is None else one for one in place], float),
        )

    def _store(self, albums: Albums, now: _Division) -> None:
        """Stores where each album is, what the galaxies and groups are called, and the lines."""
        def number(one: int) -> int | None:
            return None if one == ALONE else int(one)

        columns = {
            "id_album": "BIGINT", "id_release": "BIGINT", "id_galaxy": "INT", "id_group": "INT",
            "place": "INT", "is_outsider": "BOOLEAN", "is_new": "BOOLEAN",
        }
        self.store_rows("album_place", columns, [
            (
                albums.ids[i], albums.first[i], number(now.galaxy[i]), number(now.group[i]),
                None if now.galaxy[i] == ALONE else int(now.place[i]), bool(now.is_outsider[i]), bool(now.is_new[i]),
            )
            for i in range(len(albums.ids))
        ])
        leaders = albums.leaders()
        columns = {
            "id_galaxy": "INT", "id_group": "INT", "names_artist": "VARCHAR[]", "names_style": "VARCHAR[]",
            "year_from": "INT", "year_to": "INT", "qty_albums": "INT",
        }
        self.store_rows("galaxy", columns, _named(albums, leaders, now))
        columns = {
            "id_album": "BIGINT", "id_other": "BIGINT", "id_galaxy_1": "INT", "id_galaxy_2": "INT",
            "qty_ties": "INT", "people": "VARCHAR[]",
        }
        self.store_rows("galaxy_line", columns, _lines(albums, leaders, now))


def _related(styles: dict, names: list, kin: np.ndarray, qty: int) -> np.ndarray:
    """Whether two albums have a style in common, or two that are family."""
    column = {name: i for i, name in enumerate(names)}
    table = np.zeros((qty, len(names)), np.float32)
    for album, found in styles.items():
        table[album, [column[name] for name in found]] = 1
    related = table @ (kin > 0).astype(np.float32) @ table.T > 0
    np.fill_diagonal(related, False)
    return related


def _divide(tied: np.ndarray, related: np.ndarray, last: _Division) -> _Division:
    """Divides everything. A galaxy keeps its number when most of it was there."""
    parts = universe.galaxies(tied)
    if len(set(parts.tolist()) - {ALONE}) < 2:
        parts = np.zeros(len(tied), int)
    galaxy = universe.keep_numbers(parts, last.galaxy)
    group, is_outsider = np.full(len(tied), ALONE), np.zeros(len(tied), bool)
    for one in _parts_of(galaxy):
        albums = np.nonzero(galaxy == one)[0]
        found, kept = universe.groups(tied, albums)
        # The largest is 1. Who has no ties in the galaxy is with those
        sizes = Counter(found[found != ALONE].tolist())
        order = {part: n for n, (part, _) in enumerate(sorted(sizes.items(), key=lambda p: (-p[1], p[0])), start=1)}
        group[albums] = [order.get(part, 1) for part in found.tolist()]
        for members in _groups_in(albums, group):
            is_outsider[list(universe.outsiders(members, kept, related))] = True
    return _Division(galaxy, group, is_outsider, np.zeros(len(tied), bool), np.full(len(tied), np.inf))


def _go_on(tied: np.ndarray, related: np.ndarray, last: _Division) -> _Division:
    """Leaves everything where it is, and finds a place for what has none."""
    galaxy = universe.add_new(last.galaxy, tied)
    if len(_parts_of(galaxy)) == 1:
        # A small collection is one galaxy, with everything in it
        galaxy[:] = _parts_of(galaxy)[0]
    group, is_outsider = last.group.copy(), last.is_outsider.copy()
    for one in _parts_of(galaxy):
        albums = np.nonzero(galaxy == one)[0]
        found = universe.add_new(group[albums], tied[np.ix_(albums, albums)])
        largest = min(Counter(found[found != ALONE].tolist()).items(), key=lambda p: (-p[1], p[0]))[0]
        group[albums] = np.where(found == ALONE, largest, found)
        for members in _groups_in(albums, group):
            stays = {album for album in members if last.galaxy[album] != ALONE}
            is_outsider[list(universe.outsiders(members, stays, related))] = True
    return _Division(galaxy, group, is_outsider, last.is_new, last.place)


def _set_places(now: _Division, alike: np.ndarray) -> None:
    """Numbers the albums of each group from the middle, the outsiders last. Who had a place stays in that order."""
    for one in _parts_of(now.galaxy):
        for members in _groups_in(np.nonzero(now.galaxy == one)[0], now.group):
            typical = {album: n for n, album in enumerate(universe.by_typical(members, alike))}
            members.sort(key=lambda album: (now.is_outsider[album], now.place[album], typical[album]))
            now.place[members] = np.arange(len(members))


def _parts_of(parts: np.ndarray) -> list:
    return sorted(set(parts.tolist()) - {ALONE})


def _groups_in(albums: np.ndarray, group: np.ndarray) -> list:
    """The albums of a galaxy, a list for each of its groups."""
    return [[int(album) for album in albums if group[album] == part] for part in _parts_of(group[albums])]


def _named(albums: Albums, leaders: dict, now: _Division) -> list:
    """The rows of the galaxies and their groups. A collection of one galaxy has no need of a name."""
    years, whole, rows = albums.years(), list(range(len(albums.ids))), []
    numbers = _parts_of(now.galaxy)

    def row(one: int, part: int | None, members: list, among: list) -> tuple:
        qty = Counter(artist for album in members for artist in leaders.get(album, ()) if artist in albums.names)
        most = sorted(qty, key=lambda artist: (-qty[artist], albums.names[artist].casefold(), artist))[:QTY_ARTISTS]
        since = sorted(years[album] for album in members if album in years)
        # Those of the middle half say more than the first and the last
        middle = (since[len(since) // 4], since[-(len(since) // 4) - 1]) if since else (None, None)
        styles = universe.typical_styles(members, among, albums.styles)
        return one, part, [albums.names[artist] for artist in most], styles, *middle, len(members)

    for one in numbers:
        inside = np.nonzero(now.galaxy == one)[0]
        name = row(one, None, inside.tolist(), whole)
        rows.append(name if len(numbers) > 1 else (*name[:2], [], [], *name[4:]))
        rows += [row(one, int(now.group[members[0]]), members, inside.tolist()) for members in _groups_in(inside, now.group)]
    return rows


def _lines(albums: Albums, leaders: dict, now: _Division) -> list:
    """The rows of the lines: from the album that ties two galaxies to each it shares a player with."""
    players = albums.players()
    galaxy = {album: int(one) for album, one in enumerate(now.galaxy) if one != ALONE}
    on = Counter(person for who in players.values() for person in who)

    def people(album: int, other: int) -> list:
        shared = sorted((players[album] & players[other]) & albums.names.keys(), key=lambda person: (on[person], person))
        return [albums.names[person] for person in shared[:QTY_PEOPLE]]

    return [
        (albums.ids[bridge["album"]], albums.ids[other], *bridge["galaxies"], bridge["ties"], people(bridge["album"], other))
        for bridge in universe.bridges(players, leaders, galaxy)
        for other in bridge["other"]
    ]
