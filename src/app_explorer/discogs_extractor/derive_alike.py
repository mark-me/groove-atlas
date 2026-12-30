"""Derives which albums of the collection are close to each other, and why."""

from collections import defaultdict

import numpy as np
import polars as pl

from db_operations import DBStorage

from app_explorer.names import NOBODY, plain_name
from app_explorer.roles import on_the_record

from .alike import alike_by_people, alike_by_style, close_to, rarity, style_kinship

# A reason names at most so many people, and so many styles
QTY_NAMED = 3


class DeriveAlike(DBStorage):
    """Derives the albums that are close to each album, by who is on them and by style.

    An album is there once, however many pressings of it are in the collection.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveAlike with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the table album_close."""
        first, album_of = self._albums()
        styles = self._styles(album_of)
        artists, people, names = self._people(album_of)
        qty = len(first)
        rows = []
        if qty > 1:
            style_names, kin = style_kinship(styles, artists)
            by_style = alike_by_style(styles, style_names, kin, qty)
            alike = (by_style + alike_by_people(people, qty)) / 2
            why = _Why(styles, people, names, style_names, kin, qty)
            close = [
                [(first[other], place, *why.close(album, other)) for place, other in enumerate(close_to(album, alike, artists), start=1)]
                for album in range(qty)
            ]
            rows = [(id_release, *row) for id_release, album in album_of.items() for row in close[album]]
        self._store(rows)

    def _albums(self) -> tuple[list, dict[int, int]]:
        """The albums of the collection.

        Returns:
            tuple[list, dict[int, int]]: Per album the release that was added first, and the place in
                that list of the album of each release.
        """
        sql = """
            SELECT ci.id_release,
                COALESCE(NULLIF(MAX(ci.id_master), 0), NULLIF(MAX(r.id_master), 0), -ci.id_release) AS id_album
            FROM collection_items ci
            LEFT JOIN release r ON r.id_release = ci.id_release
            GROUP BY ci.id_release
            ORDER BY MIN(ci.date_added) NULLS LAST, ci.id_release
        """
        pressings = self.read_sql(sql).rows()
        first = {}
        for id_release, id_album in pressings:
            first.setdefault(id_album, id_release)
        place = {id_album: i for i, id_album in enumerate(first)}
        return list(first.values()), {id_release: place[id_album] for id_release, id_album in pressings}

    def _styles(self, album_of: dict) -> dict[int, set]:
        """The styles per album, of all its pressings."""
        styles = defaultdict(set)
        for id_release, name in self.read_sql("SELECT id_release, name_style FROM release_styles").rows():
            if name and id_release in album_of:
                styles[album_of[id_release]].add(name)
        return dict(styles)

    def _people(self, album_of: dict) -> tuple[dict, dict, dict]:
        """Who the albums are by, and who is on them.

        Returns:
            tuple[dict, dict, dict]: The ids of the artists per album, those of everyone on it, the
                artists included, and the name per id.
        """
        artists, people, names = defaultdict(set), defaultdict(set), {}
        sql = f"""
            SELECT id_release, id_artist, name_artist, role FROM release_credits WHERE id_artist NOT IN {NOBODY}
            UNION
            SELECT id_release, id_artist, name_artist, role FROM release_track_artists WHERE id_artist NOT IN {NOBODY}
            ORDER BY ALL
        """
        for id_release, id_artist, name, role in self.read_sql(sql).rows():
            if id_release in album_of and on_the_record(role):
                people[album_of[id_release]].add(id_artist)
                names[id_artist] = plain_name(name)
        # The name that the artist has at Discogs goes before the one on a record
        sql = f"""
            SELECT ra.id_release, ra.id_artist, a.name_artist FROM release_artists ra
            LEFT JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist NOT IN {NOBODY}
        """
        for id_release, id_artist, name in self.read_sql(sql).rows():
            if id_release in album_of:
                artists[album_of[id_release]].add(id_artist)
                people[album_of[id_release]].add(id_artist)
                if name:
                    names[id_artist] = plain_name(name)
        return dict(artists), dict(people), names

    def _store(self, rows: list) -> None:
        """Stores which albums are close, in the place of what was there."""
        columns = {
            "id_release": "BIGINT", "id_release_other": "BIGINT", "place": "INT",
            "people": "VARCHAR[]", "styles": "VARCHAR[]", "related": "VARCHAR[]",
        }
        self.drop_table(name_table="album_close")
        self.execute_sql(f"CREATE TABLE album_close ({', '.join(' '.join(c) for c in columns.items())})")
        if rows:
            df = pl.DataFrame(rows, schema=list(columns), orient="row", infer_schema_length=None)
            self.store_append(df=df, name_table="album_close")


class _Why:
    """Says why two albums are close, with what is rare in the collection first."""

    def __init__(self, styles: dict, people: dict, names: dict, style_names: list, kin: np.ndarray, qty: int) -> None:
        self.styles, self.people, self.names = styles, people, names
        self.style_names, self.kin = style_names, kin
        self.rare_people, self.rare_styles = rarity(people, qty), rarity(styles, qty)
        self.column = {name: i for i, name in enumerate(style_names)}

    def close(self, album: int, other: int) -> tuple[list, list, list]:
        """The people on both, the styles of both, and without such a style the two that are the closest family."""
        people = self._shared(self.people, self.rare_people, album, other)
        people = [self.names[id_] for id_ in people if id_ in self.names][:QTY_NAMED]
        styles = self._shared(self.styles, self.rare_styles, album, other)[:QTY_NAMED]
        return people, styles, [] if styles else self._family(album, other)

    @staticmethod
    def _shared(having: dict, rare: dict, album: int, other: int) -> list:
        return sorted(having.get(album, set()) & having.get(other, set()), key=lambda one: (-rare[one], one))

    def _family(self, album: int, other: int) -> list:
        pairs = [
            (-self.kin[self.column[mine], self.column[theirs]], mine, theirs)
            for mine in self.styles.get(album, ())
            for theirs in self.styles.get(other, ())
        ]
        kin, *pair = min(pairs, default=(0,))
        return pair if kin < 0 else []
