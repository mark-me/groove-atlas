"""Which instruments there are, in which section of the stage, and what else Discogs calls them."""

import re
from functools import lru_cache

from app_explorer.roles import on_the_record

# Per section its instruments, each with the other names it has. What is not here is no instrument: at Discogs there are over
# 300 roles for who is on a record, and "Performer" or "Orchestra" says nothing about the sound
SECTIONS = {
    "Voices": {
        "Vocals": ("Lead Vocals", "Voice", "Solo Vocal", "Soprano Vocals", "Mezzo-soprano Vocals", "Alto Vocals", "Tenor Vocals", "Baritone Vocals", "Bass Vocals"),
        "Backing Vocals": ("Harmony Vocals", "Chorus"),
        "Choir": (),
        "Rap": ("MC", "Toasting"),
        "Whistling": (),
        "Human Beatbox": (),
    },
    "Guitars": {
        "Guitar": (),
        "Electric Guitar": ("Lead Guitar", "Rhythm Guitar"),
        "Acoustic Guitar": (),
        "Classical Guitar": (),
        "Twelve-String Guitar": ("12-String Acoustic Guitar",),
        "Baritone Guitar": (),
        "Tenor Guitar": (),
        "Slide Guitar": (),
        "Steel Guitar": ("Lap Steel Guitar",),
        "Pedal Steel Guitar": (),
        "Resonator Guitar": ("Dobro",),
        "Banjo": ("Tenor Banjo", "5-String Banjo", "6-String Banjo"),
        "Mandolin": (),
        "Ukulele": (),
        "Bouzouki": (),
        "Charango": (),
        "Cittern": (),
        "Sitar": ("Electric Sitar",),
        "Oud": (),
        "Lute": (),
        "Kora": (),
        "Koto": (),
        "Autoharp": (),
        "Zither": (),
        "Dulcimer": ("Hammered Dulcimer",),
    },
    "Basses": {
        "Bass": (),
        "Bass Guitar": ("Electric Bass", "Fretless Bass", "6-String Bass", "12-String Bass"),
        "Double Bass": ("Acoustic Bass", "Contrabass", "Electric Upright Bass"),
    },
    "Strings": {
        "Violin": ("Fiddle", "Electric Violin", "Stroh Violin"),
        "Viola": ("Electric Viola",),
        "Cello": (),
        "Harp": (),
        "Hurdy Gurdy": (),
        "Saw": ("Musical Saw",),
    },
    "Keys": {
        "Piano": ("Grand Piano", "Upright Piano"),
        "Electric Piano": (),
        "Fender Rhodes": (),
        "Wurlitzer": (),
        "Organ": ("Electric Organ",),
        "Hammond Organ": (),
        "Harmonium": ("Pump Organ", "Reed Organ"),
        "Keyboards": (),
        "Harpsichord": ("Electric Harpsichord",),
        "Clavichord": (),
        "Celesta": (),
        "Clavinet": (),
        "Accordion": ("Concertina", "Bandoneon", "Melodeon"),
        "Toy Piano": (),
    },
    "Woodwinds": {
        "Flute": ("Alto Flute", "Bass Flute"),
        "Piccolo Flute": (),
        "Recorder": (),
        "Clarinet": (),
        "Bass Clarinet": (),
        "Oboe": (),
        "English Horn": ("Cor Anglais",),
        "Bassoon": (),
        "Saxophone": (),
        "Soprano Saxophone": (),
        "Alto Saxophone": (),
        "Tenor Saxophone": (),
        "Baritone Saxophone": (),
        "Bass Saxophone": (),
        "Harmonica": ("Blues Harp", "Bass Harmonica"),
        "Melodica": (),
        "Whistle": ("Tin Whistle",),
        "Bagpipes": ("Uilleann Pipes",),
        "Panpipes": (),
    },
    "Brass": {
        "Trumpet": (),
        "Flugelhorn": (),
        "Cornet": (),
        "Trombone": ("Valve Trombone", "Tenor Trombone"),
        "Bass Trombone": (),
        "French Horn": ("Horn",),
        "Alto Horn": (),
        "Baritone Horn": (),
        "Euphonium": (),
        "Tuba": (),
    },
    "Drums and percussion": {
        "Drums": (),
        "Percussion": (),
        "Congas": (),
        "Bongos": (),
        "Timbales": (),
        "Timpani": (),
        "Tabla": (),
        "Steel Drums": (),
        "Vibraphone": (),
        "Marimba": (),
        "Xylophone": (),
        "Glockenspiel": (),
        "Kalimba": ("Mbira",),
        "Bells": ("Tubular Bells", "Chimes"),
        "Tambourine": (),
        "Shaker": (),
        "Maracas": (),
        "Claves": (),
        "Cowbell": (),
        "Triangle": (),
        "Castanets": (),
        "Gong": (),
        "Washboard": (),
        "Handclaps": ("Finger Snaps",),
    },
    "Electric and strange": {
        "Synthesizer": ("Synth", "Synth Bass", "Guitar Synthesizer"),
        "Moog": (),
        "Mellotron": (),
        "Chamberlin": (),
        "Theremin": (),
        "Ondes Martenot": (),
        "Omnichord": (),
        "Stylophone": (),
        "Vocoder": (),
        "Sampler": ("Samples",),
        "Drum Machine": ("Beats",),
        "Electronics": (),
        "Loops": (),
        "Turntables": ("Scratches",),
        "Jew's Harp": (),
    },
}

# What is said of a voice. Of any other it is that they sing
VOICES = {"Backing Vocals": "sings backing vocals", "Rap": "raps", "Whistling": "whistles", "Human Beatbox": "does the beatbox"}
# Instruments that begin with a name keep its capital
_NAMES = re.compile(r"Hammond|Fender Rhodes|Wurlitzer|Moog|Ondes Martenot|Jew's|French|English")
# What a remark between brackets makes of an instrument: only what has a sound of its own, or is another one
_REMARKS = (
    ("Organ", re.compile(r"hammond|\bb-?3\b", re.IGNORECASE), "Hammond Organ"),
    ("Electric Piano", re.compile(r"rhodes", re.IGNORECASE), "Fender Rhodes"),
    ("Electric Piano", re.compile(r"wurlitzer", re.IGNORECASE), "Wurlitzer"),
    ("Piano", re.compile(r"rhodes", re.IGNORECASE), "Fender Rhodes"),
    ("Piano", re.compile(r"wurlitzer", re.IGNORECASE), "Wurlitzer"),
    ("Synthesizer", re.compile(r"moog", re.IGNORECASE), "Moog"),
    ("Bass", re.compile(r"upright|double|acoustic|stand-?\s?up", re.IGNORECASE), "Double Bass"),
    ("Bass", re.compile(r"electric", re.IGNORECASE), "Bass Guitar"),
    ("Percussion", re.compile(r"vibraphone", re.IGNORECASE), "Vibraphone"),
)
_NAME_OF = {
    other.casefold(): name for instruments in SECTIONS.values() for name, others in instruments.items() for other in (name, *others)
}


def key_of(name: str) -> str:
    """What an instrument is called in an address, such as "jews-harp"."""
    return name.lower().replace("'", "").replace(" ", "-")


BY_KEY = {key_of(name): name for instruments in SECTIONS.values() for name in instruments}
SECTION_OF = {name: section for section, instruments in SECTIONS.items() for name in instruments}


# The same few thousand are on many records
@lru_cache(maxsize=10_000)
def parts_played(role: str) -> tuple[tuple[str, str | None], ...]:
    """The parts of a role that put someone on the record, each with the instrument it is.

    Args:
        role (str): The role as Discogs words it.

    Returns:
        tuple[tuple[str, str | None], ...]: The part without its remark, as `on_the_record` gives it, and the name of the
            instrument: None for what is not on the list, such as "Performer".
    """
    found = []
    # A comma can be in a remark too
    for whole in re.split(r",\s*(?![^\[]*\])", role or ""):
        remark = " ".join(re.findall(r"\[([^\]]*)\]", whole))
        for part in on_the_record(whole):
            name = _NAME_OF.get(part.casefold())
            found.append((part, next((other for of, fits, other in _REMARKS if of == name and fits.search(remark)), name)))
    return tuple(found)


def played(role: str) -> set:
    """The instruments in a role, by their names here."""
    return {name for _, name in parts_played(role) if name}


def in_a_sentence(name: str) -> str:
    """An instrument in small letters, besides the names in it: "tenor saxophone", "Hammond organ"."""
    kept = _NAMES.match(name)
    return name.lower() if not kept else kept[0] + name[kept.end():].lower()
