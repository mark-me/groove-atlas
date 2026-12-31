"""Finds band families: artists who belong together, as members went from one to another."""

from collections import Counter
from itertools import combinations

import igraph as ig

from .leiden import leiden

# A family has so many artists. One with more than the most is divided
FEWEST, MOST = 3, 12


def families(played: dict, albums: dict) -> list:
    """The families, those with the most albums first.

    Args:
        played (dict): Per person the artists they are a member of, or are themselves, each with the
            albums by that artist that they play on.
        albums (dict): The albums per artist.

    Returns:
        list: Each with its `artists`, those with the most albums first, the `people` who tie two or more
            of them, those of the most artists first, and its number of albums (`qty_albums`).
    """
    ties = {person: by for person, by in played.items() if len(by) > 1}
    weights = Counter(pair for by in ties.values() for pair in combinations(sorted(by), 2))
    found = []
    for part in _parts(weights):
        if len(part) < FEWEST:
            continue
        among = {person: {a: on for a, on in by.items() if a in part} for person, by in ties.items()}
        among = {person: by for person, by in among.items() if len(by) > 1}
        found.append({
            "artists": sorted(part, key=lambda a: (-len(albums[a]), a)),
            "people": dict(sorted(among.items(), key=lambda one: (-len(one[1]), -sum(map(len, one[1].values())), one[0]))),
            "qty_albums": len(set().union(*(albums[a] for a in part))),
        })
    return sorted(found, key=lambda family: (-family["qty_albums"], family["artists"][0]))


def _parts(weights: dict) -> list:
    """The artists that hang together. What is too large is divided, by how many people tie each two."""
    ids = sorted({artist for pair in weights for artist in pair})
    place = {artist: i for i, artist in enumerate(ids)}
    graph = ig.Graph(n=len(ids), edges=[(place[a], place[b]) for a, b in weights])
    found = []
    for whole in graph.connected_components():
        smaller = [whole]
        if len(whole) > MOST:
            inside = graph.subgraph(whole)
            strong = [weights[ids[whole[line.source]], ids[whole[line.target]]] for line in inside.es]
            smaller = [[whole[i] for i in part] for part in leiden(inside, strong)]
        for part in smaller:
            some = {ids[i] for i in part}
            if len(some) > MOST and len(smaller) > 1:
                found += _parts({pair: much for pair, much in weights.items() if some.issuperset(pair)})
            else:
                found.append(some)
    return found
