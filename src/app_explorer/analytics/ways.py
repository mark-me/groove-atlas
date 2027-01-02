"""The ways on from an album in the explorer: about five, each with what ties the two records."""

import math
import random
from collections import Counter, defaultdict

from app_explorer.missing import SQL_STAR_ALBUM
from app_explorer.roles import wrote
from db_operations import DBStorage

from .credited import did_most, parts_of
from .keep import keep
from .reasons import in_words, is_group, nearness, reasons, shown, signal
from .studios import RECORDED

QTY_WAYS = 5
# The stops of which the star is no way, as long as there are others, and those that come last
LATELY, BEFORE = 12, 250
# So many people of an album are looked at, and so many albums of each. Who is on thousands is no better for it
QTY_PEOPLE, QTY_EACH = 14, 90
# With fewer people on the album, those on other albums of the same star help
FEW = 3
# An album with more others on it, each with a track, is a compilation by who chose it
COMPILATION = 8
# A label with more of your albums says nothing
LABEL_ALBUMS = 12
# Names that are on a label and are that of a whole company, in small letters. That two records have one says nothing
COMPANIES = r"\b(music group|records group|label group|group international|music international|music entertainment|recordings,? inc|records,? inc)\b"
# An unknown signal is far away, and an album that some people have
SIGNALS, SIGNAL_HAS = 12, 8
# In which order the ways are told
ORDER = {"course": -1, "person": 0, "song": 1, "studio": 1, "label": 1, "home": 2, "signal": 3}
KINDS = tuple(ORDER)
# So many artists of a song that others have too
QTY_ARTISTS = 6
# Which stars the ways may lead to: those of artists you have, or the others
ONLY = {"mine": True, "new": False}

# What a way has of where it leads
SQL_TO = """a.type, a.id_album, a.id_star, a.title, a.year, a.url_thumb, a.qty_has, a.is_own, s.name, s.qty_own > 0 AS is_yours, s.nth, s.x, s.y, s.z"""


class Ways(DBStorage):
    """Finds where to go from an album, and what ties two of them."""

    def album(self, type_album: str, id_album: int) -> dict | None:
        """An album with its star, None when there is no such album."""
        sql = f"SELECT {SQL_TO} FROM star_album a INNER JOIN star s USING (id_star) WHERE a.type = :type AND a.id_album = :id"
        return next(iter(self.read_sql(sql, type=type_album, id=id_album).to_dicts()), None)

    def from_album(self, here: dict, before: list = (), again: int = 0, only: str | None = None, shared: list | None = None) -> list:
        """The ways on from an album.

        Chance has a part in it, or it would always be the same five. That of one album is the same until `again` changes,
        so a page that is opened again has the same ways.

        Args:
            here (dict): The album, as `album` gives it.
            before (list): The stars of the journey so far, the last one at the end.
            again (int): How many times other ways were asked for.
            only (str | None): A key of `ONLY`, for ways to those stars alone.
            shared (list | None): What `shared` gives for this album, when that was asked already.

        Returns:
            list: The ways, each to another artist: where it leads to, as `album` gives it, its `kind`, a key of `ORDER`,
                the `person` who ties them, None without one, the album it starts `at`, which can be another one of the
                same artist, the ties `near` and `tie`, and the sentences `why`, `also` and, when it `is_hidden`, the `hint`.
        """
        before, found = list(before)[-BEFORE:], []
        shared = self.shared(here) if shared is None else shared
        # In a small universe everyone can have been there lately, and then back is a way too
        for lately in (before[-LATELY:], []):
            chance = random.Random(f"{here['type']}/{here['id_album']}/{again}")
            found = found or _Search(self, here, chance, {here["id_star"], *lately}, set(before), ONLY.get(only), shared).run()
        self._add_reasons(here, found)
        found = [way for way in found if way["why"]]
        return sorted(found, key=lambda way: ORDER[way["kind"]])

    def tie(self, kind: str, id_artist: int | None, at: dict, to: dict, name: str | None = None) -> dict | None:
        """What ties two albums, for a way that was chosen: worked out again, and not taken from the address.

        Args:
            kind (str): The kind of the way.
            id_artist (int | None): Who ties them, None for a kind without a person.
            at (dict): The album it starts at, as `album` gives it.
            to (dict): The one it leads to.
            name (str | None): The name of the song, the studio or the label, as two albums can share more than one.

        Returns:
            dict | None: The way, as in `from_album`. None when nothing of that kind ties them.
        """
        way = {**to, "kind": kind, "person": id_artist, "at": at, "is_hidden": False}
        if kind in ("course", "person", "home", "signal"):
            on = self._on([at, to], [id_artist or 0])
            own = {row["id_star"] for row in self.read_sql("SELECT id_star FROM star_person WHERE id_artist = :id", id=id_artist or 0).to_dicts()}
            did = [on.get((_key(album), id_artist)) or ("made" if album["id_star"] in own else None) for album in (at, to)]
            if None in did:
                return None
            way["did"] = did
        else:
            shared = [row for row in self.shared(at) if row["kind"] == kind and _key(row) == _key(to)]
            if not shared:
                return None
            way["tie"] = _shared_tie(next((row for row in shared if row["name_shared"] == name), shared[0]), at, to)
        self._add_reasons(at, [way])
        return way if way["why"] else None

    def leaves(self) -> set:
        """The stars of yours from which someone on an album leads to another artist. Of the others there is no journey."""
        return keep("star_leaves", self.file_db, self._read_leaves)

    def _read_leaves(self) -> set:
        if not self.table_exists("star_tie"):
            return set()
        sql = f"""
            WITH qty AS (SELECT type, id_album, COUNT(*) AS qty FROM star_tie GROUP BY ALL),
            tie AS (
                SELECT t.id_artist, a.id_star FROM star_tie t INNER JOIN star_album a USING (type, id_album) INNER JOIN qty USING (type, id_album)
                WHERE t.kind != 'track' OR qty.qty <= {COMPILATION}
                UNION SELECT id_artist, id_star FROM star_person WHERE id_star IS NOT NULL
            ), goes_on AS (SELECT id_artist FROM tie GROUP BY id_artist HAVING COUNT(DISTINCT id_star) > 1)
            SELECT DISTINCT tie.id_star FROM tie INNER JOIN goes_on USING (id_artist) INNER JOIN star s USING (id_star) WHERE s.qty_own > 0
        """
        return set(self.read_sql(sql)["id_star"])

    def _on(self, albums: list, people: list) -> dict:
        """What these people are on these albums, by the album and the person."""
        sql = f"SELECT type, id_album, id_artist, kind FROM star_tie WHERE (type, id_album) IN ({_listed(albums)}) AND id_artist IN ({_ids(people)})"
        return {(_key(row), row["id_artist"]): row["kind"] for row in self.read_sql(sql).to_dicts()}

    def songs(self, here: dict, shared: list) -> list:
        """The songs of an album that others of your artists have too, each with a way to all of those.

        Args:
            here (dict): The album, as `album` gives it.
            shared (list): What `shared` gives for it.

        Returns:
            list: The songs in the order of the record, each with its `name`, its `key`, how many artists there are besides those (`qty_more`), and
                the `artists` by name. Of each that is their album with the song that most people have, as `album` gives it, with what
                a way has: the `kind`, the `person`, where it starts `at`, the `tie` and the sentence `why`.
        """
        found = defaultdict(dict)
        for row in shared:
            if row["kind"] == "song":
                stars = found[row["place_song"], row["name_shared"], row["key_song"]]
                if row["id_star"] not in stars or row["qty_has"] > stars[row["id_star"]]["qty_has"]:
                    stars[row["id_star"]] = row
        songs = []
        for (_, name, key), stars in sorted(found.items()):
            artists = []
            for row in sorted(stars.values(), key=lambda row: (row["name"].casefold(), row["id_star"]))[:QTY_ARTISTS]:
                tie = _shared_tie(row, here, row)
                artists.append(row | {"person": None, "at": here, "tie": tie, "why": in_words(tie)})
            songs.append({"name": name, "key": key, "artists": artists, "qty_more": len(stars) - len(artists)})
        return songs

    def shared(self, here: dict) -> list:
        """The albums of others with a song, a studio or a label of this one (`name_shared`). Only records of yours have those.

        A song has its place on this album and its key too: `place_song` and `key_song`.
        """
        if not here["is_own"]:
            return []
        parts = []
        if self.table_exists("song_track"):
            parts.append("""
                SELECT 'song', s.title, b.type, b.id_album, one.is_known AND two.is_known, one.place, s.key
                FROM song_track one INNER JOIN mine ON mine.id_release = one.id_release INNER JOIN song s ON s.id_song = one.id_song
                INNER JOIN song_track two ON two.id_song = one.id_song INNER JOIN own b ON b.id_release = two.id_release
            """)
        if self.table_exists("release_companies"):
            parts.append(f"""
                SELECT 'studio', MIN(two.name_company), b.type, b.id_album, true, NULL, NULL
                FROM release_companies one INNER JOIN mine ON mine.id_release = one.id_release
                INNER JOIN release_companies two ON two.id_company = one.id_company AND two.role IN {RECORDED}
                INNER JOIN own b ON b.id_release = two.id_release
                WHERE one.id_company > 0 AND one.role IN {RECORDED} GROUP BY two.id_company, b.type, b.id_album
            """)
        parts.append(f"""
            SELECT 'label', MIN(two.name_label), b.type, b.id_album, true, NULL, NULL
            FROM release_labels one INNER JOIN mine ON mine.id_release = one.id_release
            INNER JOIN release_labels two ON two.id_label = one.id_label INNER JOIN own b ON b.id_release = two.id_release
            WHERE one.id_label > 0 AND one.name_label NOT ILIKE 'not on label%' AND NOT REGEXP_MATCHES(LOWER(one.name_label), '{COMPANIES}') AND one.id_label IN (
                SELECT l.id_label FROM release_labels l INNER JOIN own USING (id_release) GROUP BY l.id_label HAVING COUNT(DISTINCT (own.type, own.id_album)) <= {LABEL_ALBUMS}
            ) GROUP BY two.id_label, b.type, b.id_album
        """)
        sql = f"""
            WITH own AS {SQL_STAR_ALBUM}, mine AS (SELECT id_release FROM own WHERE type = :type AND id_album = :id),
            shared (kind, name, type, id_album, is_known, place, key) AS ({' UNION ALL '.join(parts)})
            SELECT shared.kind, shared.name AS name_shared, BOOL_OR(shared.is_known) AS is_known,
                MIN(shared.place) AS place_song, ARG_MIN(shared.key, shared.place) AS key_song, {SQL_TO}
            FROM shared INNER JOIN star_album a USING (type, id_album) INNER JOIN star s USING (id_star)
            WHERE a.id_star != :id_star GROUP BY ALL ORDER BY shared.kind, name_shared, a.type, a.id_album
        """
        return self.read_sql(sql, type=here["type"], id=here["id_album"], id_star=here["id_star"]).to_dicts()

    def _add_reasons(self, here: dict, ways: list) -> None:
        """Adds what ties them, and the sentences."""
        people = {way["person"] for way in ways if way["person"] is not None}
        names = {row["id_artist"]: row["name"] for row in self.read_sql(f"SELECT id_artist, name FROM star_person WHERE id_artist IN ({_ids(people)})").to_dicts()}
        did = self._did({(_key(album), way["person"]) for way in ways if way["person"] is not None for album in (way["at"], way) if album["is_own"]})
        groups = set(self.read_sql(f"SELECT DISTINCT id_artist FROM artist_members WHERE id_artist IN ({_ids(people)})")["id_artist"])
        for way in ways:
            if way["person"] is not None:
                one, other = way.pop("did")
                both = [did.get((_key(album), way["person"]), what) if what in ("plays", "credit") else what for album, what in ((way["at"], one), (way, other))]
                who = shown(names.get(way["person"], "?"))
                way["tie"] = {"kind": "person", "who": who, "by": [shown(here["name"]), shown(way["name"])], "did": both}
                # Only what there is to say, as the logbook keeps it
                if "credit" in both and (known := self.known_for().get(way["person"])):
                    way["tie"]["known_for"] = known
                if is_group(who) or way["person"] in groups:
                    way["tie"]["is_group"] = True
            way["near"] = self.near(here["name"], way["name"])
            way |= reasons(way["near"], way["tie"])
            way["hint"] = signal(way["tie"]) if way["is_hidden"] else None

    def known_for(self) -> dict:
        """What the people around your artists do the most on records of yours, by their id: as `did_most` gives it. Who did nothing it can name is not in it."""
        return keep("star_known_for", self.file_db, self._read_known_for)

    def _read_known_for(self) -> dict:
        sql = f"""
            SELECT c.id_artist, c.role, COUNT(DISTINCT (own.type, own.id_album)) AS qty FROM (
                SELECT id_release, id_artist, role FROM release_credits UNION ALL SELECT id_release, id_artist, role FROM release_track_artists
            ) c INNER JOIN {SQL_STAR_ALBUM} own USING (id_release) WHERE c.id_artist IN (SELECT id_artist FROM star_person) GROUP BY ALL
        """
        roles = defaultdict(dict)
        for person, role, qty in self.read_sql(sql).iter_rows():
            roles[person][role] = qty
        return {person: did for person, of in roles.items() if (did := did_most(of))}

    def near(self, one: str, other: str) -> dict | None:
        """What ties two artists themselves, by their names: a star of whom you have nothing has no number at Discogs."""
        known = keep("star_kin", self.file_db, self._read_kin)
        one, other = (known["whole"].get(name.lower(), name) for name in (one, other))
        return nearness(one, other, known["members"], known["aliases"], lambda name: (shown(name) not in known["yours"], -known["qty"][shown(name)]))

    def _read_kin(self) -> dict:
        """Who has been in which group and who has more names, as far as Discogs says it of your artists.

        All by their whole names. A star has its name without the number, so `whole` has that of the stars of yours.
        """
        members, aliases = defaultdict(set), defaultdict(set)
        sql = """
            SELECT g.name_group, a.name_artist FROM artist_groups g INNER JOIN artist a USING (id_artist)
            UNION SELECT a.name_artist, m.name_member FROM artist_members m INNER JOIN artist a USING (id_artist)
        """
        for group, person in self.read_sql(sql).iter_rows():
            members[group.lower()].add(person)
        for name, other in self.read_sql("SELECT a.name_artist, l.name_alias FROM artist_aliases l INNER JOIN artist a USING (id_artist)").iter_rows():
            aliases[name.lower()].add(other)
        sql = """
            SELECT p.name, p.id_star IS NOT NULL AS is_yours, COUNT(a.id_album) AS qty FROM star_person p
            LEFT JOIN star_tie t ON t.id_artist = p.id_artist AND t.kind = 'plays' LEFT JOIN star_album a ON a.type = t.type AND a.id_album = t.id_album AND a.is_own
            GROUP BY ALL
        """
        rows, qty = self.read_sql(sql).rows(), Counter()
        for name, _, albums in rows:
            qty[shown(name)] += albums
        whole = self.read_sql("SELECT LOWER(p.name), a.name_artist FROM star_person p INNER JOIN artist a USING (id_artist) WHERE p.id_star IS NOT NULL").rows()
        return {
            "members": dict(members), "aliases": dict(aliases), "yours": {shown(name) for name, is_yours, _ in rows if is_yours},
            "qty": qty, "whole": dict(whole),
        }

    def _did(self, pairs: set) -> dict:
        """What people did on records of yours: the instrument they have there most often, by the album and the person.

        Without a known instrument it says that they play, and of who only wrote it that they did.
        """
        if not pairs:
            return {}
        listed = ", ".join(f"('{type_album}', {id_album}, {person})" for (type_album, id_album), person in sorted(pairs))
        sql = f"""
            SELECT own.type, own.id_album, c.id_artist, c.role FROM (
                SELECT id_release, id_artist, role FROM release_credits UNION ALL SELECT id_release, id_artist, role FROM release_track_artists
            ) c INNER JOIN {SQL_STAR_ALBUM} own USING (id_release) WHERE (own.type, own.id_album, c.id_artist) IN ({listed})
        """
        qty, is_writer = defaultdict(Counter), set()
        for type_album, id_album, person, role in self.read_sql(sql).iter_rows():
            key = (type_album, id_album), person
            if wrote(role):
                is_writer.add(key)
            if parts := parts_of(role):
                qty[key].update(parts)
        found = dict.fromkeys(is_writer, "wrote")
        for key, parts in qty.items():
            found[key] = min(parts, key=lambda part: (part == "plays", -parts[part], part))
        return found


class _Search:
    """One search for ways. It keeps which artists have one, as each way leads to another."""

    def __init__(self, ways: Ways, here: dict, chance: random.Random, used: set, lately: set, is_yours: bool | None, shared: list) -> None:
        self.ways, self.here, self.chance, self.used, self.lately = ways, here, chance, used, lately
        self.shared, self.found, self.told = shared, [], set()
        # For SQL, before it takes a few of many: those could all be of the other kind
        self.is_yours, self.fits = is_yours, "true" if is_yours is None else f"s.qty_own {'>' if is_yours else '='} 0"

    def run(self) -> list:
        people = self._people()
        rows = self._rows(people)
        self._shared()
        self._home(people)
        self._person(rows, lambda row: not row["is_yours"])
        self._signal(rows)
        # Of two ways by one person the second waits until nobody else has one
        while len(self.found) < QTY_WAYS and self._person(rows, lambda row: True):
            pass
        for row in rows:
            if len(self.found) >= QTY_WAYS:
                break
            self._add("person", row)
        return self.found

    def _add(self, kind: str, row: dict, **more) -> bool:
        if row["id_star"] in self.used:
            return False
        self.used.add(row["id_star"])
        self.found.append({"person": None, "at": self.here, "is_hidden": False} | row | {"kind": kind} | more)
        return True

    def _people(self) -> dict:
        """Who is on the album, or with few of them on others of the same artist: by person the album they are on, and as what."""
        here = self.here
        sql = "SELECT id_artist, kind FROM star_tie WHERE type = :type AND id_album = :id ORDER BY id_artist"
        found = {person: (here, kind) for person, kind in self.ways.read_sql(sql, type=here["type"], id=here["id_album"]).iter_rows()}
        for (person,) in self.ways.read_sql("SELECT id_artist FROM star_person WHERE id_star = :id ORDER BY id_artist", id=here["id_star"]).iter_rows():
            found[person] = here, "made"
        if len(found) < FEW:
            sql = f"""
                SELECT t.id_artist, t.kind, {SQL_TO} FROM star_album a INNER JOIN star_tie t USING (type, id_album) INNER JOIN star s USING (id_star)
                WHERE a.id_star = :id_star QUALIFY ROW_NUMBER() OVER (PARTITION BY t.id_artist ORDER BY a.qty_has DESC, a.type, a.id_album) = 1
                ORDER BY t.id_artist LIMIT {QTY_PEOPLE - 2}
            """
            for row in self.ways.read_sql(sql, id_star=here["id_star"]).to_dicts():
                found.setdefault(row.pop("id_artist"), (row, row.pop("kind")))
        order = list(found)
        self.chance.shuffle(order)
        return {person: found[person] for person in order}

    def _rows(self, people: dict) -> list:
        """The other albums that these people are on, the best way first."""
        some = list(people)[:QTY_PEOPLE]
        sql = f"""
            WITH numbered AS (
                SELECT t.*, COUNT(*) OVER (PARTITION BY t.id_artist) AS qty_albums FROM star_tie t WHERE t.id_artist IN ({_ids(some)})
            ), few AS (
                SELECT numbered.* FROM numbered INNER JOIN star_album a USING (type, id_album) INNER JOIN star s USING (id_star) WHERE {self.fits}
                QUALIFY ROW_NUMBER() OVER (PARTITION BY numbered.id_artist ORDER BY HASH(numbered.id_album, :by)) <= {QTY_EACH}
            ),
            qty AS (SELECT type, id_album, COUNT(*) AS qty_people FROM star_tie WHERE (type, id_album) IN (SELECT (type, id_album) FROM few) GROUP BY ALL)
            SELECT few.id_artist AS person, few.kind AS did_there, few.qty_albums, qty.qty_people, {SQL_TO}
            FROM few INNER JOIN qty USING (type, id_album) INNER JOIN star_album a USING (type, id_album) INNER JOIN star s USING (id_star)
            WHERE few.kind != 'track' OR qty.qty_people <= {COMPILATION}
            ORDER BY few.id_artist, a.type, a.id_album
        """
        rows = [row for row in self.ways.read_sql(sql, by=self.chance.randrange(2**31)).to_dicts() if row["id_star"] not in self.used]
        for row in rows:
            at, did = people[row["person"]]
            row |= {"at": at, "did": [did, row.pop("did_there")]}
            row["score"] = (
                math.log(2 + row["qty_has"]) * 0.5 + min(row["qty_people"], 6) * 0.55 - math.log(row["qty_albums"]) * 0.25
                + self.chance.random() * 3.4 + (row["did"][1] == "plays") - 9 * (row["id_star"] in self.lately)
            )
        rows.sort(key=lambda row: (-row["score"], row["type"], row["id_album"], row["person"]))
        self.qty_people = len({row["person"] for row in rows})
        return rows

    def _person(self, rows: list, fits, kind: str = "person", **more) -> bool:
        """Adds the best way by someone, of who has none yet as long as there are any."""
        for row in rows:
            if row["person"] in self.told and self.qty_people > len(self.told):
                continue
            if fits(row) and self._add(kind, row, **more):
                self.told.add(row["person"])
                return True
        return False

    def _shared(self) -> None:
        """One way by a song, a studio or a label."""
        by = defaultdict(list)
        for row in self.shared:
            if row["id_star"] not in self.used and self.is_yours in (None, row["is_yours"]):
                by[row["kind"], row["name_shared"]].append(row)
        if by:
            row = self.chance.choice(by[self.chance.choice(list(by))])
            self._add(row["kind"], row, tie=_shared_tie(row, self.here, row))

    def _home(self, people: dict) -> None:
        """One way to the own music of someone who is on it and whom you have."""
        guests = [person for person, (_, did) in people.items() if did != "made"]
        sql = f"""
            SELECT p.id_artist, {SQL_TO} FROM star_person p INNER JOIN star s USING (id_star) INNER JOIN star_album a USING (id_star)
            WHERE p.id_artist IN ({_ids(guests)}) AND {self.fits}
            QUALIFY ROW_NUMBER() OVER (PARTITION BY p.id_artist ORDER BY a.is_own DESC, a.qty_has DESC, a.type, a.id_album) <= 6 ORDER BY a.type, a.id_album
        """
        of = defaultdict(list)
        for row in self.ways.read_sql(sql).to_dicts():
            if row["id_star"] not in self.used:
                of[row.pop("id_artist")].append(row)
        person = next((person for person in guests if person in of), None)
        if person is not None:
            at, did = people[person]
            self._add("home", self.chance.choice(of[person]), person=person, at=at, did=[did, "made"])

    def _signal(self, rows: list) -> None:
        """One way to someone far from here, whose name shows only on arrival."""
        here = [self.here[axis] for axis in "xyz"]
        far = [row for row in rows if not row["is_yours"] and row["qty_has"] >= SIGNAL_HAS]
        far.sort(key=lambda row: -math.dist(here, [row[axis] for axis in "xyz"]) - row["id_album"] * 7919 % 97)
        far = far[:SIGNALS]
        self.chance.shuffle(far)
        self._person(far, lambda row: True, "signal", is_hidden=True)


def _shared_tie(row: dict, at: dict, to: dict) -> dict:
    return {"kind": row["kind"], "name": row["name_shared"], "is_known": row["is_known"], "by": [shown(at["name"]), shown(to["name"])]}


def _key(album: dict) -> tuple:
    return album["type"], album["id_album"]


def _ids(ids) -> str:
    return ", ".join(str(int(one)) for one in ids) or "NULL"


def _listed(albums: list) -> str:
    """Albums for after IN. The type comes from the address of a page too."""
    return ", ".join(f"('{'master' if album['type'] == 'master' else 'release'}', {int(album['id_album'])})" for album in albums)
