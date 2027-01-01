"""The queries behind the people on the records: who plays, sings, arranges, conducts or produces, and who made the sound and the look."""

from collections import Counter

from app_explorer.instruments import key_of, parts_played
from app_explorer.missing import SQL_PRESSINGS
from app_explorer.names import NOBODY, name_without_page, plain_name
from app_explorer.roles import is_producer, made, on_the_record, plays, work_order
from db_operations import DBStorage

from .artists import SQL_ALBUMS, SQL_MEMBERS, SQL_PICTURE
from .label_names import labels_of
from .paging import divide
from .tape import TRACKS, on_most, tape

# Who is named on which record, on the whole of it or on a track
SQL_CREDITS = """(
    SELECT id_artist, id_release, name_artist, role FROM release_credits
    UNION
    SELECT id_artist, id_release, name_artist, role FROM release_track_artists
)"""

# On this many records of others, someone is in the list
QTY_RECORDS = 2
QTY_PER_PAGE = 100
# So many roles are what someone mostly does, and so many people someone is often together with
QTY_ROLES = 3
QTY_TOGETHER = 6
# Of who a search finds besides those in the list
QTY_OTHERS = 10
# So many labels someone mostly worked for
QTY_LABELS = 6


class People(DBStorage):
    """Who is on the records of the collection, by the credits that also make a tie in the network, and who worked on them.

    A record is an album here: who is on one pressing of it is on the album, and two pressings are one.
    """

    def all(self, text_search: str = "", page: int = 1) -> dict:
        """A page of who is on several records of others, those on the most first.

        Args:
            text_search (str): Text in the name. Empty for everyone.
            page (int): Which page, from 1. One past the end gives the last one.

        Returns:
            dict: The `people`, each with `qty_records`, the `roles` they have on most of them
                and their picture, the `page`, and how many `pages` and people (`qty`) there are. On the
                first page, `tape` has the first of them as tracks on a tape, and `example` the album that
                it opens with, as `on_most` gives it. On the last page of a search, `others` has who is on
                the records and not in the list, as `_not_listed` gives them, and `qty_others` how many.
        """
        text_search = text_search.strip().casefold()
        listed = self._on_several()
        found = [person for person in listed if text_search in person["name_artist"].casefold()]
        page, pages = divide(len(found), QTY_PER_PAGE, page)
        shown = found[(page - 1) * QTY_PER_PAGE : page * QTY_PER_PAGE]
        for person in shown:
            credits = person["credits"]
            person["qty_records"] = len(credits)
            person["roles"] = mostly(credits)
        self._add_pictures(shown)
        first = shown[:TRACKS] if page == 1 else []
        records = self._records({c["id_release"] for person in first for c in person["credits"]})
        for record in records.values():
            record["artists"] = [
                plain_name(by["name_artist"]) if by["name_artist"] else name_without_page(by["id_artist"]) for by in record["artists"]
            ]
        found_tape = tape(first, records)
        for person in shown:
            del person["credits"]
        others, qty_others = [], 0
        if text_search and page == pages:
            others, qty_others = self._not_listed(text_search, {person["id_artist"] for person in listed})
        return {
            "people": shown, "qty": len(found), "page": page, "pages": pages, "tape": found_tape,
            "example": on_most(found_tape) if found_tape else None, "others": others, "qty_others": qty_others,
        }

    def _not_listed(self, text: str, listed: set) -> tuple[list, int]:
        """Who is on the records with a text in their name, and not in the list, with what tells why.

        Args:
            text (str): The text, without capitals.
            listed (set): The ids of who is in the list.

        Returns:
            tuple[list, int]: Those on the most albums first, and how many there are in all. Each has on
                how many albums they are (`qty_records`), how many of those are their own or of a group of
                theirs (`qty_own`), how many are by others (`qty_by_others`), without what does not count, on
                how many they made the sound or the look (`qty_made`), their picture, and `has_page`. With no
                album in any of these, only other work is known of them.
        """
        sql = f"""
            WITH named AS (
                SELECT id_artist, id_release, name_artist FROM {SQL_CREDITS}
                UNION SELECT id_artist, id_release, NULL FROM release_artists
            )
            SELECT named.id_artist, COALESCE(MAX(a.name_artist), MIN(named.name_artist)) AS name, COUNT(DISTINCT pressing.id_album) AS qty
            FROM named
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = named.id_release
            LEFT JOIN artist a ON a.id_artist = named.id_artist
            WHERE named.id_artist NOT IN {NOBODY}
            GROUP BY named.id_artist HAVING name IS NOT NULL
        """
        found = [
            {"id_artist": id_, "name_artist": plain_name(name), "qty_records": qty}
            for id_, name, qty in self.read_sql(sql).iter_rows() if id_ not in listed
        ]
        found = [person for person in found if text in person["name_artist"].casefold()]
        found = most_first(found)
        shown = found[:QTY_OTHERS]
        if not shown:
            return [], 0
        ids = ", ".join(str(person["id_artist"]) for person in shown)
        worked = self._worked(f"AND c.id_artist IN ({ids})")
        by_others = {}
        for credit in worked:
            if credit["roles"] and not credit["is_own"]:
                by_others.setdefault(credit["id_artist"], set()).add(credit["id_release"])
        known, records = self._known([person["id_artist"] for person in shown])
        made_on = Counter(credit["id_artist"] for credit in worked if credit["is_made"])
        # Also work on albums of their own gives someone a page
        with_work = {credit["id_artist"] for credit in worked}
        for person in shown:
            id_ = person["id_artist"]
            theirs = by_others.get(id_, set())
            person["qty_made"] = made_on[id_]
            person["qty_by_others"] = len(theirs)
            person["qty_own"] = len(records.get(id_, set()) - theirs)
            person["has_page"] = id_ in known or id_ in with_work
            person["has_artist_page"] = id_ in known and known[id_]["has_artist_page"]
        self._add_pictures(shown)
        return shown, len(found)

    def often(self, qty: int, choose) -> dict | None:
        """One of those who are on the most records of others.

        Args:
            qty (int): Of how many it is one.
            choose: Gives one of a list.

        Returns:
            dict | None: The person, with `qty_records`, by how many artists those are
                (`qty_artists`), without "Various" and the like, and their picture. None without anyone.
        """
        found = self._on_several()[:qty]
        if not found:
            return None
        person = choose(found)
        ids = [credit["id_release"] for credit in person.pop("credits")]
        sql = f"""
            SELECT COUNT(DISTINCT ra.id_artist) FROM release_artists ra
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
            WHERE ra.id_artist NOT IN {NOBODY} AND pressing.id_first IN ({", ".join(map(str, ids))})
        """
        self._add_pictures([person])
        return person | {"qty_records": len(ids), "qty_artists": self.read_sql(sql).item()}

    def without_own_record(self) -> list:
        """Who plays on albums by others, and has none under their own name.

        Returns:
            list: Each their `id_artist`, `name_artist`, and the `records` of others that they play on, as `person` has them.
        """
        own = set(self.read_sql("SELECT DISTINCT id_artist FROM release_artists")["id_artist"])
        people = {}
        for credit in self._worked():
            if credit["plays"] and not credit["is_own"] and credit["id_artist"] not in own:
                person = people.setdefault(credit["id_artist"], {"id_artist": credit["id_artist"], "name_artist": credit["name_artist"], "records": set()})
                person["records"].add(credit["id_release"])
        return list(people.values())

    def _on_several(self) -> list:
        """Who is on several records of others, those on the most first, each with their `credits`."""
        people = {}
        for credit in self._credits():
            if not credit["is_own"]:
                person = people.setdefault(credit["id_artist"], {"credits": []} | self._who(credit))
                person["credits"].append(credit)
        found = [person for person in people.values() if len(person["credits"]) >= QTY_RECORDS]
        return sorted(
            found,
            key=lambda person: (
                -len(person["credits"]),
                person["name_artist"].casefold(),
                person["id_artist"],
            ),
        )

    def person(self, id_artist: int) -> dict | None:
        """Someone on the records, or behind their sound and look, with what they did on each.

        Args:
            id_artist (int): The id of the person at Discogs.

        Returns:
            dict | None: Each album is in one of three, by the year of the music: the `records` of others that
                they play on, the `made` ones of others that they only worked on, and `own_records`: those under
                their own name, or of a group they are in. `on_record` has the ids of those they are on by the
                rules of the network, and `plays` tells whether they play on any. None for who did nothing of this.
        """
        credits = self._worked("AND c.id_artist = :id", id=id_artist)
        if not credits:
            return None
        records = self._records({credit["id_release"] for credit in credits})
        found = {"records": [], "made": [], "own_records": []}
        for credit in credits:
            part = "own_records" if credit["is_own"] else "made" if credit["is_made"] else "records"
            found[part].append(records[credit["id_release"]] | {"roles": credit["does"] if part == "made" else credit["all"]})
        for part in found.values():
            part.sort(key=by_year)
        person = self._who(credits[0]) | found | {
            "on_record": [credit["id_release"] for credit in credits if credit["roles"]],
            "plays": any(credit["plays"] for credit in credits),
        }
        self._add_pictures([person])
        return person

    def labels_of_maker(self, id_artist: int) -> list:
        """The labels that someone made the sound or the look of the most albums for, without playing on them.

        Returns:
            list: Those with the most first, each with its `id_label`, its `name` and its `qty_albums`.
                Empty for who did so on one album.
        """
        pressings = [credit for credit in self._worked("AND c.id_artist = :id", id=id_artist) if credit["is_made"]]
        if len(pressings) < QTY_RECORDS:
            return []
        ids = ", ".join(str(credit["id_release"]) for credit in pressings)
        sql = f"""
            SELECT DISTINCT c.id_release FROM {SQL_CREDITS} c
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = c.id_release
            WHERE c.id_artist = :id AND pressing.id_first IN ({ids})
        """
        return labels_of(self, self.read_sql(sql, id=id_artist)["id_release"].to_list())[:QTY_LABELS]

    def makers_of(self, id_release: int) -> list:
        """Who made the sound and the look of this pressing, also those who play on it.

        Args:
            id_release (int): The id of the record.

        Returns:
            list: In the order of the work, from producing to the artwork, each with what they did (`does`).
        """
        found = [credit for credit in self._worked("AND c.id_release = :id", per_pressing=True, id=id_release) if credit["does"]]
        found.sort(key=lambda credit: (work_order(credit["does"]), credit["name_artist"].casefold(), credit["id_artist"]))
        return [self._who(credit) | {"does": credit["does"]} for credit in found]

    def named(self, text: str) -> list:
        """The people with a text in their name who are on several albums, whether they play or worked on them.

        Args:
            text (str): The text.

        Returns:
            list: Those without a page as an artist, on the most albums first, each with `qty_records`.
        """
        text = text.casefold()
        sql = f"""
            SELECT DISTINCT c.id_artist, COALESCE(a.name_artist, c.name_artist) AS name FROM {SQL_CREDITS} c
            LEFT JOIN artist a ON a.id_artist = c.id_artist
            WHERE c.id_artist NOT IN {NOBODY}
        """
        ids = {id_ for id_, name in self.read_sql(sql).iter_rows() if text in plain_name(name).casefold()}
        if not ids:
            return []
        people = {}
        for credit in self._worked(f"AND c.id_artist IN ({', '.join(map(str, ids))})"):
            person = people.setdefault(credit["id_artist"], self._who(credit) | {"qty_records": 0})
            person["qty_records"] += 1
        found = [person for person in people.values() if person["qty_records"] >= QTY_RECORDS and not person["has_artist_page"]]
        return most_first(found)

    def about(self, person: dict) -> dict:
        """What the records of someone say about them, for the top of their page and its end.

        Args:
            person (dict): The person, as `person` gives them.

        Returns:
            dict: The `roles` they have on most records, the `first` and `last` year of the music,
                None without one, the `groups` they are in that the collection has records of, how
                many those are (`qty_groups`), whether all their `own_records` are by those groups
                (`only_groups`), and who they are on several records with (`together`), each with
                `qty_records` and their picture.
        """
        records = person["records"] + person["made"] + person["own_records"]
        years = [record["year"] for record in records if record["year"]]
        groups = self._groups_with_records(person["id_artist"])
        by_groups = {id_ for group in groups for id_ in group["records"]}
        return {
            # Next to other work, that of a producer has the same name everywhere
            "roles": mostly(
                [{"roles": dict.fromkeys("Production" if is_producer(role) else role for role in record["roles"])} for record in records]
                if person["made"] else records
            ),
            "first": min(years, default=None),
            "last": max(years, default=None),
            "groups": groups,
            "qty_groups": len(by_groups),
            "only_groups": all(record["id_release"] in by_groups for record in person["own_records"]),
            "together": self._together(person["id_artist"], person["on_record"]),
        }

    def _groups_with_records(self, id_artist: int) -> list:
        """The groups someone is or was in that the collection has records of, by name."""
        sql = f"""
            SELECT DISTINCT a.id_artist, a.name_artist, pressing.id_first FROM {SQL_MEMBERS} g
            INNER JOIN artist a ON a.id_artist = g.id_group
            INNER JOIN release_artists ra ON ra.id_artist = a.id_artist
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
            WHERE g.id_member = :id
        """
        groups = {}
        for id_group, name, id_release in self.read_sql(sql, id=id_artist).iter_rows():
            group = groups.setdefault(id_group, {"id_artist": id_group, "name_artist": plain_name(name), "records": []})
            group["records"].append(id_release)
        return sorted(groups.values(), key=lambda group: (group["name_artist"].casefold(), group["id_artist"]))

    def _together(self, id_artist: int, ids: list) -> list:
        """Who else is on several of these records, those on the most first."""
        if not ids:
            return []
        credits = self._credits(f"AND c.id_artist <> :id AND pressing.id_first IN ({', '.join(map(str, ids))})", id=id_artist)
        qty = Counter(credit["id_artist"] for credit in credits)
        people = {credit["id_artist"]: self._who(credit) for credit in credits}
        found = [person | {"qty_records": qty[id_]} for id_, person in people.items() if qty[id_] >= QTY_RECORDS]
        found = most_first(found)[:QTY_TOGETHER]
        self._add_pictures(found)
        return found

    def of_record(self, id_release: int) -> list:
        """Who is on this pressing of a record, the artists it is by included.

        Args:
            id_release (int): The id of the record.

        Returns:
            list: Each person once, by name, with their `roles` and picture, and what they `play`: per role what it is
                called (`name`) and the `key` of the instrument, None for what is none. Not who only produced it: that is
                in `makers_of`.
        """
        credits = self._credits("AND c.id_release = :id", per_pressing=True, counting=parts_played, id=id_release)
        people = [
            self._who(credit) | {"roles": list(dict.fromkeys(part for part, _ in credit["roles"])), "play": _named(credit["roles"])}
            for credit in credits if any(plays(part) for part, _ in credit["roles"])
        ]
        self._add_pictures(people)
        return sorted(people, key=lambda p: (p["name_artist"].casefold(), p["id_artist"]))

    def with_others(self, id_release: int) -> list:
        """Who is on a record, each with the other records of the collection they are on.

        Args:
            id_release (int): The id of the record.

        Returns:
            list: As `of_record` gives them, those on the most other records first, with those in
                `others`, by year. Records by an artist of this one do not count: they would be the
                same for every member of a group.
        """
        people = self.of_record(id_release)
        if not people:
            return []
        sql = f"SELECT id_artist FROM release_artists WHERE id_release = :id AND id_artist NOT IN {NOBODY}"
        by = ", ".join(str(id_) for id_ in self.read_sql(sql, id=id_release)["id_artist"]) or "NULL"
        others = {person["id_artist"]: [] for person in people}
        for credit in self._credits(f"""AND c.id_artist IN ({", ".join(map(str, others))})
            AND pressing.id_album NOT IN (
                SELECT p.id_album FROM pressing p INNER JOIN release_artists ra ON ra.id_release = p.id_release
                WHERE ra.id_artist IN ({by})
            )
            AND pressing.id_album IS DISTINCT FROM (SELECT id_album FROM pressing WHERE id_release = :id)""", id=id_release):
            others[credit["id_artist"]].append(credit["id_release"])
        records = self._records({id_ for ids in others.values() for id_ in ids})
        for person in people:
            person["others"] = sorted((records[id_] for id_ in others[person["id_artist"]]), key=by_year)
        return sorted(people, key=lambda person: -len(person["others"]))

    def you_know(self, by: list, credits: list) -> list:
        """Who made an album that is missing, of those who are on the records of the collection.

        Args:
            by (list): The ids of the artists it is by.
            credits (list): Who Discogs names with its tracks, each with an `id_artist` and a `role`.

        Returns:
            list: Each person once with their picture: first who it is `by`, then those on the most
                records of others. `roles` is what they do on it, `qty_records` on how many records
                they are, and `others` has those records by year. For who only plays on it, records by
                the artists of the album are not in `others`: they would be the same for every member
                of a group.
        """
        roles = {id_: [] for id_ in by} | _roles_on(credits)
        people, records = self._known(roles)
        shown = self._records({id_ for some in records.values() for id_ in some})
        made_by = {id_: {one["id_artist"] for one in record["artists"]} for id_, record in shown.items()}
        found = []
        for id_artist, person in people.items():
            theirs = records[id_artist]
            others = [shown[id_] for id_ in (theirs if id_artist in by else _by_others(theirs, made_by, by))]
            found.append(
                person
                | {"roles": roles[id_artist], "qty_records": len(records[id_artist]), "others": sorted(others, key=by_year)}
            )
        self._add_pictures(found)
        return sorted(found, key=lambda p: (p["id_artist"] not in by, -len(p["others"]), p["name_artist"].casefold(), p["id_artist"]))

    def on_albums(self, albums: dict) -> dict:
        """Who is on albums that are missing, of those who are on records of the collection by others.

        Args:
            albums (dict): Per type and id of the album, the ids of the artists it is by.

        Returns:
            dict: Per album with anyone the people, those on the most records first, each with their
                `roles` on it and on how many records they are that are not by an artist of the album
                (`qty_others`).
        """
        if not albums:
            return {}
        credits = {}
        asked = ", ".join(f"('{type_album}', {int(id_album)})" for type_album, id_album in albums)
        sql = f"SELECT type, id_album, id_artist, role FROM album_track_artists WHERE (type, id_album) IN ({asked}) ORDER BY rowid"
        for credit in self.read_sql(sql).iter_rows(named=True):
            key = credit["type"], credit["id_album"]
            if credit["id_artist"] not in albums[key]:
                credits.setdefault(key, []).append(credit)
        roles = {key: _roles_on(some) for key, some in credits.items()}
        people, records = self._known({id_ for some in roles.values() for id_ in some})
        made_by = {}
        sql = f"""
            SELECT ra.id_artist, pressing.id_first FROM release_artists ra
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
        """
        for id_artist, id_release in self.read_sql(sql).iter_rows():
            made_by.setdefault(id_release, set()).add(id_artist)
        found = {}
        for key, some in roles.items():
            known = [
                people[id_] | {"roles": does, "qty_others": len(_by_others(records[id_], made_by, albums[key]))}
                for id_, does in some.items() if id_ in people
            ]
            known = [person for person in known if person["qty_others"]]
            if known:
                found[key] = sorted(known, key=lambda p: (-p["qty_others"], p["name_artist"].casefold(), p["id_artist"]))
        return found

    def _known(self, ids) -> tuple[dict, dict]:
        """Who of these is on a record of the collection, or made one.

        Args:
            ids: The ids of the people.

        Returns:
            tuple[dict, dict]: Per id who it is, and the ids of the records.
        """
        ids = ", ".join(str(int(id_)) for id_ in ids) or "NULL"
        people, records = {}, {}
        for credit in self._credits(f"AND c.id_artist IN ({ids})"):
            people[credit["id_artist"]] = self._who(credit)
            records.setdefault(credit["id_artist"], set()).add(credit["id_release"])
        # Who a record is by does not need to have a credit on it
        sql = f"""
            SELECT DISTINCT ra.id_artist, a.name_artist, pressing.id_first FROM release_artists ra
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
            WHERE ra.id_artist IN ({ids})
        """
        for id_artist, name, id_release in self.read_sql(sql).iter_rows():
            people[id_artist] = {"id_artist": id_artist, "name_artist": plain_name(name), "has_artist_page": True}
            records.setdefault(id_artist, set()).add(id_release)
        return people, records

    def _add_pictures(self, people: list) -> None:
        """Adds `url_image` and `url_image_small` to people, None for who has no picture.

        Until a load has fetched someone's picture, the small one counts that Discogs gives with a
        member, a group or another name.

        Args:
            people (list): The people, each with an `id_artist`.
        """
        ids = ", ".join(str(int(person["id_artist"])) for person in people) or "NULL"
        sql = f"""
            SELECT id_artist, url_image, COALESCE(NULLIF(url_image_150, ''), url_image) AS small
            FROM {SQL_PICTURE} WHERE id_artist IN ({ids})
            UNION ALL
            SELECT id_artist, MIN(url), MIN(url) FROM (
                SELECT id_alias AS id_artist, url_thumbnail AS url FROM artist_aliases
                UNION SELECT id_member, url_thumbnail FROM artist_members
                UNION SELECT id_group, url_thumbnail FROM artist_groups
            )
            WHERE url <> '' AND id_artist IN ({ids})
                AND id_artist NOT IN (SELECT id_artist FROM artist_images)
            GROUP BY id_artist
        """
        pictures = {id_: (url, small) for id_, url, small in self.read_sql(sql).iter_rows()}
        for person in people:
            person["url_image"], person["url_image_small"] = pictures.get(
                person["id_artist"], (None, None)
            )

    @staticmethod
    def _who(credit: dict) -> dict:
        return {key: credit[key] for key in ("id_artist", "name_artist", "has_artist_page")}

    def _credits(self, condition: str = "", per_pressing: bool = False, counting=on_the_record, **parameters) -> list:
        """Who is on which record of the collection, once per person and record.

        Args:
            condition (str): What to narrow the credits `c` to, with a `:name` for each value. Which
                record each is on is in `pressing`: see `SQL_PRESSINGS`.
            per_pressing (bool): Whether each pressing is a record by itself. Otherwise those of an
                album are together, under the one that was added first.
            counting: Gives the parts of a role that count.
            **parameters: The values.

        Returns:
            list: Per person and record the `roles` that count, without who only has other ones.
                `is_own` is for a record under their own or another name, or of a group they are in.
        """
        sql = f"""
            WITH pressing AS MATERIALIZED {SQL_PRESSINGS},
            belongs AS (
                SELECT id_artist AS one, id_alias AS other FROM artist_aliases
                UNION SELECT id_group, id_member FROM {SQL_MEMBERS}
            ),
            own AS (
                SELECT one AS id_artist, other AS id_owner FROM belongs
                UNION SELECT other, one FROM belongs
            )
            SELECT c.id_artist, {"c.id_release" if per_pressing else "pressing.id_first"} AS id_release, c.role,
                COALESCE(a.name_artist, c.name_artist) AS name_artist,
                a.id_artist IS NOT NULL AND c.id_artist IN (
                    SELECT ra.id_artist FROM release_artists ra
                    INNER JOIN pressing p ON p.id_release = ra.id_release
                ) AS has_artist_page,
                (c.id_artist, pressing.id_album) IN (
                    SELECT (ra.id_artist, p.id_album) FROM release_artists ra
                    INNER JOIN pressing p ON p.id_release = ra.id_release
                    UNION
                    SELECT (own.id_artist, p.id_album) FROM release_artists ra
                    INNER JOIN pressing p ON p.id_release = ra.id_release
                    INNER JOIN own ON own.id_owner = ra.id_artist
                ) AS is_own
            FROM {SQL_CREDITS} c
            INNER JOIN pressing ON pressing.id_release = c.id_release
            LEFT JOIN artist a ON a.id_artist = c.id_artist
            WHERE c.id_artist NOT IN {NOBODY}
                {condition}
            ORDER BY c.id_artist, 2, c.role
        """
        found = {}
        for row in self.read_sql(sql, **parameters).iter_rows(named=True):
            counts = counting(row.pop("role"))
            if not counts:
                continue
            credit = found.setdefault((row["id_artist"], row["id_release"]), row | {"roles": []})
            credit["roles"] += [part for part in counts if part not in credit["roles"]]
        for credit in found.values():
            credit["name_artist"] = plain_name(credit["name_artist"])
        return list(found.values())

    def _worked(self, condition: str = "", per_pressing: bool = False, **parameters) -> list:
        """Who is on which record, or made its sound or its look, once per person and record.

        The arguments are those of `_credits`.

        Returns:
            list: As `_credits` gives it. `roles` are those that count for the network, `does` is what they did
                for the sound and the look, as `made` names it, and `all` has both. `plays` tells whether they
                play on it, and `is_made` is for a record of others that they do not play on.
        """
        found = self._credits(condition, per_pressing, counting=_both, **parameters)
        for credit in found:
            both = credit["roles"]
            credit["roles"] = [role for is_made, role in both if not is_made]
            credit["does"] = [role for is_made, role in both if is_made]
            has_producer = any(map(is_producer, credit["roles"]))
            credit["all"] = credit["roles"] + [role for role in credit["does"] if role != "Production" or not has_producer]
            credit["plays"] = any(map(plays, credit["roles"]))
            if not credit["does"] and not credit["plays"]:
                # A producer whose role is not in `made`, such as an assistant
                credit["does"] = credit["roles"]
            credit["is_made"] = not credit["is_own"] and not credit["plays"]
        return found

    def _records(self, ids: set) -> dict:
        """What the pages show of albums in the collection.

        Args:
            ids (set): The albums, each by its pressing that was added first.

        Returns:
            dict: Per id the `title`, the `year` of the music, `url_thumb`, `url_cover`,
                `qty_pressings`, `qty_copies` and the `artists` by name, whose `name_artist` is None for who has no page.
        """
        listed = ", ".join(map(str, ids)) or "NULL"
        sql = f"""
            SELECT id_release, title, year, url_thumb, url_cover, qty_pressings, qty_copies
            FROM {SQL_ALBUMS} WHERE id_release IN ({listed})
        """
        records = {row["id_release"]: row | {"artists": []} for row in self.read_sql(sql).to_dicts()}
        sql = f"""
            SELECT DISTINCT pressing.id_first AS id_release, ra.id_artist, a.name_artist FROM release_artists ra
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
            LEFT JOIN artist a ON a.id_artist = ra.id_artist
            WHERE pressing.id_first IN ({listed}) ORDER BY a.name_artist
        """
        for row in self.read_sql(sql).to_dicts():
            if row["id_release"] in records:
                records[row["id_release"]]["artists"].append(row)
        return records


def _named(parts: list) -> list:
    """What someone plays by the `parts` of their roles, each once: "Hammond Organ" for an "Organ [Hammond]"."""
    names = {}
    for part, instrument in parts:
        known = instrument is not None
        # Another word for it stays as it is on the sleeve, unless the remark says what it is
        is_other = known and instrument not in dict(parts_played(part)).values()
        names.setdefault(instrument if is_other else part, key_of(instrument) if known else None)
    return [{"name": name, "key": key} for name, key in names.items()]


def _roles_on(credits: list) -> dict:
    """Who is on an album that is missing, by the credits that count: per id the roles, each once."""
    roles = {}
    for credit in credits:
        counts = on_the_record(credit["role"])
        if counts and credit["id_artist"] not in (None, *NOBODY):
            known = roles.setdefault(credit["id_artist"], [])
            known += [role for role in counts if role not in known]
    return roles


def _by_others(records: set, made_by: dict, by: list) -> list:
    """The records that are not by an artist of the album.

    Those would be the same for every member of a group.

    Args:
        records (set): The ids of the records someone is on.
        made_by (dict): Per record the ids of the artists it is by.
        by (list): The ids of the artists of the album.
    """
    return [id_ for id_ in records if made_by.get(id_, set()).isdisjoint(by)]


def by_year(record: dict) -> tuple:
    """What to sort records by. One without a year comes last."""
    return record["year"] or 9999, record["title"] or "", record["id_release"]


def most_first(people: list) -> list:
    """People by on how many records they are, and then by name."""
    return sorted(people, key=lambda p: (-p["qty_records"], p["name_artist"].casefold(), p["id_artist"]))


def mostly(credits: list) -> list:
    """The roles that are on the most of these records, each of which has its `roles`."""
    roles = Counter(role for credit in credits for role in credit["roles"])
    return [role for role, _ in roles.most_common(QTY_ROLES)]


def _both(role: str) -> tuple:
    """The parts of a role that count for the network, and what it is for the sound and the look, each with which of the two."""
    return tuple((False, part) for part in on_the_record(role)) + tuple((True, work) for work in made(role))
