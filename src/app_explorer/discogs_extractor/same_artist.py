"""Finds which names are of one artist, by the other names that Discogs gives."""

from collections import Counter, defaultdict

import igraph as ig

from db_operations import DBStorage


def one_each(aliases: list, members: dict, groups: set, named_after: dict, on: Counter) -> dict:
    """The one name that all names of an artist count as.

    Someone's names are one, also through a third name. The names of a group are one as well, and those are of a person when
    they are another name of nobody else, as "Palace" is of Will Oldham. So the members of a group never become one.

    Args:
        aliases (list): The pairs of ids that are of one artist, from either side.
        members (dict): The members per group.
        groups (set): The ids that are a group, also those without members that are known.
        named_after (dict): Per group the member it is named after, without those that are named after nobody.
        on (Counter): On how many albums of the collection each id is.

    Returns:
        dict: Per id the one that it counts as: the one on the most albums, for a group that of the person. Not those that count
            as themselves.
    """
    groups = groups | members.keys()
    persons = [pair for pair in aliases if not groups & set(pair)]
    one = {id_: _most(some, on) for some in _together(persons) for id_ in some}
    whose = defaultdict(set)
    for pair in aliases:
        for group in groups & set(pair):
            whose[group] |= {one.get(id_, id_) for id_ in pair if id_ not in groups}
    for group in groups & {id_ for pair in aliases for id_ in pair}:
        if group in named_after:
            whose[group].add(one.get(named_after[group], named_after[group]))
    of_groups = _together([pair for pair in aliases if groups.issuperset(pair)])
    alone = whose.keys() - set().union(*of_groups)
    of_one = defaultdict(set)
    for some in [*of_groups, *({group} for group in alone)]:
        people = set().union(*(whose[group] for group in some))
        # A name that is on no record can be of a group as well, so one that is on a record goes first
        people = {person for person in people if on[person]} or people
        if len(people) == 1:
            of_one[people.pop()] |= some
        else:
            one |= dict.fromkeys(some, _most(some, on))
    known = set().union(*members.values()) | one.keys() - groups
    for person, some in of_one.items():
        # A name that says nothing of a person, no group with them and no other name, is one more name of the group
        chosen = person if on[person] and person in known else _most(some | {person}, on)
        one |= {id_: chosen for id_, theirs in one.items() if theirs == person} | dict.fromkeys(some | {person}, chosen)
    return {id_: chosen for id_, chosen in one.items() if id_ != chosen}


def _most(ids: set, on: Counter) -> int:
    return min(ids, key=lambda id_: (-on[id_], id_))


def _together(pairs: list) -> list:
    """The ids that hang together."""
    ids = sorted({id_ for pair in pairs for id_ in pair})
    place = {id_: i for i, id_ in enumerate(ids)}
    graph = ig.Graph(n=len(ids), edges=[(place[a], place[b]) for a, b in pairs])
    return [{ids[i] for i in part} for part in graph.connected_components()]


def ones(db: DBStorage) -> dict:
    """The one name that each other name counts as, as the last load found it. Empty before a load looked for them."""
    if not db.table_exists("same_artist"):
        return {}
    return dict(db.read_sql("SELECT id_artist, id_one FROM same_artist").rows())


def one_of(db: DBStorage, id_artist: int) -> int:
    """The one that an artist counts as: themselves, or another name of theirs."""
    return ones(db).get(id_artist, id_artist)


def names_of(db: DBStorage, ids: set) -> dict:
    """All the ids of these artists, themselves included, each with the one of `ids` that it counts as."""
    return {id_: one for id_, one in ones(db).items() if one in ids} | {id_: id_ for id_ in ids}
