"""What ties two records, and two artists, in the words of the explorer.

What is kept in the logbook is what ties them, and not the sentence. So the words can change, and a journey of before
has the new ones too.
"""

import re

from app_explorer.instruments import SECTION_OF
from app_explorer.names import plain_name

# What someone did for an album. An instrument has its own name, and who `made` it has it as an album of their own
_DID = {
    "plays": "plays on", "is": "is on", "credit": "is in the credits of", "track": "has a track on", "producer": "produced",
    "remix": "has a remix on", "mix": "mixed", "wrote": "wrote a song on", "made": "made",
}
_VOICES = {"Backing Vocals": "sings backing vocals on", "Rap": "raps on", "Whistling": "whistles on"}
# What nobody plays
_NO_INSTRUMENT = {"Human Beatbox", "Loops", "Sampler", "Handclaps", "Electronics", "Drum Machine", "Vocoder"}
# Instruments with a name in them
_NAMED = re.compile(r"\b(hammond|fender rhodes|wurlitzer|moog|ondes martenot|jew's|french|english)\b")
# A group with the name of who leads it: "Gil Evans And His Orchestra", "The Bill Evans Trio"
_GROUP_OF = re.compile(
    r"(?:(?:and|&) (?:his|her|the|their) .+|(?:new |big |jazz |blues |all[- ]star )*(?:solo|duo|trio|quartet|quartette|quintet|sextet|septet|octet"
    r"|nonet|tentet|orchestra|band|group|ensemble|experience|combo|workshop|all[- ]stars)s?)$"
)
# Of a record by more names than this only the first is said
MOST_NAMES = 3


def is_played(instrument: str) -> bool:
    """Whether to say of someone that they play it."""
    return instrument not in _NO_INSTRUMENT


# "The Hollies have", and "The Duo has"
_MANY = re.compile(r"the .+[^s]s", re.IGNORECASE)
_OF_MANY = {"is": "are", "has": "have", "plays": "play", "sings": "sing", "raps": "rap", "whistles": "whistle"}


def verb(did: str, who: str = "") -> str:
    """What someone did for an album, for between their name and whose it is.

    Args:
        did (str): An instrument of `instruments.py`, or a key of `_DID`.
        who (str): Their name, as that of a group can ask for "have".
    """
    first, _, rest = _verb(did).partition(" ")
    return f"{_OF_MANY.get(first, first) if _MANY.fullmatch(who) else first} {rest}".strip()


def _verb(did: str) -> str:
    if did in _DID:
        return _DID[did]
    if SECTION_OF.get(did) == "Voices":
        return _VOICES.get(did, "sings on")
    return f"plays {_NAMED.sub(lambda name: name[1].title().replace("'S", "'s"), did.lower())} on"


def short(name: str) -> str:
    """Whose record it is. Of more than three names only the first, or the sentence is a list."""
    names = re.split(r", | / ", name)
    return f"{names[0]} and others" if len(names) > MOST_NAMES else name


def leads(person: str, group: str) -> bool:
    """Whether a group is that of someone, by its name alone."""
    one, other = (re.sub(r"^the ", "", name.lower()) for name in (person, group))
    return other.startswith(f"{one} ") and bool(_GROUP_OF.match(other[len(one) + 1 :]))


def in_words(tie: dict | None) -> str:
    """The sentence for what ties two records or two artists. It can be read by itself, and names no titles.

    Args:
        tie (dict | None): Its `kind`, whom it is `by` and what else belongs to that kind. None without a tie.

    Returns:
        str: The sentence, without a stop at the end. Empty without a tie, or for a kind of a later version.
    """
    tell = _SENTENCES.get(tie["kind"]) if tie else None
    return tell(tie) if tell else ""


def _person(tie: dict) -> str:
    """Of someone who is on both records, with what they `did` on each."""
    who, (one, other) = tie["who"], tie["did"]
    a, b = (short(name) for name in tie["by"])
    if one == "made":
        return f"{who} {verb(other, who)} a record by {b}"
    if other == "made":
        return f"{who} {verb(one, who)} a record by {a}, and made this one"
    first, then = verb(one, who), verb(other, who)
    if first != then and "plays" in (one, other) and all(did == "plays" or did in SECTION_OF for did in (one, other)):
        # Of one of them it is not known what they play
        first = then = verb("is", who)
    if first == then:
        return f"{who} {first} records by {a} and by {b}"
    play, _, instrument = then.partition(" ")
    if play in ("plays", "play") and first.startswith(f"{play} "):
        return f"{who} {first} a record by {a}, and {instrument} one by {b}"
    return f"{who} {first} a record by {a}, and {then} one by {b}"


def _song(tie: dict) -> str:
    a, b = (short(name) for name in tie["by"])
    return f"{a} and {b} both " + (f"recorded the song “{tie['name']}”" if tie["is_known"] else f"have a track called “{tie['name']}”")


def _studio(tie: dict) -> str:
    a, b = (short(name) for name in tie["by"])
    return f"{a} and {b} both recorded at {tie['name']}"


def _label(tie: dict) -> str:
    a, b = (short(name) for name in tie["by"])
    return f"{a} and {b} both have a record on the label {tie['name']}"


def _both(tie: dict) -> str:
    """Of who was in both groups, the first two by name."""
    who, qty = tie["who"], tie["qty"]
    a, b = tie["by"]
    if qty == 1:
        return f"{who[0]} has been in both {a} and {b}"
    if qty == 2:
        return f"{who[0]} and {who[1]} have been in both {a} and {b}"
    return f"{who[0]}, {who[1]} and {qty - 2} other{'s' if qty > 3 else ''} have been in both {a} and {b}"


_SENTENCES = {
    "person": _person,
    "song": _song,
    "studio": _studio,
    "label": _label,
    # Between the artists themselves
    "group": lambda tie: f"{tie['by'][1]} is the group of {tie['by'][0]}",
    "names": lambda tie: f"{tie['by'][0]} and {tie['by'][1]} are two names of the same artist",
    "member": lambda tie: f"{tie['by'][0]} has been in {tie['by'][1]}",
    "both": _both,
}


def reasons(near: dict | None, tie: dict | None) -> dict:
    """What to say of a way: what the artists are to each other comes first, and then who happens to be on both.

    Args:
        near (dict | None): What ties the artists themselves.
        tie (dict | None): What ties the two records.

    Returns:
        dict: The sentence (`why`), and the one after it (`also`): None when that is about someone the first one names already.
    """
    first, then = in_words(near), in_words(tie)
    if not first:
        return {"why": then, "also": None}
    return {"why": first, "also": then if then and not (tie.get("who") and tie["who"] in first) else None}


def signal(tie: dict) -> str:
    """What is said of an unknown signal: who is there and what they do, and not whose star it is."""
    return f"{tie['who']} {verb(tie['did'][1], tie['who'])} a record there"


def nearness(one: str, other: str, members: dict, aliases: dict, rank) -> dict | None:
    """What ties two artists themselves.

    Args:
        one (str): The name of the one you leave.
        other (str): The name of the one you go to.
        members (dict): The names of who has been in a group, by its name in small letters.
        aliases (dict): The other names of an artist, by their name in small letters.
        rank: Gives the order of a name among several who were in both, the first to be named the lowest.

    Returns:
        dict | None: The tie as `in_words` takes it, None without one.
    """
    a, b = one.lower(), other.lower()
    for person, group in ((one, other), (other, one)):
        if leads(person, group):
            return {"kind": "group", "by": [person, group]}
    if b in _small(aliases.get(a, ())) or a in _small(aliases.get(b, ())):
        return {"kind": "names", "by": [one, other]}
    for person, group in ((one, other), (other, one)):
        if person.lower() in _small(members.get(group.lower(), ())):
            return {"kind": "member", "by": [person, group]}
    both = members.get(a, set()) & members.get(b, set())
    if not both:
        return None
    # Who a group is named after says the most
    who = sorted(both, key=lambda name: (name not in one and name not in other, *rank(name), name))
    return {"kind": "both", "who": who[:2], "qty": len(who), "by": [one, other]}


def _small(names) -> set:
    return {name.lower() for name in names}


def shown(name: str) -> str:
    """A name as the explorer has it: without the number of a namesake and the * of a variation."""
    return re.sub(r"\*(?=\W|$)", "", plain_name(name)).strip()
