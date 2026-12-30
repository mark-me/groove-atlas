"""Derives the network of artists behind the Connections page."""

from collections import defaultdict

import polars as pl

from db_operations import DBStorage

from app_explorer.names import NOBODY, plain_name
from app_explorer.roles import on_the_record, plays

# From this many records, someone without a record of their own in the collection is in the network
MUSICIAN_RECORDS = 5


class DeriveArtistNetwork(DBStorage):
    """Derives the network of artists.

    The points are the artists of the collection, and those outside it who tie them together: a
    person in two of the bands, a group two of the artists were in, or a musician on many of the
    records. The ties are other names, memberships, records made together, and credits.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveArtistNetwork with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables artist_vertex and artist_edge."""
        names = self._names()
        collection = self._collection()
        relations = self._relations()
        credits = self._credits(relations)
        outside = self._outside(collection, relations, credits)
        points = set(collection) | outside

        edges = [
            (one, other, kind, None, None)
            for (one, other), kinds in relations.items()
            for kind in sorted(kinds)
            if one in points and other in points
        ]
        edges += [
            (*sorted(pair), "together", id_release, None) for pair, id_release in self._together()
        ]
        edges += [
            (*sorted((person, artist)), "credit", id_release, f"{names[person]}: {', '.join(roles)}")
            for (person, artist, id_release), roles in credits.items()
            if person in points and artist in points
        ]
        self._store(names, collection, points, sorted(set(edges), key=str))

    def _names(self) -> dict[int, str]:
        """The name of everyone Discogs mentions, without the number that tells namesakes apart."""
        # The later ones win, so an artist's own record comes last
        sources = (
            ("release_track_artists", "id_artist", "name_artist"),
            ("release_credits", "id_artist", "name_artist"),
            ("artist_aliases", "id_alias", "name_alias"),
            ("artist_groups", "id_group", "name_group"),
            ("artist_members", "id_member", "name_member"),
            ("artist", "id_artist", "name_artist"),
        )
        names = {}
        for table, id_column, name_column in sources:
            sql = f"SELECT DISTINCT {id_column}, {name_column} FROM {table} ORDER BY ALL"
            names |= {i: plain_name(name) for i, name in self.read_sql(sql).rows()}
        return names

    def _collection(self) -> dict[int, int]:
        """The artists of the collection, with their number of records."""
        sql = f"""
            SELECT ra.id_artist, COUNT(DISTINCT ra.id_release)
            FROM release_artists ra
            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist NOT IN {NOBODY}
            GROUP BY ra.id_artist
        """
        return dict(self.read_sql(sql).rows())

    def _relations(self) -> dict[tuple[int, int], set[str]]:
        """Who is another name of whom, and who is a member of what, the lower id first."""
        sql = """
            SELECT id_artist, id_alias, 'name' FROM artist_aliases
            UNION
            SELECT id_artist, id_member, 'member' FROM artist_members
            UNION
            SELECT id_artist, id_group, 'member' FROM artist_groups
        """
        relations = defaultdict(set)
        for one, other, kind in self.read_sql(sql).rows():
            if one != other:
                relations[tuple(sorted((one, other)))].add(kind)
        return relations

    def _together(self) -> list[tuple[tuple[int, int], int]]:
        """The pairs of artists that a record of the collection is by."""
        sql = f"""
            SELECT DISTINCT a.id_artist, b.id_artist AS id_other, a.id_release
            FROM release_artists a
            INNER JOIN release_artists b
                ON b.id_release = a.id_release AND a.id_artist < b.id_artist
            INNER JOIN collection_items ci ON ci.id_release = a.id_release
            WHERE a.id_artist IN (SELECT id_artist FROM artist)
                AND b.id_artist IN (SELECT id_artist FROM artist)
                AND a.id_artist NOT IN {NOBODY} AND b.id_artist NOT IN {NOBODY}
        """
        return [((one, other), id_release) for one, other, id_release in self.read_sql(sql).rows()]

    def _credits(self, relations: dict) -> dict[tuple[int, int, int], list[str]]:
        """Who is on whose record, with the roles; not a member on a record of their own band.

        Args:
            relations (dict): Who belongs to whom, from _relations.

        Returns:
            dict: The roles per person, artist of the record, and record.
        """
        sql = f"""
            SELECT DISTINCT c.id_artist, ra.id_artist AS id_owner, c.id_release, c.role
            FROM (
                SELECT id_artist, id_release, role FROM release_credits
                UNION
                SELECT id_artist, id_release, role FROM release_track_artists
            ) c
            INNER JOIN collection_items ci ON ci.id_release = c.id_release
            INNER JOIN release_artists ra ON ra.id_release = c.id_release
            WHERE c.id_artist NOT IN {NOBODY} AND ra.id_artist NOT IN {NOBODY}
                AND NOT EXISTS (
                    SELECT 1 FROM release_artists own
                    WHERE own.id_release = c.id_release AND own.id_artist = c.id_artist
                )
            ORDER BY ALL
        """
        credits = defaultdict(list)
        for person, owner, id_release, role in self.read_sql(sql).rows():
            if tuple(sorted((person, owner))) in relations:
                continue
            for part in on_the_record(role):
                if part not in credits[person, owner, id_release]:
                    credits[person, owner, id_release].append(part)
        return {key: roles for key, roles in credits.items() if roles}

    def _outside(self, collection: dict, relations: dict, credits: dict) -> set[int]:
        """Those outside the collection who tie artists in it together.

        Args:
            collection (dict): The artists of the collection.
            relations (dict): Who belongs to whom.
            credits (dict): Who is on whose record.

        Returns:
            set[int]: Who belongs to two artists of the collection, or plays on enough records, of
                more than one artist.
        """
        related, records, played_with = defaultdict(set), defaultdict(set), defaultdict(set)
        for one, other in relations:
            for outsider, artist in ((one, other), (other, one)):
                if outsider not in collection and artist in collection:
                    related[outsider].add(artist)
        for (person, artist, id_release), roles in credits.items():
            if person not in collection and artist in collection and plays(", ".join(roles)):
                records[person].add(id_release)
                played_with[person].add(artist)
        found = {i for i, artists in related.items() if len(artists) > 1}
        found |= {
            i
            for i, on in records.items()
            if len(on) >= MUSICIAN_RECORDS and len(played_with[i]) > 1
        }
        return found - set(NOBODY)

    def _store(self, names: dict, collection: dict, points: set, edges: list) -> None:
        """Stores the network.

        Args:
            names (dict): The name per artist.
            collection (dict): The number of records per artist of the collection.
            points (set): The artists in the network.
            edges (list): What ties them.
        """
        tables = {
            "artist_vertex": (
                "id_artist BIGINT, name_artist VARCHAR, in_collection INT, "
                "qty_collection_items INT",
                [
                    (i, names[i], int(i in collection), collection.get(i, 0))
                    for i in sorted(points)
                ],
            ),
            "artist_edge": (
                "id_artist_from BIGINT, id_artist_to BIGINT, relation_type VARCHAR, "
                "id_release BIGINT, detail VARCHAR",
                edges,
            ),
        }
        for name_table, (columns, rows) in tables.items():
            self.drop_table(name_table=name_table)
            self.execute_sql(f"CREATE TABLE {name_table} ({columns})")
            if rows:
                names_columns = [column.split()[0] for column in columns.split(", ")]
                df = pl.DataFrame(rows, schema=names_columns, orient="row", infer_schema_length=None)
                self.store_append(df=df, name_table=name_table)
