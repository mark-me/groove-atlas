"""The tracks of a record on a turntable: its sides, a ring for each track, and the video of each."""

import math
import re

# "A1", "B", "AA2" or "C1a": a letter, or the same one twice, is a side
_SIDE = re.compile(r"(([A-Z])\2?)-?(\d[\w.-]*|[a-z]|\.\d+)?")
# "2-1" or "CD2-1": the second disc of a set
_DISC = re.compile(r"(?:CD|DVD|SACD)?\s?(\d+)-\d+\w*", re.IGNORECASE)
_LENGTH = re.compile(r"(?:(\d+):)?(\d+):(\d\d)")

# With more than this on a side, the rings are too thin to choose
RINGS = 20
# In the picture of 580 by 500: the middle of the record, the outside of the first ring, and the
# inside of the last
MIDDLE, OUTER, INNER = 250, 232, 90
# Of the room, this part is the same for all, so a short track has a ring to see too
SAME = 0.25
# Where the arm hangs, and at which angle it reaches the record
ARM, ANGLE = (540, 70), 0.42


def sides(tracks: list, videos: list) -> dict:
    """Divides the tracks over the sides of a record.

    Args:
        tracks (list): The tracks in their order, each with a `position`, `title` and `duration`.
        videos (list): The videos, each with a `title` and `url_video`.

    Returns:
        dict: The `sides`, and the `videos` that belong to no track. A side has a `name`, None when
            there is only one, the `tracks`, its `length` as text, and whether it `has_rings` and
            the lengths are known (`has_lengths`). A track also has `is_heading`, its `videos`, and
            on a side with rings the `ring` with its `radius`, `width` and the path of the `arm`.
    """
    tracks = [track | {"videos": [], "is_heading": False} for track in tracks]
    left = _match(tracks, videos)
    found = _divide(tracks)
    return {
        "sides": [
            {"name": name if len(found) > 1 else None, "tracks": some} | _rings(some)
            for name, some in found.items()
        ],
        "videos": left,
    }


def _side_of(position: str) -> str | None:
    if side := _SIDE.fullmatch(position):
        return f"side {side[1]}"
    if disc := _DISC.fullmatch(position):
        return f"disc {int(disc[1])}"
    return None


def _divide(tracks: list) -> dict:
    """The tracks per side, by its name."""
    has_positions = any(track["position"] for track in tracks)
    found, headings = {}, []
    for track in tracks:
        position = (track["position"] or "").strip()
        if has_positions and not position:
            # Discogs has the name of a part, such as a suite, as a track without a position
            track["is_heading"] = True
            headings.append(track)
            continue
        found.setdefault(_side_of(position), []).extend([*headings, track])
        headings = []
    if headings:
        found[list(found)[-1]].extend(headings)
    if None in found and len(found) > 1:
        found["the other tracks"] = found.pop(None)
    return found


def _seconds(duration: str | None) -> int | None:
    length = _LENGTH.fullmatch((duration or "").strip())
    return int(length[1] or 0) * 3600 + int(length[2]) * 60 + int(length[3]) if length else None


def _rings(tracks: list) -> dict:
    """Gives each track of a side its ring, from the outside in, wider when it is longer."""
    tracks = [track for track in tracks if not track["is_heading"]]
    lengths = [_seconds(track["duration"]) for track in tracks]
    has_lengths = all(lengths)
    has_rings = len(tracks) <= RINGS
    if has_rings:
        reach = OUTER
        for track, length in zip(tracks, lengths, strict=True):
            share = length / sum(lengths) if has_lengths else 1 / len(tracks)
            width = (OUTER - INNER) * (SAME / len(tracks) + (1 - SAME) * share)
            track["ring"] = {
                "radius": round(reach - width / 2, 1),
                "width": round(width - min(3, width / 4), 1),
                "arm": _arm(reach - width / 2),
            }
            reach -= width
    return {"length": _as_text(sum(lengths)) if has_lengths else None, "has_lengths": has_lengths, "has_rings": has_rings}


def _arm(radius: float) -> str:
    x, y = MIDDLE + radius * math.cos(ANGLE), MIDDLE + radius * math.sin(ANGLE)
    return f"M{ARM[0]} {ARM[1]}L{ARM[0] + 6} {y - 40:.1f}L{x:.1f} {y:.1f}"


def _as_text(seconds: int) -> str:
    hours, minutes = seconds // 3600, seconds // 60 % 60
    return f"{hours}:{minutes:02}:{seconds % 60:02}" if hours else f"{minutes}:{seconds % 60:02}"


def _words(title: str | None) -> str:
    """The words of a title, with a space around each, so only whole words are found."""
    return f" {' '.join(re.findall(r'\w+', (title or '').replace('’', '').replace("'", '').casefold()))} "


def _match(tracks: list, videos: list) -> list:
    """Gives each video to the track with the longest title that is in its own; returns the others."""
    named = sorted(((_words(track["title"]), track) for track in tracks), key=lambda pair: -len(pair[0]))
    left = []
    for video in videos:
        title = _words(video["title"])
        track = next((track for words, track in named if words.strip() and words in title), None)
        (track["videos"] if track else left).append(video)
    return left
