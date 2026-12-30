"""Finds scenes: people who keep playing together, on records by several artists."""

import random
from collections import Counter, defaultdict
from itertools import combinations

import igraph as ig

from .alike import LINE_UP

# Two people are tied when they are on so many albums together, by so many artists, within so many years
TOGETHER, ARTISTS, YEARS = 2, 2, 8
# A scene has so many people, and so many albums with so many of them on it, by so many artists
PEOPLE, ALBUMS, OF_THEM, BY = 4, 3, 3, 3
# With more of its albums by one artist than this, it is their band
ONE_ARTIST = 0.6


def pairs(players: dict, leaders: dict, years: dict) -> dict:
    """Who plays together, and on how many albums within the years that is.

    Args:
        players (dict): Per album who plays on it: people, no groups.
        leaders (dict): Per album the artists it is by, as `leader` gives them.
        years (dict): Per album its year. One without a year does not count.
    """
    on = defaultdict(list)
    for album in sorted(players, key=lambda a: (years.get(a) or 0, a)):
        if years.get(album) and leaders.get(album) and len(players[album]) <= LINE_UP:
            for pair in combinations(sorted(players[album]), 2):
                on[pair].append(album)
    found = {}
    for pair, albums in on.items():
        for first in albums if len(albums) >= TOGETHER else ():
            near = [a for a in albums if 0 <= years[a] - years[first] <= YEARS]
            if len(near) >= TOGETHER and len(set().union(*(leaders[a] for a in near))) >= ARTISTS:
                found[pair] = max(found.get(pair, 0), len(near))
    return found


def scenes(players: dict, leaders: dict, years: dict) -> list:
    """The scenes, those with the most albums first.

    Returns:
        list: Each with its `people`, those on the most of its albums first, its `albums` by year,
            and its `artists` with their number of albums.
    """
    tied = pairs(players, leaders, years)
    ids = sorted({person for pair in tied for person in pair})
    if not ids:
        return []
    place = {person: i for i, person in enumerate(ids)}
    graph = ig.Graph(n=len(ids), edges=[(place[a], place[b]) for a, b in tied])
    ig.set_random_number_generator(random.Random(1))
    try:
        parts = graph.community_leiden(objective_function="modularity", weights=list(tied.values()), n_iterations=10)
    finally:
        ig.set_random_number_generator(random)
    found = []
    for part in parts:
        core = {ids[i] for i in part}
        albums = [
            a for a in players
            if len(players[a] & core) >= OF_THEM and years.get(a) and leaders.get(a) and len(players[a]) <= LINE_UP
        ]
        artists = Counter(x for a in albums for x in leaders[a])
        if len(core) < PEOPLE or len(albums) < ALBUMS or len(artists) < BY:
            continue
        if max(artists.values()) > ONE_ARTIST * len(albums):
            continue
        often = Counter(p for a in albums for p in players[a] & core)
        found.append({
            "people": sorted(often, key=lambda p: (-often[p], p)),
            "albums": sorted(albums, key=lambda a: (years[a], a)),
            "artists": artists,
        })
    return sorted(found, key=lambda s: (-len(s["albums"]), s["people"][0]))
