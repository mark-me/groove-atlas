"""What Discogs has of an album that the explorer comes by: its videos, its tracks for a set, and who did what on it. Each album is asked for once."""

from collections import defaultdict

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
        dict | None: Its `videos` and its `tracks`, named as in the database, and its `credits`: by the id of who it is the role and the title of the track of each,
            None for a credit of the whole album. None when Discogs does not answer, and then it is asked again the next time.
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
            "credits": _credits(found),
        }
    return _answers[key]


def told_before(type_album: str, id_album: int) -> dict | None:
    """What Discogs said of an album before, as `album_at_discogs` gives it. It asks nothing: None when nothing was."""
    return _answers.get((type_album, id_album))


def _credits(found: dict) -> dict:
    credits = defaultdict(list)
    for title, some in ((None, found), *((track.get("title"), track) for track in found.get("tracklist") or [])):
        for one in some.get("extraartists") or []:
            if one.get("id") and one.get("role"):
                credits[one["id"]].append((one["role"], title))
    return dict(credits)
