"""One record or artist out of the collection, another each day, with ways to go on from there."""

import datetime as dt
import random
from collections import Counter, defaultdict

from .around import Around
from .artists import Artists
from .tuner import artists_of

# So many titles are named with a way on
NAMED = 2


class Today(Around):
    """Chooses what the pages of the collection open with.

    A way on is None without an answer. What has none of them is only chosen when all are like that.
    """

    def record(self, records: dict, day: dt.date | None, not_this: int | None = None) -> dict | None:
        """The record of a day.

        Args:
            records (dict): The collection, as `Tuner.records` gives it.
            day (dt.date | None): The day, None for one at random.
            not_this (int | None): A record to pass over, as long as there is another.

        Returns:
            dict | None: The record, with the day it was `added`. The ways on are `person`, who is
                on it and on other records, `same_year` and `missing`, by the first artist. None
                without a collection.
        """
        per_year = Counter(record["year"] for record in records.values() if record["year"])

        def ways(id_release: int) -> dict:
            record = records[id_release]
            by = {artist["id_artist"] for artist in record["artists"]}
            return {
                "person": self._person({id_release}, by, records),
                "same_year": self._same_year(id_release, records) if per_year[record["year"]] > 1 else None,
                "missing": self._missing(record["artists"][0]) if record["artists"] else None,
            }

        found = self._choose(records, "record", day, not_this, ways)
        if found is None:
            return None
        id_release, on = found
        return records[id_release] | on | {"added": self._added({id_release})}

    def artist(self, records: dict, day: dt.date | None, not_this: int | None = None) -> dict | None:
        """The artist of a day.

        Args:
            records (dict): The collection, as `Tuner.records` gives it.
            day (dt.date | None): The day, None for one at random.
            not_this (int | None): An artist to pass over, as long as there is another.

        Returns:
            dict | None: The artist, with their picture, `qty` of records, `first_year`, `last_year`,
                `styles` and the day the first was `added`. The ways on are `person`, who is on their
                records and on those of others, `group`, one that shares a member, and `missing`.
                None without an artist.
        """
        artists = {artist["id_artist"]: artist for artist in artists_of(records)}
        by_artist = defaultdict(set)
        for id_release, record in records.items():
            for artist in record["artists"]:
                by_artist[artist["id_artist"]].add(id_release)

        def ways(id_artist: int) -> dict:
            return {
                "person": self._person(by_artist[id_artist], {id_artist}, records),
                "group": self._group(id_artist, artists),
                "missing": self._missing(artists[id_artist]),
            }

        found = self._choose(artists, "artist", day, not_this, ways)
        if found is None:
            return None
        id_artist, on = found
        theirs = [records[id_release] for id_release in by_artist[id_artist]]
        years = [record["year"] for record in theirs if record["year"]]
        styles = Counter(style for record in theirs for style in record["styles"])
        artist = artists[id_artist] | on | {
            "first_year": min(years, default=None),
            "last_year": max(years, default=None),
            "styles": sorted(styles, key=lambda name: (-styles[name], name.casefold()))[:NAMED],
            "added": self._added(by_artist[id_artist]),
        }
        self._add_pictures([artist])
        return artist

    @staticmethod
    def _choose(some: dict, kind: str, day: dt.date | None, not_this: int | None, ways) -> tuple | None:
        """Goes through them in the order of the day, until one has a way on."""
        ids = sorted(id_ for id_ in some if id_ != not_this) or sorted(some)
        dice = random.Random(f"{kind} {day}" if day else None)
        dice.shuffle(ids)
        first = None
        for id_ in ids:
            found = id_, ways(id_)
            if any(found[1].values()):
                return found
            first = first or found
        return first

    def _person(self, ids: set, by: set, records: dict) -> dict | None:
        """Who is on these records, and on the most others.

        Args:
            ids (set): The records.
            by (set): The artists of these records. They do not count, nor do their other records:
                the members of a group are on all of those.
            records (dict): The collection.

        Returns:
            dict | None: The person, with their `roles` on these records and `qty_others`.
        """
        listed = ", ".join(map(str, ids))
        here = {}
        for credit in self._credits(f"AND pressing.id_first IN ({listed})"):
            if credit["id_artist"] not in by:
                person = here.setdefault(credit["id_artist"], self._who(credit) | {"roles": []})
                person["roles"] += [role for role in credit["roles"] if role not in person["roles"]]
        if not here:
            return None
        others = Counter(
            credit["id_artist"]
            for credit in self._credits(f"AND c.id_artist IN ({', '.join(map(str, here))})")
            if credit["id_release"] not in ids
            and not by & {artist["id_artist"] for artist in records[credit["id_release"]]["artists"]}
        )
        if not others:
            return None
        most = min(others, key=lambda id_: (-others[id_], here[id_]["name_artist"].casefold(), id_))
        return here[most] | {"qty_others": others[most]}

    @staticmethod
    def _same_year(id_release: int, records: dict) -> dict:
        """The other records of the year, by title."""
        year = records[id_release]["year"]
        titles = [r["title"] for i, r in records.items() if r["year"] == year and i != id_release]
        return {"year": year, "qty": len(titles), "titles": titles[:NAMED]}

    def _missing(self, artist: dict) -> dict | None:
        """What an artist released that is not in the collection, the best known first."""
        if not artist["has_page"]:
            return None
        missing = Artists(self.file_db).not_in_collection(artist["id_artist"])["missing"]
        if not missing:
            return None
        return {"artist": artist, "qty": len(missing), "releases": missing[:NAMED]}

    def _group(self, id_artist: int, artists: dict) -> dict | None:
        """The group of which the most is in the collection: one they are in, or that shares a member."""
        groups = dict(self._groups(id_artist))
        found = [id_ for id_ in groups | dict(self._offshoots(id_artist)) if id_ in artists and id_ != id_artist]
        if not found:
            return None
        most = min(found, key=lambda id_: (id_ not in groups, -artists[id_]["qty"], artists[id_]["name"].casefold(), id_))
        return artists[most] | {"is_member": most in groups}

    def _added(self, ids: set) -> dt.date | None:
        """The day the first of these records came into the collection."""
        listed = ", ".join(map(str, ids))
        sql = f"SELECT MIN(TRY_CAST(LEFT(date_added, 10) AS DATE)) FROM collection_items WHERE id_release IN ({listed})"
        return self.read_sql(sql).item()
