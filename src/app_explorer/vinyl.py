"""What the formats of Discogs say of a pressing: its colour, how heavy it is, and what else is special."""

import re

# The colours to draw, by the word of Discogs. Only these get into the style of a page
CLEAR = "#dfe9ea"
COLOURS = {
    "red": "#c8202c", "blue": "#2459b8", "green": "#2f8f4a", "yellow": "#f2cf2e", "orange": "#ee7a22", "purple": "#6b3a9a",
    "violet": "#7d4bb0", "pink": "#ee8fb4", "white": "#f3f1ea", "clear": CLEAR, "transparent": CLEAR, "crystal": CLEAR,
    "gold": "#c9a227", "silver": "#bfc4c8", "grey": "#8d9296", "gray": "#8d9296", "brown": "#7a4b2a", "cream": "#efe3c2",
    "turquoise": "#38b6b0", "black": "#101010", "bone": "#e8dfcb", "amber": "#e09a1f", "magenta": "#c4308a", "lime": "#a4d13a",
    "lavender": "#b7a0dc", "teal": "#1f8a8a", "burgundy": "#6d1a2c", "maroon": "#6d1a2c", "aqua": "#5cc9d6", "peach": "#f5b895",
    "copper": "#b06a3b", "bronze": "#9a6a35", "coral": "#f0745a", "ruby": "#a5152a", "smoke": "#6f7376", "smokey": "#6f7376",
    "smoky": "#6f7376", "beige": "#dccba4", "tan": "#c9a77a", "navy": "#1f2f5c", "olive": "#76782f", "rose": "#e58a9a",
    "cyan": "#35b9d6", "oxblood": "#5c1420", "mint": "#a7dcc0", "lilac": "#c0a4d8", "sand": "#dcc79a", "indigo": "#3d3b8e",
    "emerald": "#1f8f5f",
}  # fmt: skip
_COLOUR = re.compile(rf"\b({'|'.join(COLOURS)})\b", re.IGNORECASE)
# Two in a row are one colour, of which the first says the most: "Olive Green"
_ONE_COLOUR = re.compile(rf"\b({'|'.join(name for name in COLOURS if COLOURS[name] != CLEAR)})[ -](?:{'|'.join(COLOURS)})\b", re.IGNORECASE)
_SEE_THROUGH = re.compile(r"trans(?:parent|lucent)|clear", re.IGNORECASE)
_MIXED = re.compile(r"marb|swirl|galaxy|mix|splatter|speckle", re.IGNORECASE)
_HALVES = re.compile(r"split|half", re.IGNORECASE)
# What a colour can be of besides the vinyl
_NOT_THE_VINYL = re.compile(r"label|sleeve|cover|inner|sticker|tray|case|box|lettering|text|print|logo|insert|poster|book", re.IGNORECASE)
_PARTS = re.compile(r"[,;]| - ")
_WEIGHT = re.compile(r"\b(1[4-9]0|2[0-2]0)[ -]*g(?:r|rm|rms|ram|rams)?\b\.?", re.IGNORECASE)

# The formats that are pressed and can have a colour
PRESSED = ("Vinyl", "Flexi-disc", "Lathe Cut", "Shellac")
COLOURED = "coloured"
# The kinds of special pressings by their name in the address, each with its name and the terms of Discogs
KINDS = {
    COLOURED: ("Coloured vinyl", ()),
    "picture-disc": ("Picture disc", ("Picture Disc",)),
    "numbered": ("Numbered", ("Numbered",)),
    "limited": ("Limited edition", ("Limited Edition",)),
    "record-store-day": ("Record Store Day", ("Record Store Day",)),
    "mono": ("Mono", ("Mono",)),
    "etched": ("Etched or one-sided", ("Etched", "Single Sided")),
    "mistake": ("A mistake", ("Misprint", "Mispress")),
    "promo": ("Promo", ("Promo",)),
}
# How a sentence says it, in its order
_IN_WORDS = {
    "Picture Disc": "a picture disc", "Numbered": "numbered", "Limited Edition": "a limited edition", "Record Store Day": "made for Record Store Day",
    "Promo": "a promo", "Misprint": "a misprint", "Mispress": "a mispress", "Single Sided": "with music on one side only", "Etched": "etched",
    "Mono": "in mono",
}  # fmt: skip


def pressing(formats: list) -> dict:
    """What is special about a pressing.

    Args:
        formats (list): Its formats, each a `name`, the `terms` in one text, and what else Discogs says `about` it. The
            last two can be None.

    Returns:
        dict: The `terms`, the `kinds` of `KINDS` it is, whether it `is_vinyl`, its `colour` in the words of Discogs or None,
            how to draw that (`drawn`), None for black, its `weight` in grams or None, and the `others`: what else the text says.
    """
    terms, colours, others, first, weight = set(), [], [], None, None
    for one in formats:
        terms.update(term for term in (one["terms"] or "").split(", ") if term)
        for part in filter(None, (part.strip() for part in _PARTS.split(one["about"] or ""))):
            found = _colours(part) if one["name"] in PRESSED else []
            heavy = _WEIGHT.search(part)
            if heavy:
                weight = weight or int(heavy[1])
            # How heavy it is stands by itself: "180grm blue vinyl"
            rest = _WEIGHT.sub("", part).strip()
            if found:
                # In a set with a disc of each colour the first is the one that is drawn
                first = first or (found, part)
                colours.append(rest)
            elif rest:
                others.append(rest)
    kinds = [key for key, (_, named) in KINDS.items() if terms.intersection(named) or (key == COLOURED and first)]
    return {
        "terms": terms,
        "kinds": kinds,
        "is_vinyl": any(one["name"] in PRESSED for one in formats),
        "colour": ", ".join(dict.fromkeys(colours)) or None,
        "drawn": _drawn(*first) if first else None,
        "weight": weight,
        "others": ", ".join(dict.fromkeys(others)) or None,
    }


def in_words(found: dict) -> str | None:
    """What is special in a sentence, None when nothing is.

    Args:
        found (dict): What `pressing` gives.
    """
    parts = [words for term, words in _IN_WORDS.items() if term in found["terms"]]
    if COLOURED in found["kinds"]:
        parts.append("on coloured vinyl")
    if not parts:
        return None
    return f"This one is {' and '.join(part for part in (', '.join(parts[:-1]), parts[-1]) if part)}."


def _colours(part: str) -> list:
    """The colours of the vinyl in a part of the text, by their names in `COLOURS`. Black by itself is none."""
    if _NOT_THE_VINYL.search(part):
        return []
    names = [name.lower() for name in _COLOUR.findall(_ONE_COLOUR.sub(r"\1", part))]
    # "Clear Green" is green, and see-through
    names = [name for name in names if COLOURS[name] != CLEAR] or names[:1]
    return [] if set(names) <= {"black"} else list(dict.fromkeys(names))


def _drawn(names: list, part: str) -> str:
    """The background of a record in these colours, as CSS."""
    found = [COLOURS[name] for name in names[:3]]
    if len(found) == 1 and _MIXED.search(part):
        found.append(COLOURS["grey" if found[0] == COLOURS["white"] else "white"])
    # What is behind it shines through
    found = [colour + ("b8" if _SEE_THROUGH.search(part) else "") for colour in found]
    if len(found) == 1:
        return f"linear-gradient({found[0]}, {found[0]})"
    if _HALVES.search(part):
        # One above the other, as only the right side comes out of the cover
        return f"linear-gradient(180deg, {found[0]} 50%, {found[1]} 50%)"
    # Around the middle, and back to where it began
    around = [found[0] if i % 2 == 0 else found[1 + i // 2 % (len(found) - 1)] for i in range(8)]
    return f"conic-gradient(from 20deg, {', '.join([*around, around[0]])})"
