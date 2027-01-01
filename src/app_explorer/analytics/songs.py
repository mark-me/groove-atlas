"""The songs that the collection has by more than one artist."""

from collections import defaultdict

from app_explorer.compare import folded
from db_operations import DBStorage

from .tuner import Tuner, records_of
from .turntable import to_track

# So many songs are shown at once
QTY_SONGS = 60


class Songs(DBStorage):
    """Reads the songs that the last load has derived."""

    def has_looked(self) -> bool:
        """Whether a load has looked for songs. One of a version before this did not."""
        return self.table_exists("song")

    def all(self) -> list:
        """All songs, each as `find` gives them. None when no load has looked for them."""
        return [_song(row) for row in self.read_sql("SELECT * FROM song").to_dicts()] if self.has_looked() else []

    def find(self, text: str = "") -> dict:
        """The songs, or those with a text in their title.

        Args:
            text (str): Words of the title, also parts of them. Empty for all songs.

        Returns:
            dict: The `text`, how many there are (`qty`), and the first of the `songs`: those by the most artists, and
                with a text those that begin with it before the others. Each has its `key`, `title`, `writers`,
                `qty_albums` and `qty_artists`.
        """
        text = text.strip()
        found = self.all()
        asked = folded([text])[text]
        if text:
            found = [song for song in found if all(word in song["words"] for word in asked.split())]
        found.sort(key=lambda song: (
            song["words"] != asked, not song["words"].startswith(asked), -song["qty_artists"], -song["qty_albums"], song["words"], song["key"],
        ))
        return {"text": text, "qty": len(found), "songs": found[:QTY_SONGS]}

    def song(self, key: str) -> dict | None:
        """A song with the albums that have it.

        Args:
            key (str): Its key, as `find` gives it.

        Returns:
            dict | None: The song, with its `known` versions and those that only have its title (`unknown`), from old to new,
                and the `others` with the same title. A version is a record with the `position`, the `duration` and the
                `video` of the track, None without one. None when there is no such song.
        """
        if not self.has_looked():
            return None
        row = self.read_sql("SELECT * FROM song WHERE key = :key", key=key).to_dicts()
        if not row:
            return None
        song = _song(row[0])
        records = Tuner(file_db=self.file_db).by_pressing(records_of(self.file_db))
        sql = "SELECT id_release, place, position, duration, is_known FROM song_track WHERE id_song = :id_song AND is_shown"
        tracks = [track for track in self.read_sql(sql, id_song=song["id_song"]).to_dicts() if track["id_release"] in records]
        videos = self._videos([track["id_release"] for track in tracks])
        versions = [
            records[track["id_release"]] | track | {"video": next(iter(videos.get((track["id_release"], track["place"]), ())), None)} for track in tracks
        ]
        versions.sort(key=lambda one: (one["year"] or 9999, one["title"].casefold(), one["id_release"]))
        sql = "SELECT * FROM song WHERE words = :words AND id_song != :id_song ORDER BY qty_albums DESC, key"
        return song | {
            "known": [one for one in versions if one["is_known"]],
            "unknown": [one for one in versions if not one["is_known"]],
            "others": [_song(other) for other in self.read_sql(sql, words=song["words"], id_song=song["id_song"]).to_dicts()],
        }

    def of_record(self, id_release: int) -> dict:
        """The songs on a record that are on albums by others too.

        Args:
            id_release (int): The record.

        Returns:
            dict: By the place of the track, from 0: the `key` of the song and on how many albums by others it is (`qty`).
        """
        if not self.has_looked():
            return {}
        sql = """
            SELECT st.place, s.key, st.qty_others AS qty FROM song_track st INNER JOIN song s ON s.id_song = st.id_song
            WHERE st.id_release = :id_release AND st.qty_others > 0
        """
        return {row["place"]: row for row in self.read_sql(sql, id_release=id_release).to_dicts()}

    def _videos(self, ids: list) -> dict:
        """The videos of each track on these records, by the release and the place of the track."""
        listed = ", ".join(map(str, ids)) or "NULL"
        tracks, videos = defaultdict(list), defaultdict(list)
        sql = f"SELECT id_release, title FROM release_tracks WHERE id_release IN ({listed}) ORDER BY rowid"
        for id_release, title in self.read_sql(sql).iter_rows():
            tracks[id_release].append(title)
        sql = f"SELECT id_release, title, url_video FROM release_videos WHERE id_release IN ({listed}) ORDER BY rowid"
        for row in self.read_sql(sql).to_dicts():
            videos[row["id_release"]].append(row)
        return {
            (id_release, place): some
            for id_release, of_release in videos.items() for place, some in to_track(tracks[id_release], of_release).items()
        }


def _song(row: dict) -> dict:
    return row | {"writers": row["writers"].split("\n") if row["writers"] else []}
