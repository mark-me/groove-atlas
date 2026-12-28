"""Derives the network of artists behind the Connections page."""

import random
import re
from collections import defaultdict

import igraph as ig
import polars as pl

from db_operations import DBStorage

from app_explorer.roles import on_the_record, plays
from .schema import VARIOUS

# From this many records, someone without a record of their own in the collection is in the network
MUSICIAN_RECORDS = 5
# How much a kind of tie weighs when the artists are divided into communities
WEIGHTS = {"name": 3, "member": 3, "together": 2, "credit": 1}
# How far apart artists with a tie are drawn, more or less, in pixels
DISTANCE = 60


class DeriveArtistNetwork(DBStorage):
    """Derives the network of artists, and the communities in it.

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
        """Makes the tables artist_vertex, artist_edge and artist_community."""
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
        graph = self._graph(points, edges)
        communities, centrality = self._communities(graph)
        places = self._places(graph, communities)
        edges = sorted(set(edges), key=str)
        self._store(names, collection, points, edges, communities, centrality, places)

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
            names |= {i: re.sub(r" \(\d+\)$", "", name or "?") for i, name in self.read_sql(sql).rows()}
        return names

    def _collection(self) -> dict[int, int]:
        """The artists of the collection, with their number of records."""
        sql = f"""
            SELECT ra.id_artist, COUNT(DISTINCT ra.id_release)
            FROM release_artists ra
            INNER JOIN collection_items ci ON ci.id_release = ra.id_release
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist <> {VARIOUS}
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
                AND a.id_artist <> {VARIOUS} AND b.id_artist <> {VARIOUS}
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
            WHERE c.id_artist NOT IN (0, {VARIOUS}) AND ra.id_artist <> {VARIOUS}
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
        return found - {VARIOUS}

    def _graph(self, points: set, edges: list) -> ig.Graph:
        """The artists with a tie, as a graph with one weighted line per pair.

        Args:
            points (set): The artists.
            edges (list): What ties them.

        Returns:
            ig.Graph: The graph, with id_artist on the points and weight on the lines.
        """
        weights = defaultdict(int)
        for one, other, kind in {edge[:3] for edge in edges}:
            weights[one, other] += WEIGHTS[kind]
        pairs = sorted(weights)
        ids = sorted({i for pair in pairs for i in pair} & points)
        index = {id_artist: i for i, id_artist in enumerate(ids)}
        graph = ig.Graph(n=len(ids), edges=[(index[a], index[b]) for a, b in pairs])
        graph.vs["id_artist"] = ids
        graph.es["weight"] = [weights[pair] for pair in pairs]
        return graph

    def _communities(self, graph: ig.Graph) -> tuple[dict[int, int], dict[int, float]]:
        """Divides the artists into communities: groups with more ties inside than to others.

        Args:
            graph (ig.Graph): The artists with a tie.

        Returns:
            tuple: Per artist its community, the largest being 1, and how central it is in there.
        """
        groups = []
        for component in graph.decompose():
            clusters = component.community_fastgreedy(weights="weight").as_clustering()
            groups += clusters.subgraphs()
        groups.sort(key=lambda group: (-group.vcount(), min(group.vs["id_artist"])))
        communities, centrality = {}, {}
        for number, group in enumerate(groups, start=1):
            communities |= dict.fromkeys(group.vs["id_artist"], number)
            strength = group.strength(weights="weight")
            centrality |= dict(zip(group.vs["id_artist"], map(float, strength)))
        return communities, centrality

    def _places(self, graph: ig.Graph, communities: dict) -> dict[int, tuple[float, float]]:
        """Where to draw each artist when the whole network is shown.

        Done here and not in the browser, which it would hold up for half a minute.

        Args:
            graph (ig.Graph): The artists with a tie.
            communities (dict): The community per artist, which are drawn together.

        Returns:
            dict: The x and y per artist.
        """
        if not graph.vcount():
            return {}
        ids = graph.vs["id_artist"]
        # Ties within a community pull harder, so that it stands out as a group
        pull = [
            weight * (3 if communities[ids[edge.source]] == communities[ids[edge.target]] else 0.3)
            for edge, weight in zip(graph.es, graph.es["weight"])
        ]
        # The same places for the same collection
        ig.set_random_number_generator(random.Random(1))
        try:
            layout = graph.layout_fruchterman_reingold(weights=pull, niter=1000, grid=False)
        finally:
            ig.set_random_number_generator(random)
        return {i: (x * DISTANCE, y * DISTANCE) for i, (x, y) in zip(ids, layout.coords)}

    def _store(
        self,
        names: dict,
        collection: dict,
        points: set,
        edges: list,
        communities: dict,
        centrality: dict,
        places: dict,
    ) -> None:
        """Stores the network. A community is named after its most central artists.

        Args:
            names (dict): The name per artist.
            collection (dict): The number of records per artist of the collection.
            points (set): The artists in the network.
            edges (list): What ties them.
            communities (dict): The community per artist.
            centrality (dict): How central each artist is in its community.
            places (dict): Where to draw each artist.
        """
        members = defaultdict(list)
        for id_artist, id_community in communities.items():
            members[id_community].append(id_artist)
        labels = {
            id_community: ", ".join(
                names[i]
                for i in sorted(
                    ids, key=lambda i: (i not in collection, -centrality[i], names[i])
                )[:3]
            )
            for id_community, ids in members.items()
        }
        tables = {
            "artist_vertex": (
                "id_artist BIGINT, name_artist VARCHAR, in_collection INT, "
                "qty_collection_items INT, id_community INT, centrality DOUBLE, "
                "x DOUBLE, y DOUBLE",
                [
                    (
                        i,
                        names[i],
                        int(i in collection),
                        collection.get(i, 0),
                        communities.get(i),
                        centrality.get(i),
                        *places.get(i, (None, None)),
                    )
                    for i in sorted(points)
                ],
            ),
            "artist_edge": (
                "id_artist_from BIGINT, id_artist_to BIGINT, relation_type VARCHAR, "
                "id_release BIGINT, detail VARCHAR",
                edges,
            ),
            "artist_community": (
                "id_community INT, name_community VARCHAR, qty_artists INT",
                [(i, labels[i], len(members[i])) for i in sorted(members)],
            ),
        }
        for name_table, (columns, rows) in tables.items():
            self.drop_table(name_table=name_table)
            self.execute_sql(f"CREATE TABLE {name_table} ({columns})")
            if rows:
                names_columns = [column.split()[0] for column in columns.split(", ")]
                df = pl.DataFrame(rows, schema=names_columns, orient="row", infer_schema_length=None)
                self.store_append(df=df, name_table=name_table)
