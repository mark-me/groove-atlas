"""What you hear in the explorer: the videos of where you are, the best known track first.

Discogs does not say which track is the best known. What tells it is whether an album or a single has that name and how many people have it, and
how many others play it. For some artists the tracks are in `best_known.json`.
"""

import json
import math
import re
from collections import defaultdict
from collections.abc import Callable
from functools import cache
from pathlib import Path

from app_explorer.compare import folded
from app_explorer.missing import SQL_STAR_ALBUM
from db_operations import DBStorage

from .reasons import shown
from .turntable import youtube_id

FILE_BEST = Path(__file__).resolve().parent.parent / "best_known.json"
# So many tracks of a place are given, and so many people on an album are tried
QTY_TRACKS, QTY_PEOPLE = 8, 5
# A track begins at this part of it, and at so many seconds at most, or at so many when its length is not known
PART, MOST, UNKNOWN = 0.2, 35, 25
# A video that lasts longer is of more than a track, and a shorter one of less. In seconds
LONG, SHORT = 1000, 80
# Worse than this is no track of the artist
LEAST = -3

_OTHER = re.compile(
    r"\b(live|interview|cover|demo|karaoke|remix|review|rehearsal|trailer|teaser|documentary|making of|unboxing|reaction|concert|sessions?|instrumental|acoustic"
    r"|tv|vs|alternate|take \d)\b", re.IGNORECASE,
)
_WHOLE = re.compile(r"full album|full lp|full ep|complete album|album completo|\(full|side [ab12]\b|full \d", re.IGNORECASE)
_BRACKETS = re.compile(r"\([^)]*\)|\[[^\]]*\]")


class Sound(DBStorage):
    """Finds the tracks of a place in the explorer."""

    def __init__(self, file_db: str, ask: Callable[[str, int], list | None]) -> None:
        """Initializes Sound.

        Args:
            file_db (str): The database.
            ask (Callable): Gives the videos that Discogs has with an album, by its type and id. None when it does not answer.
        """
        super().__init__(file_db)
        self.ask = ask

    def at(self, album: dict, person: int | None = None, is_album: bool = False) -> list:
        """The tracks of a place, the best known first.

        Of an artist you have they are on your own records, whatever album it is. Of another one they are of the album. Without those it is who
        you travel along with, or who else is on the album, on a record of yours. Discogs is asked once at most.

        Args:
            album (dict): The album, as `Ways.album` gives it.
            person (int | None): Who ties it to the album you came from.
            is_album (bool): Whether the album itself was chosen, at a star where you were already.

        Returns:
            list: Each with its `id` at YouTube, its `title`, the second to `start` at, the `album` it is on, whom that is `by`, `who` it is that you
                hear, whether the album `is_new` to you, the `type` and `id_album` of that, and the `seconds` it lasts. Empty when there is nothing to hear.
        """
        is_yours = bool(self.read_sql("SELECT qty_own FROM star WHERE id_star = :id", id=album["id_star"]).item())
        if is_album and album["is_own"] and (found := self._of_albums([(album["type"], album["id_album"])])):
            return found
        if is_yours and not (is_album and not album["is_own"]) and (found := self._of_star(album["id_star"], album["name"])):
            return found
        return self._of_discogs(album) or self._of_people(album, person)

    def _of_star(self, id_star: int, name: str) -> list:
        """Tracks on records of yours by an artist, also when theirs is the second name on it."""
        own = self.read_sql("SELECT type, id_album FROM star_album WHERE is_own AND id_star = :id", id=id_star).rows()
        sql = f"""
            SELECT DISTINCT a.type, a.id_album FROM {SQL_STAR_ALBUM} a
            INNER JOIN release_artists ra USING (id_release) INNER JOIN star_person p USING (id_artist) WHERE p.id_star = :id
        """
        return self._of_albums(own) or self._of_albums(self.read_sql(sql, id=id_star).rows(), name)

    def _of_people(self, album: dict, person: int | None) -> list:
        """Tracks by the first of the people on an album of whom there are any: on a record of their own, or else on one they play on."""
        sql = """
            SELECT p.id_artist, p.id_star, p.name FROM star_person p LEFT JOIN (SELECT * FROM star_tie WHERE type = :type AND id_album = :id) t USING (id_artist)
            WHERE t.id_artist IS NOT NULL OR p.id_star = :star OR p.id_artist = :person
            ORDER BY p.id_artist IS NOT DISTINCT FROM :person DESC, p.id_star IS NOT DISTINCT FROM :star DESC, t.kind != 'plays', p.name, p.id_artist
        """
        people = self.read_sql(sql, type=album["type"], id=album["id_album"], star=album["id_star"], person=person).unique("id_artist", maintain_order=True)
        sql = "SELECT t.type, t.id_album FROM star_tie t INNER JOIN star_album a USING (type, id_album) WHERE a.is_own AND t.kind = 'plays' AND t.id_artist = :id"
        for id_artist, id_star, name in people.head(QTY_PEOPLE).iter_rows():
            found = self._of_star(id_star, name) if id_star is not None and id_star != album["id_star"] else []
            if found := found or self._of_albums(self.read_sql(sql, id=id_artist).rows(), name):
                return [track | {"who": shown(name)} for track in found]
        return []

    def _of_albums(self, albums: list, who: str | None = None) -> list:
        """Tracks on your pressings of these albums, each with the type and the id."""
        if not albums:
            return []
        listed = ", ".join(f"('{'master' if kind == 'master' else 'release'}', {int(id_album)})" for kind, id_album in albums)
        sql = f"""
            SELECT v.url_video, v.title, v.duration, a.title AS album, a.type, a.id_album, a.id_star, s.name AS by, a.qty_has
            FROM release_videos v INNER JOIN {SQL_STAR_ALBUM} one USING (id_release) INNER JOIN star_album a USING (type, id_album) INNER JOIN star s ON s.id_star = a.id_star
            WHERE (a.type, a.id_album) IN ({listed}) ORDER BY a.type, a.id_album, v.id_release, v.rowid
        """
        return self._ranked(self.read_sql(sql).to_dicts(), who)

    def _ranked(self, videos: list, who: str | None) -> list:
        """The videos that are a track, the best known first and each track once."""
        titles, songs = self._titles({video["id_star"] for video in videos}), self._songs() if videos else []
        words = folded([text for video in videos for text in (video["title"] or "", video["album"] or "", video["by"] or "", _bare(video))])
        albums_with = defaultdict(set)
        for video in videos:
            albums_with[video["id_star"], words[video["title"] or ""]].add((video["type"], video["id_album"]))
        best = _best_known()

        def points(video: dict) -> float:
            title, name = video["title"] or "", words[video["by"] or ""]
            text, album = f" {words[title]} ", words[video["album"] or ""]
            found = 0.3 * math.log1p(video["qty_has"] or 0) + 0.5 * min(len(albums_with[video["id_star"], words[title]]), 4)
            # Of an album with that name a bit less than of a single, as its track need not be the one
            found += max((math.log1p(qty) * (0.8 if one == album else 1.15) for one, qty in titles[video["id_star"]].items() if f" {one} " in text), default=0)
            found += 0.9 * math.log1p(max((qty for one, qty in songs if f" {one} " in text), default=0))
            found -= 2.5 * bool(_OTHER.search(title)) + 9 * _is_whole(video) + 3 * _is_short(video)
            bare = words[_bare(video)]
            for nth, one in enumerate(best.get(name, ())):
                # A title of one word is in too many others
                is_it = f" {one} " in text if " " in one else bare == one or (bare.endswith(f" {one}") and len(bare.split()) < 4)
                if is_it and "cover" not in title.casefold() and not _is_whole(video):
                    found += 40 - 5 * nth - 6 * bool(re.search(r"\blive\b", title, re.IGNORECASE))
            return found

        scored = sorted(((points(video), nth) for nth, video in enumerate(videos)), key=lambda one: (-one[0], one[1]))
        return _tracks([videos[nth] for found, nth in scored if found > LEAST], who, is_new=False)

    def _titles(self, stars: set) -> dict:
        """The titles of all albums and singles of these stars, as they are compared, with how many people have it."""
        sql = f"SELECT id_star, s.name, a.title, a.qty_has FROM star_album a INNER JOIN star s USING (id_star) WHERE id_star IN ({', '.join(map(str, sorted(stars))) or 'NULL'})"
        rows = [
            (id_star, name, part, qty or 0) for id_star, name, title, qty in self.read_sql(sql).iter_rows()
            for part in re.split(r"\s/\s|\s=\s", _BRACKETS.sub("", title or ""))
        ]
        words, found = folded([text for _, name, part, _ in rows for text in (name or "", part)]), defaultdict(dict)
        for id_star, name, part, qty in rows:
            one = words[part]
            if len(one) > 3 and one != words[name or ""]:
                found[id_star][one] = max(found[id_star].get(one, 0), qty)
        return found

    def _songs(self) -> list:
        """The songs that several artists play, with how many do."""
        return self.read_sql("SELECT words, qty_artists FROM song WHERE LENGTH(words) > 4").rows() if self.table_exists("song") else []

    def _of_discogs(self, album: dict) -> list:
        """Tracks of an album by what Discogs has with it, whichever pressing. A load has asked for some already."""
        key = {"type": album["type"], "id": album["id_album"]}
        if self.read_sql("SELECT COUNT(*) FROM album WHERE type = :type AND id_album = :id", **key).item():
            videos = self.read_sql("SELECT url_video, title, duration FROM album_videos WHERE type = :type AND id_album = :id ORDER BY rowid", **key).to_dicts()
        else:
            videos = self.ask(album["type"], album["id_album"]) or []
        words = folded([album["title"] or "", *(video["title"] or "" for video in videos)])
        name = f" {words[album['title'] or '']} "

        def points(video: dict) -> float:
            title = video["title"] or ""
            return 2 * (name in f" {words[title]} ") - 2 * bool(_OTHER.search(title)) - 6 * _is_whole(video) - 2 * _is_short(video)

        ordered = sorted(videos, key=points, reverse=True)
        return _tracks([video | {"album": album["title"], "by": album["name"], "type": album["type"], "id_album": album["id_album"]} for video in ordered], None, is_new=not album["is_own"])


def _tracks(videos: list, who: str | None, is_new: bool) -> list:
    """Videos as the script plays them, each track once."""
    words, found, had = folded([_BRACKETS.sub("", video["title"] or "") for video in videos]), [], set()
    for video in videos:
        id_video, title = youtube_id(video["url_video"]), words[_BRACKETS.sub("", video["title"] or "")]
        if id_video is None or id_video in had or title in had:
            continue
        had |= {id_video, title}
        seconds = video["duration"] or 0
        found.append({
            "id": id_video, "title": video["title"] or "Video", "start": min(MOST, round(seconds * PART)) if seconds else UNKNOWN,
            "album": video["album"], "by": shown(video["by"]), "who": shown(who or video["by"]), "is_new": is_new,
            # For a set: the record, and how long it is
            "type": video["type"], "id_album": video["id_album"], "seconds": seconds or None,
        })
    return found[:QTY_TRACKS]


def _bare(video: dict) -> str:
    """The title of a video without the name of the artist and what is between brackets."""
    return _BRACKETS.sub("", video["title"] or "").replace(video["by"] or "", "")


def _is_whole(video: dict) -> bool:
    return bool(_WHOLE.search(video["title"] or "")) or (video["duration"] or 0) > LONG


def _is_short(video: dict) -> bool:
    return 0 < (video["duration"] or 0) < SHORT


@cache
def _best_known() -> dict:
    """The tracks of `best_known.json` by the name of the artist, as they are compared, the best known first."""
    best = json.loads(FILE_BEST.read_text(encoding="utf-8"))
    words = folded([*best, *(title for titles in best.values() for title in titles)])
    return {words[name]: [words[title] for title in titles] for name, titles in best.items()}
