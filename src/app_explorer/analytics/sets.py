"""The sets of the owner as the pages show them: the times, what ties two records, and what can be added."""

import re
from collections import Counter, defaultdict
from collections.abc import Callable

from db_operations import DBStorage

from app_explorer.compare import folded
from app_explorer.discogs_extractor.albums import Albums
from app_explorer.instruments import SECTION_OF, VOICES, in_a_sentence
from app_explorer.names import is_label, plain_name

from .keep import keep
from .studios import Studios
from .tuner import records_of
from .turntable import seconds_of, to_track

# What a track counts for when nobody knows how long it is, in seconds
USUAL = 240
# A video of another length is of something else, such as the whole album
SHORTEST, LONGEST = 50, 1500
# A video with this in its title is of no single track
_WHOLE = re.compile(r" full (album|lp|ep) ")
# A label with more of your albums ties nothing: "Columbia" says little
MOST_ON_LABEL = 12
# How many the search shows of each, and how many go in between
QTY_TRACKS, QTY_RECORDS, QTY_BETWEEN = 12, 8, 4


class Sets(DBStorage):
    """Reads what a set needs of the collection."""

    def shown(self, one: dict) -> dict:
        """A set with all that its page shows.

        Args:
            one (dict): The set, as `app_explorer.sets` gives it.

        Returns:
            dict: The set, with in each of its `tracks` also `id_release` (the record, None when it is not yours), `url_cover`,
                `length` as text, the time it `begins`, whether that is `is_about` right, and the `tie` with the one before: None
                for the first, "" when none is known. And `qty_records`, `minutes`, when it `ends`, how many lengths are not known
                (`qty_unknown`), and the `shelf`: each record once, with `qty` tracks.
        """
        shelf, clock, is_about, before, tracks = self._shelf(), _minutes(one["starts"]) * 60, False, None, []
        for track in one["tracks"]:
            album, record = shelf.album(track["type"], track["id"]), None
            if album is not None:
                record = shelf.record(album)
            tracks.append(track | {
                "id_release": (track["id"] if track["type"] == "release" else record["id_release"]) if record else None,
                "url_cover": record["url_cover"] if record else None, "length": _as_length(track["seconds"]),
                "begins": _as_time(clock), "is_about": is_about,
                "tie": None if before is None else self._tie(before, (album, track)),
            })
            clock += track["seconds"] or USUAL
            is_about = is_about or track["is_estimate"] or not track["seconds"]
            before = album, track
        records = {}
        for track in tracks:
            records.setdefault((track["type"], track["id"]), track | {"qty": 0})["qty"] += 1
        seconds = clock - _minutes(one["starts"]) * 60
        return one | {
            "tracks": tracks, "shelf": sorted(records.values(), key=lambda record: (record["id_release"] is None, record["by"].casefold(), record["record"].casefold())),
            "qty_records": len(records), "minutes": round(seconds / 60), "ends": _as_time(clock), "is_about": is_about,
            "qty_unknown": sum(not track["seconds"] for track in tracks),
        }

    def record(self, type_album: str, id_album: int, ask: Callable[[str, int], dict | None] | None = None) -> dict | None:
        """A record to choose a track of.

        Args:
            type_album (str): `master` or `release`.
            id_album (int): Its id among those of that type: for a record of yours the release.
            ask (Callable | None): Gives the `tracks` that Discogs has of an album the last load knows no details of. None when it does not answer.

        Returns:
            dict | None: Its `type`, `id`, `title`, who it is `by`, `is_yours`, and its `tracks` in their order, each as
                `app_explorer.sets` keeps it. None when nothing is known of it.
        """
        shelf = self._shelf()
        album = shelf.album(type_album, id_album)
        if album is not None:
            record = shelf.record(album)
            id_release = id_album if type_album == "release" else record["id_release"]
            about = {"type": "release", "id": id_release, "title": record["title"], "by": shelf.by(album), "is_yours": True}
            return about | {"tracks": [_with_record(track, about) for track in shelf.tracks.get(id_release, [])]}
        if not self.table_exists("album_tracks"):
            return None
        # Of an album that is missing the details are there once its page was open
        rows = self.read_sql(
            "SELECT position, title, duration FROM album_tracks WHERE type = :type AND id_album = :id ORDER BY rowid", type=type_album, id=id_album,
        ).rows()
        listed = self.read_sql(
            "SELECT MAX(title), STRING_AGG(DISTINCT name_artist, ', ' ORDER BY name_artist) FROM artist_masters WHERE type = :type AND id_master = :id AND role = 'Main'",
            type=type_album, id=id_album,
        ).row(0)
        if not listed[0] and self.table_exists("star_album"):
            # An album that one of yours is on, by someone of whom you have nothing
            sql = "SELECT a.title, s.name FROM star_album a INNER JOIN star s USING (id_star) WHERE a.type = :type AND a.id_album = :id"
            listed = next(iter(self.read_sql(sql, type=type_album, id=id_album).rows()), listed)
        if not listed[0]:
            return None
        if not rows and ask:
            rows = (ask(type_album, id_album) or {}).get("tracks")
        if not rows:
            return None
        about = {"type": type_album, "id": id_album, "title": listed[0], "by": plain_name(listed[1]), "is_yours": False}
        return about | {"tracks": [_with_record(track, about) for track in _tracks(rows, [])]}

    def by_same(self, type_album: str, id_album: int) -> list:
        """Other records of yours by the artists of one, and after those the ones they play on.

        Returns:
            list: Each an `id_release`, `title`, `by`, `year`, `url_cover`, and whether it is `is_by` them.
        """
        shelf = self._shelf()
        album = shelf.album(type_album, id_album)
        who = shelf.leaders.get(album, set())
        found = [(other, bool(who & shelf.leaders.get(other, set()))) for other in range(len(shelf.first)) if other != album and who & shelf.players.get(other, set())]
        listed = [shelf.listed(other) | {"is_by": is_by} for other, is_by in found if shelf.tracks.get(shelf.best[other])]
        return sorted(listed, key=lambda one: (not one["is_by"], one["year"] or 9999, one["title"].casefold()))

    def find(self, text: str) -> dict:
        """Looks for tracks and records of yours.

        Args:
            text (str): Words of a title, a record or an artist, in any order. Each has to be there, and for a track one of them in its title.

        Returns:
            dict: The `tracks`, each with the `place` on its record, the `records`, as `by_same` gives them, and how many tracks
                there are `more`.
        """
        asked = folded([text])[text] if text.strip() else ""
        if len(asked) < 2:
            return {"text": text.strip(), "tracks": [], "records": [], "more": 0}
        shelf, words = self._shelf(), asked.split()
        records = [(name.find(asked) < 0, name, album) for album, name in shelf.names.items() if all(_has(name, word) for word in words)]
        found = [
            (title != asked, not title.startswith(asked), asked not in title, len(title), album, place)
            for title, album, place in shelf.titles
            if any(_has(title, word) for word in words) and all(_has(title, word) or _has(shelf.names[album], word) for word in words)
        ]
        found.sort()
        tracks = []
        for *_, album, place in found[:QTY_TRACKS]:
            id_release = shelf.best[album]
            about = {"type": "release", "id": id_release, "title": shelf.record(album)["title"], "by": shelf.by(album)}
            tracks.append(_with_record(shelf.tracks[id_release][place], about) | {"place": place})
        return {
            "text": text.strip(), "tracks": tracks, "records": [shelf.listed(album) for *_, album in sorted(records)[:QTY_RECORDS]], "more": max(0, len(found) - QTY_TRACKS),
        }

    def between(self, one: dict, key: int) -> list:
        """Records of yours that are tied to a track of a set and to the one before it.

        Args:
            one (dict): The set.
            key (int): The track.

        Returns:
            list: At most `QTY_BETWEEN`, each by another artist and the closest first, as `by_same` gives them with its two `ties`.
        """
        place = next((place for place, track in enumerate(one["tracks"]) if track["key"] == key), 0)
        if not place:
            return []
        shelf, pair = self._shelf(), one["tracks"][place - 1:place + 1]
        sides = [shelf.album(track["type"], track["id"]) for track in pair]
        if None in sides:
            return []
        there = {shelf.album(track["type"], track["id"]) for track in one["tracks"]}
        near = set().union(*(shelf.leaders.get(side, set()) for side in sides))
        found = []
        for album in range(len(shelf.first)):
            if album in there or shelf.leaders.get(album, set()) & near or not shelf.tracks.get(shelf.best[album]):
                continue
            left = shelf.tie(sides[0], album)
            right = left and shelf.tie(album, sides[1])
            if right:
                found.append((-min(left[0], right[0]), -left[0] - right[0], album, [left[1], right[1]]))
        chosen, by = [], set()
        for _, _, album, ties in sorted(found):
            who = shelf.leaders.get(album) or {None}
            if not who & by:
                chosen.append(shelf.listed(album) | {"ties": ties})
                by |= who
            if len(chosen) == QTY_BETWEEN:
                break
        return chosen

    def _tie(self, before: tuple, after: tuple) -> str:
        """What ties two tracks. Of a record that is not yours only the artist is known."""
        (one, track), (other, next_) = before, after
        if track["type"] == next_["type"] and track["id"] == next_["id"] or one is not None and one == other:
            return "The same record"
        if one is None or other is None:
            return f"Both by {track['by']}" if track["by"] == next_["by"] else ""
        found = self._shelf().tie(one, other)
        return found[1] if found else ""

    def _shelf(self) -> "_Shelf":
        return keep("sets", self.file_db, lambda: _Shelf(self.file_db))


class _Shelf:
    """The albums of the collection with their tracks, and what they have of each other. An album is a number, as in `Albums`."""

    def __init__(self, file_db: str) -> None:
        db, albums = Studios(file_db=file_db), Albums(file_db=file_db)
        self.first, self.records, self.album_of = albums.first, records_of(file_db), albums.album_of
        self.of_master = {id_: album for album, id_ in enumerate(albums.ids) if id_ > 0}
        self.who, self.leaders, self.players, self.people = albums.names, albums.leaders(), albums.players(), albums.people
        self.members = albums.as_one(albums.members())
        self.tracks = self._read_tracks(db)
        self.best = self._best(db)
        names = {album: f"{self.by(album)} {self.record(album)['title']}" for album in range(len(self.first))}
        titles = [(track["title"], album, place) for album, id_release in self.best.items() for place, track in enumerate(self.tracks.get(id_release, []))]
        words = folded([*names.values(), *(title for title, _, _ in titles)])
        self.names = {album: words[name] for album, name in names.items()}
        self.titles = [(words[title], album, place) for title, album, place in titles]
        self.plays = albums.instruments()
        self.on = Counter(id_ for found in self.people.values() for id_ in found)
        self.shared = [self._songs(db), self._rooms(db), self._labels(db)]

    def album(self, type_album: str, id_album: int) -> int | None:
        """The number of an album, None when it is not in the collection."""
        return (self.album_of if type_album == "release" else self.of_master).get(id_album)

    def record(self, album: int) -> dict:
        return self.records[self.first[album]]

    def by(self, album: int) -> str:
        return ", ".join(artist["name"] for artist in self.record(album)["artists"]) or "Unknown artist"

    def listed(self, album: int) -> dict:
        record = self.record(album)
        return {"id_release": self.best[album], "title": record["title"], "by": self.by(album), "year": record["year"], "url_cover": record["url_cover"]}

    def tie(self, one: int, other: int) -> tuple[float, str] | None:
        """What ties two albums: how close that is, and the words for it. It is of the records, as Discogs seldom says who is on one track."""
        who = self.leaders.get(one, set()), self.leaders.get(other, set())
        if both := who[0] & who[1]:
            return 9, f"Both by {self._rarest(both)}"
        if was_in := self._was_in(*who):
            return 8, f"{self._rarest(was_in)} has been in both"
        if both := self.players.get(one, set()) & self.players.get(other, set()):
            # An artist on a record by someone else says more than a guest of both
            best = both & (who[0] | who[1]) or both
            person = self._rarest_id(best)
            return 6 + 1 / self.on[person] if self.on[person] else 6, self._on_both(person, one, other)
        if both := self.people.get(one, set()) & self.people.get(other, set()):
            person = self._rarest_id(both)
            return 4 + 1 / self.on[person], f"{self.who[person]} is on both"
        for closeness, (of_album, text) in zip((3, 2, 1), self.shared, strict=True):
            both = of_album.get(one, {}).keys() & of_album.get(other, {}).keys()
            if both:
                return closeness, text.format(min(of_album[one][id_] for id_ in both))
        return None

    def _on_both(self, person: int, one: int, other: int) -> str:
        both = self.plays.get((one, person), set()) & self.plays.get((other, person), set())
        if not both:
            return f"{self.who[person]} is on both"
        name = min(both)
        if SECTION_OF[name] == "Voices":
            return f"{self.who[person]} {'sings' if 'Vocals' in name else VOICES.get(name, 'sings')} on both"
        return f"{self.who[person]} plays {in_a_sentence(name)} on both"

    def _was_in(self, who: set, others: set) -> set:
        """Who was in a group of both, or is the one and was in the other."""
        one, other = (found.union(*(self.members.get(id_, set()) for id_ in found)) for found in (who, others))
        return one & other

    def _rarest(self, ids: set) -> str:
        return self.who.get(self._rarest_id(ids), "the same artist")

    def _rarest_id(self, ids: set) -> int:
        """Who is on the fewest of your albums, as that says the most."""
        return min(ids, key=lambda id_: (self.on[id_] or 9999, self.who.get(id_, ""), id_))

    def _best(self, db: DBStorage) -> dict:
        """The pressing of each album to play from: vinyl first, then one with every length, then the one that was added first."""
        vinyl = {id_ for (id_,) in db.read_sql("SELECT DISTINCT id_release FROM release_formats WHERE name_format = 'Vinyl'").rows()}
        best = {}
        for id_release, album in self.album_of.items():
            tracks = self.tracks.get(id_release, [])
            rank = bool(tracks), id_release in vinyl, all(track["seconds"] and not track["is_estimate"] for track in tracks)
            if album not in best or rank > best[album][0]:
                best[album] = rank, id_release
        return {album: id_release for album, (_, id_release) in sorted(best.items())}

    def _read_tracks(self, db: DBStorage) -> dict:
        rows, videos = defaultdict(list), defaultdict(list)
        for id_release, *track in db.read_sql("SELECT id_release, position, title, duration FROM release_tracks ORDER BY rowid").iter_rows():
            rows[id_release].append(track)
        for id_release, title, duration in db.read_sql("SELECT id_release, title, duration FROM release_videos ORDER BY rowid").iter_rows():
            if duration and SHORTEST <= int(duration) <= LONGEST:
                videos[id_release].append({"title": title, "duration": int(duration)})
        return {id_release: _tracks(found, videos[id_release]) for id_release, found in rows.items()}

    def _songs(self, db: DBStorage) -> tuple[dict, str]:
        """The songs on each album that are on others too. Only those with a known writer, as a title alone can be two songs."""
        found = defaultdict(dict)
        if db.table_exists("song_track"):
            sql = "SELECT st.id_release, st.id_song, s.title FROM song_track st INNER JOIN song s ON s.id_song = st.id_song WHERE st.is_known"
            for id_release, id_song, title in db.read_sql(sql).iter_rows():
                if id_release in self.album_of:
                    found[self.album_of[id_release]][id_song] = title
        return dict(found), "Both have the song “{}”"

    def _rooms(self, db: Studios) -> tuple[dict, str]:
        found = defaultdict(dict)
        for id_, room in db.rooms().items():
            for id_release in room["recorded"]:
                found[self.album_of[id_release]][id_] = room["name"]
        return dict(found), "Both recorded at {}"

    def _labels(self, db: DBStorage) -> tuple[dict, str]:
        found, qty = defaultdict(dict), defaultdict(set)
        for id_release, id_label, name in db.read_sql("SELECT DISTINCT id_release, id_label, name_label FROM release_labels ORDER BY ALL").iter_rows():
            if id_release in self.album_of and is_label(id_label, name):
                found[self.album_of[id_release]][id_label] = plain_name(name)
                qty[id_label].add(self.album_of[id_release])
        small = {id_ for id_, albums in qty.items() if len(albums) <= MOST_ON_LABEL}
        return {album: {id_: name for id_, name in labels.items() if id_ in small} for album, labels in found.items()}, "Both on {}"


def heard_track(title: str, tracks: list, by: str, record: str) -> int | None:
    """Which track of a record a video is of, by the title of the video, as Discogs does not say it.

    Args:
        title (str): The title of the video.
        tracks (list): The tracks of the record, each with a `title`.
        by (str): Who the record is by. Taken out once, or "Black Sabbath - N.I.B." is the track "Black Sabbath".
        record (str): The title of the record. The track with that name gives way to another one that is in the title too.

    Returns:
        int | None: The place of the track, None when the title names none or more than one.
    """
    titles = [track["title"] for track in tracks]
    artists = [by, *by.split(", ")]
    words = folded([title, record, *artists, *titles])
    left = f" {words[title]} "
    if _WHOLE.search(left):
        return None
    for artist in dict.fromkeys(f" {words[name]} " for name in artists):
        if artist.strip() and left != artist:
            left = left.replace(artist, "  ", 1)
    found = []
    # The longest first, and taken out: "Flamenco Sketches" is in "Flamenco Sketches (Alternate Take)" as well
    for place in sorted(range(len(titles)), key=lambda place: -len(words[titles[place]])):
        name = words[titles[place]]
        if len(name) > 1 and (f" {name} " in left or any(words[titles[other]] == name for other in found)):
            found.append(place)
            left = left.replace(f" {name} ", " | ", 1)
    if len(found) > 1:
        found = [place for place in found if words[titles[place]] != words[record]]
    return found[0] if len(found) == 1 else None


def as_heard(title: str, seconds: int | None, record: dict) -> dict:
    """A video as a track of a record, for one that the record does not list."""
    seconds = seconds if seconds and SHORTEST <= seconds <= LONGEST else None
    return _with_record({"position": "", "title": title, "seconds": seconds, "is_estimate": bool(seconds)}, record)


def _tracks(rows: list, videos: list) -> list:
    """The tracks of a record as a set keeps them, without the headings. One without a length gets that of its video."""
    if any((position or "").strip() for position, _, _ in rows):
        rows = [row for row in rows if (row[0] or "").strip()]
    by_video = to_track([title for _, title, _ in rows], videos) if videos else {}
    found = []
    for place, (position, title, duration) in enumerate(rows):
        seconds = seconds_of(duration) or None
        about = None if seconds else next((video["duration"] for video in by_video.get(place, ())), None)
        found.append({"position": (position or "").strip(), "title": title or "?", "seconds": seconds or about, "is_estimate": bool(about)})
    return found


def _with_record(track: dict, about: dict) -> dict:
    return {"type": about["type"], "id": about["id"]} | track | {"length": _as_length(track["seconds"]), "record": about["title"], "by": about["by"]}



def _has(text: str, word: str) -> bool:
    """Whether a word of a text begins with this."""
    return f" {word}" in f" {text}"


def _minutes(time: str) -> int:
    return int(time[:2]) * 60 + int(time[3:])


def _as_time(seconds: int) -> str:
    minutes = round(seconds / 60) % 1440
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _as_length(seconds: int | None) -> str | None:
    if not seconds:
        return None
    return f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}" if seconds >= 3600 else f"{seconds // 60}:{seconds % 60:02}"
