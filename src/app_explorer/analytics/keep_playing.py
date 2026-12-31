"""What the television goes on with after a record: the albums that are close to it."""

from db_operations import DBStorage

from .releases import Release
from .turntable import sides, to_play, youtube_id

# It goes on with so many albums at most
QTY_ALBUMS = 8


def goes_on_with(file_db: str, record: Release, records: dict) -> list:
    """The albums that follow a record, the closest first.

    Args:
        file_db (str): The database.
        record (Release): The record that plays first.
        records (dict): The records of the collection, as `Tuner.records` gives them.

    Returns:
        list: At most eight, as `Release.close` gives them. One without a video at YouTube is not among them.
    """
    close = record.close(records, qty=None)
    listed = ", ".join(str(int(one["id_release"])) for one in close) or "NULL"
    videos = DBStorage(file_db).read_sql(f"SELECT id_release, url_video FROM release_videos WHERE id_release IN ({listed})")
    plays = {id_release for id_release, url in videos.iter_rows() if youtube_id(url)}
    return [one for one in close if one["id_release"] in plays][:QTY_ALBUMS]


def videos_of(record: Release) -> list:
    """The videos of a record as the television plays them, each with its `id`, `title` and `url`."""
    return [
        {"id": video["id_youtube"], "title": video["title"] or "Video", "url": video["url_video"]}
        for video in to_play(sides(record.tracks(), record.videos()))
    ]
