"""The way from one artist to another, along who belongs together and along albums."""

from collections import defaultdict
from dataclasses import dataclass, field

import igraph as ig

# A tie without a record is a little more than a step, so that an album wins from it
DIRECT = 1.01
# The two kinds of point in the graph
ARTIST, ALBUM = "artist", "album"


@dataclass
class Step:
    """What leads from one artist to the next.

    Attributes:
        id_artist: Who it leads to.
        ties: The kinds of tie, when they belong together without a record.
        id_album: The album both are on, or None.
        parts: What the two did on it. Who is not in it made the album.
    """

    id_artist: int
    ties: list = field(default_factory=list)
    id_album: int | None = None
    parts: list = field(default_factory=list)


def find_way(edges: list, names: dict, id_from: int, id_to: int) -> list[Step] | None:
    """The shortest way from one artist to another.

    Two artists on one album are one step apart, also when neither of them made it. With as many
    steps an album wins from a tie without one, and one with fewer people from one with more.

    Args:
        edges (list): Per tie that counts the two artists, the lower id first, the kind, the album
            or None, and what was done, starting with the name of who did it.
        names (dict): The name per artist.
        id_from (int): The artist to start from.
        id_to (int): The artist to reach.

    Returns:
        list[Step] | None: The steps, none for the same artist, or None when there is no way.
    """
    if id_from == id_to:
        return []
    direct, on, did = defaultdict(set), defaultdict(set), defaultdict(set)
    for one, other, kind, id_album, detail in edges:
        if id_album is None:
            direct[one, other].add(kind)
        else:
            on[id_album] |= {one, other}
            did[id_album].add(detail or "")
    steps, before, album = [], id_from, None
    for kind, id_ in _shortest(direct, on, id_from, id_to):
        if kind == ALBUM:
            album = id_
            continue
        if album is None:
            steps.append(Step(id_, ties=sorted(direct[min(before, id_), max(before, id_)])))
        else:
            both = (f"{names[before]}: ", f"{names[id_]}: ")
            parts = sorted(part for part in did[album] if part.startswith(both))
            steps.append(Step(id_, id_album=album, parts=parts))
        before, album = id_, None
    return steps or None


def _shortest(direct: dict, on: dict, id_from: int, id_to: int) -> list:
    """The artists and albums on the shortest way, without the first; empty when there is none."""
    lines = [((ARTIST, one), (ARTIST, other), DIRECT) for one, other in sorted(direct)]
    for id_album, artists in sorted(on.items()):
        # Half a step to the album and half from it. The rest only decides between equal ways
        half = 0.5 + min(len(artists), 100) / 1e5
        lines += [((ARTIST, id_), (ALBUM, id_album), half) for id_ in sorted(artists)]
    points = sorted({end for line in lines for end in line[:2]})
    index = {point: i for i, point in enumerate(points)}
    start, end = index.get((ARTIST, id_from)), index.get((ARTIST, id_to))
    graph = ig.Graph(n=len(points), edges=[(index[one], index[other]) for one, other, _ in lines])
    if start is None or end is None or end not in graph.subcomponent(start):
        return []
    weights = [weight for *_, weight in lines]
    return [points[i] for i in graph.get_shortest_paths(start, to=end, weights=weights)[0][1:]]
