"""Reads the albums of the collection for what a load derives of them."""

from collections import defaultdict

from db_operations import DBStorage

from app_explorer.instruments import played
from app_explorer.missing import SQL_ALBUM
from app_explorer.names import NOBODY, plain_name
from app_explorer.roles import on_the_record, plays

from .alike import leader
from .same_artist import ones


def middle_half(years: list) -> tuple[int | None, int | None]:
    """The first and the last year of the middle half. Those say more than the first and the last of all."""
    years = sorted(years)
    if not years:
        return None, None
    return years[len(years) // 4], years[-(len(years) // 4) - 1]


class Albums(DBStorage):
    """The albums of the collection, each once, however many pressings of it there are.

    An album has a number from 0, in the order they were added, and what is read is by that number.

    Attributes:
        ids (list): The id of each album: that of the master, or minus that of the release without one.
        first (list): The release of each album that was added first.
        album_of (dict): The number of the album per release.
        styles (dict): The styles of an album, of all its pressings.
        one (dict): The one name that each other name of an artist counts as: see `same_artist.py`.
        artists (dict): The ids of the artists an album is by, under the names on it.
        by (dict): The same, with one id for all names of an artist.
        people (dict): The ids of everyone on it, its artists included, with one id for all names of someone.
        names (dict): The name per id, without the number that tells namesakes apart.
    """

    def __init__(self, file_db: str, by_name: bool = False) -> None:
        """Reads the albums.

        Args:
            file_db (str): The path to the database file.
            by_name (bool): Whether each name counts by itself, as for finding out which are of one artist.
        """
        super().__init__(file_db)
        first, self.album_of = self._albums()
        self.ids, self.first = list(first), list(first.values())
        self.styles = self._styles()
        self.one = {} if by_name else ones(self)
        self.artists, people, self.names = self._people()
        self.by, self.people = self.as_one(self.artists), self.as_one(people)

    def as_one(self, having: dict) -> dict[int, set]:
        """The same, with one id for all names of an artist."""
        return {key: {self.one.get(id_, id_) for id_ in ids} for key, ids in having.items()}

    def groups(self) -> set:
        """The ids that are a group."""
        sql = "SELECT id_artist FROM artist WHERE is_group = 1"
        return set(self.members()) | {id_ for (id_,) in self.read_sql(sql).rows()}

    def players(self) -> dict[int, set]:
        """Who plays or sings on each album, its artists included, each once whatever their names. A group is no player."""
        groups = self.groups()
        found = {album: by - groups for album, by in self.artists.items()}
        for id_release, id_artist, _, role in self._credits():
            if id_artist not in groups and plays(role):
                found.setdefault(self.album_of[id_release], set()).add(id_artist)
        return self.as_one(found)

    def instruments(self) -> dict[tuple, set]:
        """What someone plays or sings on an album, by the album and the person, as far as the credits say it."""
        found = {}
        for id_release, id_artist, _, role in self._credits():
            if names := played(role):
                found.setdefault((self.album_of[id_release], self.one.get(id_artist, id_artist)), set()).update(names)
        return found

    def leaders(self, artists: dict | None = None) -> dict[int, set]:
        """The artists of each album, where a group named after a member counts as that member, and all names of an artist as one.

        Args:
            artists (dict | None): The artists per album, when it is not about those of the collection.
        """
        members = self.members()
        artists = self.artists if artists is None else artists
        return self.as_one({album: {leader(artist, self.names, members) for artist in by} for album, by in artists.items()})

    def named_after(self) -> dict[int, int]:
        """The groups that are named after a member, with that member."""
        members = self.members()
        found = {group: leader(group, self.names, members) for group in members}
        return {group: member for group, member in found.items() if member != group}

    def members_playing(self) -> dict[int, dict]:
        """Who plays on the albums of an artist they belong to.

        Returns:
            dict[int, dict]: Per person the artists they are a member of, or are themselves, each with
                the albums they play on. A group named after a member is that member, as in `leaders`.
        """
        members, players, leaders = self.members(), self.players(), self.leaders()
        persons = self.as_one(members)
        found = defaultdict(lambda: defaultdict(set))
        for album, by in self.artists.items():
            for artist in by:
                head = leader(artist, self.names, members)
                head = self.one.get(head, head)
                for person in persons.get(artist, set()) & players.get(album, set()):
                    found[person][head].add(album)
            for head in leaders[album] - members.keys():
                # Also without a credit, an album is by who it is named after
                found[head][head].add(album)
        return {person: dict(albums) for person, albums in found.items()}

    def years(self) -> dict[int, int]:
        """The earliest year that is known of each album."""
        sql = """
            SELECT ci.id_release, LEAST(
                MIN(IF(ci.year_released > 0, ci.year_released, NULL)),
                MIN(IF(r.year > 0, r.year, NULL)),
                MIN(IF(am.year > 0, am.year, NULL))
            )
            FROM collection_items ci
            LEFT JOIN release r ON r.id_release = ci.id_release
            LEFT JOIN artist_masters am
            ON am.type = 'master' AND am.id_master = COALESCE(NULLIF(ci.id_master, 0), r.id_master)
            GROUP BY ci.id_release
        """
        years = {}
        for id_release, year in self.read_sql(sql).rows():
            if year:
                album = self.album_of[id_release]
                years[album] = min(year, years.get(album, year))
        return years

    def members(self) -> dict[int, set]:
        """The members per group."""
        members = defaultdict(set)
        sql = "SELECT id_artist, id_member FROM artist_members UNION SELECT id_group, id_artist FROM artist_groups"
        for group, member in self.read_sql(sql).rows():
            members[group].add(member)
        return dict(members)

    def _credits(self) -> list:
        """Who is named on the records of the collection: the release, the id, the name and the role."""
        sql = f"""
            SELECT id_release, id_artist, name_artist, role FROM release_credits WHERE id_artist NOT IN {NOBODY}
            UNION
            SELECT id_release, id_artist, name_artist, role FROM release_track_artists WHERE id_artist NOT IN {NOBODY}
            ORDER BY ALL
        """
        return [row for row in self.read_sql(sql).rows() if row[0] in self.album_of]

    def _albums(self) -> tuple[dict, dict]:
        """The albums of the collection.

        Returns:
            tuple[dict, dict]: Per id of an album the release that was added first, in the order they
                were added, and per release the number of its album.
        """
        sql = f"""
            SELECT pressing.id_release, pressing.id_album FROM {SQL_ALBUM} pressing
            INNER JOIN collection_items ci ON ci.id_release = pressing.id_release
            GROUP BY ALL
            ORDER BY MIN(ci.date_added) NULLS LAST, pressing.id_release
        """
        pressings = self.read_sql(sql).rows()
        first = {}
        for id_release, id_album in pressings:
            first.setdefault(id_album, id_release)
        place = {id_album: i for i, id_album in enumerate(first)}
        return first, {id_release: place[id_album] for id_release, id_album in pressings}

    def _styles(self) -> dict[int, set]:
        """The styles per album, of all its pressings."""
        styles = defaultdict(set)
        for id_release, name in self.read_sql("SELECT id_release, name_style FROM release_styles").rows():
            if name and id_release in self.album_of:
                styles[self.album_of[id_release]].add(name)
        return dict(styles)

    def _people(self) -> tuple[dict, dict, dict]:
        """Who the albums are by, and who is on them.

        Returns:
            tuple[dict, dict, dict]: The ids of the artists per album, those of everyone on it, the
                artists included, and the name per id.
        """
        artists, people = defaultdict(set), defaultdict(set)
        # The one an artist has at Discogs goes before the one on a record, and that before the one in a group
        sql = "SELECT DISTINCT id_member, name_member FROM artist_members ORDER BY ALL"
        names = {id_: plain_name(name) for id_, name in self.read_sql(sql).rows()}
        for id_release, id_artist, name, role in self._credits():
            if on_the_record(role):
                people[self.album_of[id_release]].add(id_artist)
                names[id_artist] = plain_name(name)
        sql = f"""
            SELECT ra.id_release, ra.id_artist, a.name_artist FROM release_artists ra
            LEFT JOIN artist a ON a.id_artist = ra.id_artist
            WHERE ra.id_artist NOT IN {NOBODY}
        """
        for id_release, id_artist, name in self.read_sql(sql).rows():
            if id_release in self.album_of:
                artists[self.album_of[id_release]].add(id_artist)
                people[self.album_of[id_release]].add(id_artist)
                if name:
                    names[id_artist] = plain_name(name)
        return dict(artists), dict(people), names
