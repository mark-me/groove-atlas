"""Which members of a band play on which of its albums."""

from app_explorer.missing import SQL_PRESSINGS
from app_explorer.names import plain_name
from app_explorer.roles import plays

from .around import Around
from .people import _by_year

# A record with so many tracks is an album, and with fewer a single
TRACKS = 5
# There is something to say from so many albums with credits, with so many different line-ups
ALBUMS_WITH_CREDITS, LINE_UPS = 3, 2
# So many members are shown at first: those on the most albums
MEMBERS_SHOWN = 12


class WhoPlayed(Around):
    """Reads who of a band plays on its albums, by the credits."""

    def of_band(self, id_artist: int, with_kinds: bool = False) -> dict | None:
        """The line-ups of a band, album by album.

        Args:
            id_artist (int): The band.
            with_kinds (bool): Whether to leave out what Wikidata calls a compilation.

        Returns:
            dict | None: The `albums` by the year of the music, those without one last, each with whether it
                `has_credits` for a member. The `members` on them, by their first album and then by
                how many they are on, each with `albums`: the roles by the id of the album. Of those
                `is_shown` says whether they are among the first to show. And the names of the
                `others`, who are on none of these. None when there is too little to say.
        """
        members = {id_: plain_name(name) for id_, name in self._members(id_artist)}
        ids = self._albums_of(id_artist, with_kinds) if members else set()
        if len(ids) < ALBUMS_WITH_CREDITS:
            return None
        listed = ", ".join(map(str, ids))
        found = {}
        for credit in self._credits(f"AND c.id_artist IN ({', '.join(map(str, members))}) AND pressing.id_first IN ({listed})"):
            if roles := [role for role in credit["roles"] if plays(role)]:
                person = found.setdefault(credit["id_artist"], self._who(credit) | {"albums": {}})
                person["albums"][credit["id_release"]] = roles
        line_ups = {id_: frozenset(one for one, person in found.items() if id_ in person["albums"]) for id_ in ids}
        known = [line_up for line_up in line_ups.values() if line_up]
        if len(known) < ALBUMS_WITH_CREDITS or len(set(known)) < LINE_UPS:
            return None
        albums = sorted(self._records(ids).values(), key=_by_year)
        places = {album["id_release"]: place for place, album in enumerate(albums)}
        for album in albums:
            album["has_credits"] = bool(line_ups[album["id_release"]])
        people = sorted(found.values(), key=lambda one: (-len(one["albums"]), one["name_artist"].casefold()))
        for place, person in enumerate(people):
            person["is_shown"] = place < MEMBERS_SHOWN
        # Stable, so those with the same first album stay in the order of how many they are on
        people.sort(key=lambda one: (not one["is_shown"], min(places[id_] for id_ in one["albums"])))
        others = sorted((name for id_, name in members.items() if id_ not in found), key=str.casefold)
        return {"albums": albums, "members": people, "others": others}

    def _albums_of(self, id_artist: int, with_kinds: bool) -> set:
        """The albums of a band, each by its pressing that was added first, without the singles."""
        without = ""
        if with_kinds and self.table_exists("album_kind"):
            without = "AND pressing.id_album NOT IN (SELECT id_master FROM album_kind WHERE kind = 'compilation' AND id_master IS NOT NULL)"
        # A line without a position is a heading
        sql = f"""
            SELECT DISTINCT pressing.id_first FROM {SQL_PRESSINGS} pressing
            INNER JOIN release_tracks t ON t.id_release = pressing.id_release AND t.position <> ''
            WHERE pressing.id_album IN (
                SELECT p.id_album FROM {SQL_PRESSINGS} p
                INNER JOIN release_artists ra ON ra.id_release = p.id_release WHERE ra.id_artist = :id
            ) {without}
            GROUP BY pressing.id_first, pressing.id_release HAVING COUNT(*) >= {TRACKS}
        """
        return set(self.read_sql(sql, id=id_artist)["id_first"])
