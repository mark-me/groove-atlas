"""Which credits of Discogs put someone on the record, for the artist network.

Instruments and voices are too many to name, so what does not count is named instead. The rules
come from Sleeve & Shelf, where they were tried on a collection of 1,200 records.
"""

import re
from functools import lru_cache

_WRITER = re.compile(r"writ|compos|lyric|music by|words|songwriter", re.IGNORECASE)
_LOOKED_BACK = re.compile(r"executive|reissue|re-issue|compilation", re.IGNORECASE)
# Who arranges the work of others: a "Product Manager" makes no more of the music than the hairdresser
_AROUND_IT = re.compile(r"manag|contractor|stylist|\bhair\b|make-?up", re.IGNORECASE)
_MAKES_THE_MUSIC = re.compile(r"conduct|music(al)? direct|arrang|produc", re.IGNORECASE)
_BEHIND_THE_RECORD = re.compile(
    r"design|photo|liner|master(ed|ing)|lacquer|engineer|\bart\b|artwork|layout|cover|\bmix|recorded"
    r"|cut by|\bplated|electroplat|pressed|copyright|phonographic|manufactur|distribut|management|coordinat|illustrat"
    r"|typograph|sleeve|graphic|transfer|a&r|compiled|booking|legal|notes|edited|editor|technician"
    r"|tape|programm|research|supervis|lettering|painting|text by|translated|concept|^other|film"
    r"|video|direct|published|licensed|marketed|crew|assistant|consultant|restor|sound|overdub"
    r"|tuner|tuned|lighting|interview|dedicat|thanks|presenter|announcer",
    re.IGNORECASE,
)
_PRODUCER = re.compile(r"produc", re.IGNORECASE)


def _parts(role: str) -> list:
    """The parts of a role, without the remarks between brackets, in which a comma can be too."""
    return [re.sub(r"\s*\[[^\]]*\]", "", part).strip() for part in re.split(r",\s*(?![^\[]*\])", role or "")]


# The same few thousand are on many records
@lru_cache(maxsize=10_000)
def on_the_record(role: str) -> tuple[str, ...]:
    """The parts of a role that put someone on the record.

    Remarks between brackets are left out: "Piano [Grand], Liner Notes" is "Piano". Who wrote a
    song is not on the record for it, or a much covered writer would tie everyone together.

    Args:
        role (str): The role as Discogs words it.

    Returns:
        tuple[str, ...]: The parts that count.
    """
    found = []
    for part in _parts(role):
        if not part or _WRITER.search(part) or _LOOKED_BACK.search(part) or _AROUND_IT.search(part):
            continue
        if _MAKES_THE_MUSIC.search(part) or not _BEHIND_THE_RECORD.search(part):
            found.append(part)
    return tuple(found)


# Who wrote what a track borrows from did not write the track
_BORROWED = re.compile(r"\[[^\]]*(sampl|interpol|miscredit)", re.IGNORECASE)


@lru_cache(maxsize=10_000)
def wrote(role: str) -> bool:
    """Whether someone wrote the music or the words. For the songs: it does not tie people together.

    Args:
        role (str): The role as Discogs words it.
    """
    return not _BORROWED.search(role or "") and any(_WRITER.search(part) for part in _parts(role))


def is_producer(role: str) -> bool:
    """Whether a role is that of a producer.

    Args:
        role (str): The role as Discogs words it, or a part of it.
    """
    return bool(_PRODUCER.search(role))


def plays(role: str) -> bool:
    """Whether someone plays or sings: on the record, and not only as its producer.

    Args:
        role (str): The role as Discogs words it.

    Returns:
        bool: True for a musician or singer.
    """
    return any(not _PRODUCER.search(part) for part in on_the_record(role))


# What makes the sound and the look of a record, and what to call it. The first that fits counts
_WORK = (
    ("Production", _PRODUCER),
    ("Lacquer cut", re.compile(r"lacquer|\bcut\b", re.IGNORECASE)),
    ("Mastering", re.compile(r"master(ed|ing)", re.IGNORECASE)),
    ("Mixing", re.compile(r"\bmix", re.IGNORECASE)),
    ("Recording", re.compile(r"engineer|record(ed|ing)", re.IGNORECASE)),
    ("Photography", re.compile(r"photo", re.IGNORECASE)),
    ("Design", re.compile(r"design|art direct|layout|cover|sleeve|typograph|graphic|lettering", re.IGNORECASE)),
    ("Artwork", re.compile(r"\bart\b|artwork|illustrat|painting|drawing", re.IGNORECASE)),
)
_NOT_THE_MAKER = re.compile(r"assist|manage|coordinat|supervis|notes|sound design|lighting", re.IGNORECASE)


@lru_cache(maxsize=10_000)
def made(role: str) -> tuple[str, ...]:
    """What someone did for the sound or the look of a record, besides playing on it.

    For the pages of a label, a record and a person: it does not tie people together.

    Args:
        role (str): The role as Discogs words it.

    Returns:
        tuple[str, ...]: Such as "Recording" or "Design", each once.
    """
    found = []
    for part in _parts(role):
        if _LOOKED_BACK.search(part) or _NOT_THE_MAKER.search(part):
            continue
        work = next((name for name, fits in _WORK if fits.search(part)), None)
        if work and work not in found:
            found.append(work)
    return tuple(found)


def work_order(works: list) -> int:
    """Where someone comes among the makers of a record, by the first thing they did: from producing to the artwork.

    Args:
        works (list): What they did, as `made` names it.
    """
    names = [name for name, _ in _WORK]
    return min((names.index(work) for work in works if work in names), default=len(names))
