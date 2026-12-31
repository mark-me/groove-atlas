"""Derives which songs the collection has by more than one artist."""

from collections import Counter, defaultdict

from db_operations import DBStorage

from app_explorer.compare import folded
from app_explorer.names import VARIOUS, plain_name
from app_explorer.roles import wrote

from .albums import Albums
from .songs import bare_title, divide, is_song, last_names, names_of, others, single_names


class DeriveSongs(DBStorage):
    """Derives the songs, with the tracks that are one of them."""

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveSongs with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables song and song_track.

        A song has a `key` that is the same after each load, as its address has it: the title, and who wrote it
        when there is more than one song with that title. A track has whether its writer is known (`is_known`),
        whether it stands for its album (`is_shown`), as an album can have it on more than one pressing, and on how
        many albums by others the song is (`qty_others`).
        """
        albums = Albums(file_db=self.file_db)
        leaders = albums.leaders()
        tracks = self._tracks({release: album for release, album in albums.album_of.items() if leaders.get(album)})
        writers = self._writers()
        words = folded([one for by in writers.values() for name in by for one in single_names(name)])
        songs, rows, keys = [], [], set()
        for title, found in sorted(tracks.items()):
            by_album, on_track = defaultdict(set), defaultdict(set)
            for track in found:
                album = albums.album_of[track["id_release"]]
                on_track[album] |= writers.get((track["id_release"], track["position"]), set())
                by_album[album] |= on_track[album] or writers.get((track["id_release"], None), set())
            last = {album: set().union(*(last_names(name, words) for name in by)) for album, by in by_album.items()}
            for on, unknown, is_alone in _songs(*divide(last)):
                qty_others = others(on | unknown, leaders)
                if not any(qty_others.values()):
                    continue
                # Who is named with a whole record can have written the rest of it
                sure = Counter(name for album in on for name in on_track[album])
                names = names_of(sure or Counter(name for album in on for name in by_album[album]), words)
                key = _key(title, "" if is_alone or not names else next(iter(last_names(names[0], words)), ""), keys)
                known = [track for track in found if albums.album_of[track["id_release"]] in on | unknown]
                artists = set().union(*(leaders[album] for album in on | unknown))
                called = Counter(bare_title(track["title"]) for track in known)
                songs.append((
                    len(songs), key, title, min(called, key=lambda name: (-called[name], name)), "\n".join(names), len(qty_others), len(artists),
                ))
                shown = {}
                for track in known:
                    album = albums.album_of[track["id_release"]]
                    # That of the pressing that was added first, when that has it
                    if album not in shown or (track["id_release"] == albums.first[album] != shown[album]["id_release"]):
                        shown[album] = track
                for track in known:
                    album = albums.album_of[track["id_release"]]
                    rows.append((
                        songs[-1][0], track["id_release"], track["place"], track["position"], track["title"], track["duration"],
                        album in on, shown[album] is track, qty_others[album],
                    ))
        columns = {
            "id_song": "INT", "key": "VARCHAR", "words": "VARCHAR", "title": "VARCHAR", "writers": "VARCHAR", "qty_albums": "INT", "qty_artists": "INT",
        }
        self.store_rows("song", columns, songs)
        columns = {
            "id_song": "INT", "id_release": "BIGINT", "place": "INT", "position": "VARCHAR", "title": "VARCHAR", "duration": "VARCHAR",
            "is_known": "BOOLEAN", "is_shown": "BOOLEAN", "qty_others": "INT",
        }
        self.store_rows("song_track", columns, rows)

    def _tracks(self, album_of: dict) -> dict:
        """The tracks of these records that are a song, by their title as it is compared.

        Each has its `place` among those of its release, from 0.
        """
        rows = self.read_sql("SELECT id_release, position, title, duration FROM release_tracks ORDER BY rowid").to_dicts()
        of_release = defaultdict(list)
        for row in rows:
            if row["id_release"] in album_of:
                of_release[row["id_release"]].append(row | {"place": len(of_release[row["id_release"]])})
        words = folded([bare_title(row["title"]) for row in rows])
        found = defaultdict(list)
        for some in of_release.values():
            has_positions = any(row["position"] for row in some)
            for row in some:
                title = words[bare_title(row["title"])]
                # Without a position it is a heading, when the others have one
                if is_song(title) and (row["position"] or not has_positions):
                    found[title].append(row)
        # A title on one record is on no other one
        return {title: some for title, some in found.items() if len(some) > 1}

    def _writers(self) -> dict:
        """The names of who wrote each track, by the release and the position, and by None for the whole release."""
        sql = f"""
            SELECT id_release, position, name_artist, role FROM release_track_artists WHERE id_artist != {VARIOUS}
            UNION SELECT id_release, NULL, name_artist, role FROM release_credits WHERE id_artist != {VARIOUS}
        """
        found = defaultdict(set)
        for id_release, position, name, role in self.read_sql(sql).iter_rows():
            if name and wrote(role):
                found[id_release, position].add(plain_name(name))
        return dict(found)


def _songs(songs: list, unknown: set) -> list:
    """The songs with one title, each with the albums that are only thought to have it, and whether it is the only one."""
    if len(songs) == 1:
        return [(songs[0], unknown, True)]
    # With several, nobody can say of which these are
    return [(on, set(), False) for on in songs] + ([(set(), unknown, True)] if unknown else [])


def _key(title: str, writer: str, taken: set) -> str:
    """The key of a song, that no other has."""
    key = first = "-".join(f"{title} {writer}".split())
    number = 1
    while key in taken:
        number += 1
        key = f"{first}-{number}"
    taken.add(key)
    return key
