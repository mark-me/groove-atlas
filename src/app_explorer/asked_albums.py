"""What Discogs has of an album that the explorer comes by: its videos, and its tracks for a set. Each album is asked for once."""

from app_explorer.settings import load_settings
from app_explorer.settings_page import discogs, use_keys

# By the type and the id of an album, until the app starts again
_answers = {}


def album_at_discogs(type_album: str, id_album: int) -> dict | None:
    """Asks Discogs for an album, or gives what it said before.

    Args:
        type_album (str): `master`, or `release` for what came out in one version only.
        id_album (int): Its id at Discogs, among those of that type.

    Returns:
        dict | None: Its `videos` and its `tracks`, named as in the database. None when Discogs does not answer, and then it is asked again the next time.
    """
    key = type_album, id_album
    if key not in _answers:
        use_keys(load_settings())
        found = discogs.album(type_album, id_album)
        if found is None:
            return None
        _answers[key] = {
            "videos": [
                {"url_video": video.get("uri"), "title": video.get("title"), "duration": video.get("duration")}
                for video in found.get("videos") or [] if video.get("embed", True)
            ],
            "tracks": [(track.get("position"), track.get("title"), track.get("duration")) for track in found.get("tracklist") or []],
        }
    return _answers[key]
