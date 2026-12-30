"""Which credits of Discogs put someone on the record, for the artist network.

Instruments and voices are too many to name, so what does not count is named instead. The rules
come from Sleeve & Shelf, where they were tried on a collection of 1,200 records.
"""

import re
from functools import lru_cache

_WRITER = re.compile(r"writ|compos|lyric|music by|words|songwriter", re.IGNORECASE)
_LOOKED_BACK = re.compile(r"executive|reissue|re-issue|compilation", re.IGNORECASE)
_MAKES_THE_MUSIC = re.compile(r"conduct|music(al)? direct|arrang|produc", re.IGNORECASE)
_BEHIND_THE_RECORD = re.compile(
    r"design|photo|liner|master(ed|ing)|lacquer|engineer|\bart\b|artwork|layout|cover|\bmix|recorded"
    r"|cut by|pressed|copyright|phonographic|manufactur|distribut|management|coordinat|illustrat"
    r"|typograph|sleeve|graphic|transfer|a&r|compiled|booking|legal|notes|edited|editor|technician"
    r"|tape|programm|research|supervis|lettering|painting|text by|translated|concept|^other|film"
    r"|video|direct|published|licensed|marketed|crew|assistant|consultant|restor|sound|overdub"
    r"|tuner|tuned|lighting|interview|dedicat|thanks|presenter|announcer",
    re.IGNORECASE,
)
_PRODUCER = re.compile(r"produc", re.IGNORECASE)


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
    for part in re.split(r",\s*(?![^\[]*\])", role or ""):
        part = re.sub(r"\s*\[[^\]]*\]", "", part).strip()
        if not part or _WRITER.search(part) or _LOOKED_BACK.search(part):
            continue
        if _MAKES_THE_MUSIC.search(part) or not _BEHIND_THE_RECORD.search(part):
            found.append(part)
    return tuple(found)


def plays(role: str) -> bool:
    """Whether someone plays or sings: on the record, and not only as its producer.

    Args:
        role (str): The role as Discogs words it.

    Returns:
        bool: True for a musician or singer.
    """
    return any(not _PRODUCER.search(part) for part in on_the_record(role))
