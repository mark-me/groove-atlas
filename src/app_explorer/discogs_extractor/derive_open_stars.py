"""Derives where the albums you miss belong in the universe, and next to which of yours."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from app_explorer.missing import sql_missing
from app_explorer.names import NOBODY
from app_explorer.roles import on_the_record
from db_operations import DBStorage

from . import open_stars, universe
from .albums import Albums
from .alike import alike_by_people, alike_by_style, style_kinship
from .derive_alike import Why
from .universe import ALONE

# So many missed albums are compared at a time, so the memory does not grow with how many there are
AT_ONCE = 500


@dataclass
class _Missed:
    """The albums that are missed and have their details. The rest is by their number."""

    # The type and the id of each, as in `album`
    keys: list
    artists: dict
    styles: list
    # Who is on it, its artists included
    people: list


class DeriveOpenStars(DBStorage):
    """Finds the galaxy and the group in which each missed album belongs, and keeps those that fit best.

    Runs after `DeriveUniverse`, and moves nothing of that. What is hidden is kept too, as the page
    leaves it out: it can be brought back without a load.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveOpenStars with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables open_star and open_star_next."""
        stars, next_to = [], []
        missed, albums = self._missed(), Albums(file_db=self.file_db)
        if missed.keys and albums.ids:
            stars, next_to = self._find(missed, albums)
        self.store_rows("open_star", {
            "type": "VARCHAR", "id_album": "BIGINT", "id_galaxy": "INT", "id_group": "INT", "place": "INT",
        }, stars)
        self.store_rows("open_star_next", {
            "type": "VARCHAR", "id_album": "BIGINT", "id_other": "BIGINT", "place": "INT",
            "people": "VARCHAR[]", "styles": "VARCHAR[]", "related": "VARCHAR[]",
        }, next_to)

    def _find(self, missed: _Missed, albums: Albums) -> tuple[list, list]:
        """The rows of both tables."""
        qty = len(albums.ids)
        on_missed = [{albums.one.get(id_, id_) for id_ in people} for people in missed.people]
        names, kin = style_kinship(albums.styles, albums.by)
        # As between the albums of the collection, so a tie counts as much as one of those
        _, mean_people = universe.ties(alike_by_people(albums.people, qty))
        _, mean_style = universe.ties(alike_by_style(albums.styles, names, kin, qty))
        galaxy, group = self._places(albums.ids)
        leaders, by = albums.leaders(), list(albums.leaders(missed.artists).values())
        parts, groups, fits, near = [], [], [], []
        for start in range(0, len(missed.keys), AT_ONCE):
            some = slice(start, start + AT_ONCE)
            by_people = open_stars.toward_by_people(on_missed[some], albums.people, qty)
            by_style = open_stars.toward_by_style(missed.styles[some], albums.styles, names, kin, qty)
            tied = open_stars.ties_of(by_people, mean_people) + open_stars.ties_of(by_style, mean_style)
            part = open_stars.place(tied, galaxy)
            inside = np.full(len(part), ALONE)
            for one in set(part.tolist()) - {ALONE}:
                mine = part == one
                inside[mine] = open_stars.place(tied[mine], np.where(galaxy == one, group, ALONE))
            fitting, others = open_stars.fit((by_people + by_style) / 2, by[some], leaders)
            parts.append(part)
            groups.append(inside)
            fits.append(fitting)
            near += others
        parts, groups = np.concatenate(parts), np.concatenate(groups)
        chosen = open_stars.choose(np.concatenate(fits), near, parts, by)
        why, qty_in = Why(albums.styles, albums.people, albums.names, names, kin, qty), Counter()
        stars, next_to = [], []
        for one in chosen:
            row, part = one["missed"], one["part"]
            stars.append((*missed.keys[row], part, int(groups[row]), qty_in[part]))
            qty_in[part] += 1
            why.add(qty + row, missed.styles[row], on_missed[row])
            next_to += [
                (*missed.keys[row], albums.ids[album], place, *why.close(qty + row, album))
                for place, album in enumerate(one["next_to"], start=1)
            ]
        return stars, next_to

    def _places(self, ids: list) -> tuple[np.ndarray, np.ndarray]:
        """The galaxy and the group of each album of the collection, ALONE for a loose one."""
        sql = "SELECT id_album, id_galaxy, id_group FROM album_place WHERE id_galaxy IS NOT NULL"
        rows = {id_album: place for id_album, *place in self.read_sql(sql).rows()}
        found = np.array([rows.get(id_album, (ALONE, ALONE)) for id_album in ids], int)
        return found[:, 0], found[:, 1]

    def _missed(self) -> _Missed:
        """Reads the missed albums that a load has the details of."""
        sql = f"""
            {sql_missing(self, with_hidden=True)}
            SELECT DISTINCT m.type, m.id, m.id_artist FROM missing m
            INNER JOIN album ON album.type = m.type AND album.id_album = m.id AND album.is_known
            ORDER BY ALL
        """
        by = {}
        for type_album, id_album, id_artist in self.read_sql(sql).rows():
            by.setdefault((type_album, id_album), set()).add(id_artist)
        styles, people = {key: set() for key in by}, {key: set(who) for key, who in by.items()}
        for *key, name in self.read_sql("SELECT type, id_album, name_style FROM album_styles").rows():
            if name and tuple(key) in styles:
                styles[tuple(key)].add(name)
        sql = f"SELECT type, id_album, id_artist, role FROM album_track_artists WHERE id_artist NOT IN {NOBODY}"
        for *key, id_artist, role in self.read_sql(sql).rows():
            if tuple(key) in people and on_the_record(role):
                people[tuple(key)].add(id_artist)
        return _Missed(list(by), dict(enumerate(by.values())), list(styles.values()), list(people.values()))
