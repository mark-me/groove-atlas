"""The menu: its parts, their tabs, which page belongs where, and where the guide describes it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tab:
    """A page at the top of a part, next to the others of that part.

    Attributes:
        label (str): What the tab is called.
        endpoint (str): The page it opens.
        pages (tuple[str, ...]): The other pages that belong to it.
    """

    label: str
    endpoint: str
    pages: tuple[str, ...] = ()


@dataclass(frozen=True)
class Part:
    """A part of the menu, for one question.

    Attributes:
        label (str): What the menu calls it.
        icon (str): Its icon of Font Awesome.
        tabs (tuple[Tab, ...]): Its pages, at most five. The menu opens the first; one alone is not shown as a tab.
    """

    label: str
    icon: str
    tabs: tuple[Tab, ...]


PARTS = (
    Part("Home", "house", (Tab("Home", "home"), Tab("Galaxies", "galaxies"), Tab("Explorer", "explorer.page"))),
    Part(
        "Collection",
        "record-vinyl",
        (
            Tab("Artists", "artists", ("artists_all", "artist")),
            Tab("Records", "collection_items", ("collection_items_all", "collection_item", "label")),
            Tab("Years", "figures", ("year_in_records",)),
            Tab("Value", "figures_value"),
            Tab("Rare and wanted", "figures_rare"),
        ),
    ),
    Part(
        "Play",
        "play",
        (
            Tab("An evening", "evening", ("sets.every", "sets.one", "sets.turntable")),
            Tab("How long?", "how_long"),
            Tab("Songs", "songs", ("song",)),
            Tab("A trip through time", "trip_through_time"),
            Tab("Guess the record", "guess_the_record"),
        ),
    ),
    Part("Discover", "compass", (Tab("What you miss", "discover", ("album",)), Tab("Where next?", "where_next"), Tab("In the shop", "in_the_shop"))),
    Part(
        "Connections",
        "circle-nodes",
        (
            Tab("Network", "connections"),
            Tab("People", "people", ("person", "instruments", "instrument", "duos")),
            Tab("Scenes", "scenes", ("scene", "families", "family")),
            Tab("Styles", "styles"),
            Tab("Places", "places", ("studio", "plant")),
        ),
    ),
)

# The pages of the collection: all that are in the menu, or below something in it
PAGES = frozenset(name for part in PARTS for tab in part.tabs for name in (tab.endpoint, *tab.pages))

# Where the user guide describes each screen: its page there, and the heading
GUIDE = {
    "home": "home/",
    "galaxies": "galaxies/",
    "artists": "collection/#artists",
    "artists_all": "collection/#artists",
    "artist": "collection/#artists-page",
    "collection_items": "collection/#collection-items",
    "collection_items_all": "collection/#collection-items",
    "collection_item": "collection/#record",
    "label": "collection/#label",
    "discover": "discover/",
    "album": "discover/#album",
    "evening": "play/#evening",
    "sets.every": "play/#sets",
    "sets.one": "play/#sets",
    "sets.turntable": "play/#sets",
    "how_long": "play/#how-long",
    "where_next": "discover/#next",
    "in_the_shop": "discover/#shop",
    "guess_the_record": "play/#guess",
    "songs": "play/#songs",
    "song": "play/#song",
    "connections": "connections/#connections",
    "people": "connections/#people",
    "person": "connections/#person",
    "instruments": "connections/#instruments",
    "instrument": "connections/#instrument",
    "duos": "connections/#duos",
    "scenes": "connections/#scenes",
    "scene": "connections/#scenes",
    "families": "connections/#families",
    "family": "connections/#families",
    "styles": "connections/#styles",
    "places": "connections/#places",
    "studio": "connections/#studio",
    "plant": "connections/#plant",
    "figures": "figures/#years",
    "year_in_records": "figures/#year-in-records",
    "trip_through_time": "play/#trip",
    "figures_value": "figures/#value",
    "figures_rare": "figures/#rare",
    "about.page": "exploring/#about",
    # A place that fills the screen, outside the menu
    "explorer.page": "explorer/",
    "explorer.place": "explorer/#star",
    # A tab of the settings page
    "settings.loading": "settings/#loading",
    "settings.discogs": "settings/#discogs",
    "settings.password": "settings/#password",
}

# What a ? on a page explains: the name of the part, and the heading or the point of the guide that is
# about it. The panel shows that text and no more, so it is 150 words at most
HELP = {
    "galaxies": ("The galaxies", "galaxies/#galaxies"),
    "galaxy": ("In a galaxy", "galaxies/#galaxy"),
    "open-stars": ("What you miss", "galaxies/#open-stars"),
    "growth": ("Through the years", "galaxies/#growth"),
    "just-in": ("Just in", "home/#just-in"),
    "did-you-know": ("Did you know?", "home/#did-you-know"),
    "forgotten": ("When did you last play this one?", "home/#forgotten"),
    "tuner": ("The tuner", "collection/#tuner"),
    "work": ("Everything they made", "collection/#work"),
    "around": ("Around the artist", "collection/#around"),
    "who-played": ("Who played when", "collection/#who-played"),
    "appears-on": ("Also appears on", "collection/#also-appears-on"),
    "who-plays": ("Who plays on it", "collection/#who-plays"),
    "record-makers": ("Who made its sound and its look", "collection/#record-makers"),
    "keep-playing": ("Keep playing", "collection/#keep-playing"),
    "close": ("Close to it", "collection/#close"),
    "alike": ("Sounds like it", "collection/#alike"),
    "makers": ("Who made its sound and its look", "collection/#label-makers"),
    "label-origins": ("Where its artists come from", "collection/#label-origins"),
    "label-missing": ("What you miss of a label", "collection/#label-missing"),
    "near": ("Labels near it", "collection/#label-near"),
    "music": ("When your music is from", "figures/#music-from"),
    "pressed": ("The music or your pressings", "figures/#pressed"),
    "birthdays": ("Birthdays", "figures/#birthdays"),
    "trip": ("A trip through time", "play/#trip"),
    "reissues": ("From the time itself, or later?", "figures/#reissues"),
    "added": ("When you added them", "figures/#added"),
    "worth": ("What is it worth?", "figures/#worth"),
    "changed": ("What changed it?", "figures/#changed"),
    "purchases": ("Do your purchases gain or lose?", "figures/#purchases"),
    "desk": ("Where does it come from?", "figures/#desk"),
    "rare": ("Rare and wanted", "figures/#rare"),
    "special": ("Special pressings", "figures/#special"),
    "your-pressing": ("Your pressing", "collection/#your-pressing"),
    "today": ("Worth finding", "discover/#today"),
    "nearly": ("Nearly complete", "discover/#nearly"),
    "radar": ("The radar", "discover/#radar"),
    "second": ("One record, one chance", "discover/#second"),
    "spots": ("White spots", "discover/#spots"),
    "evening": ("An evening of records", "play/#evening"),
    "how-long": ("How long do you have?", "play/#how-long"),
    "sets": ("Your sets", "play/#sets"),
    "set-says": ("What a set says", "play/#set-says"),
    "have-it": ("Do I have it?", "discover/#have-it"),
    "to-look-for": ("To look for", "discover/#to-look-for"),
    "song": ("The page of a song", "play/#song"),
    "rings": ("What the rings mean", "connections/#rings"),
    "guess": ("Guess the record", "play/#guess"),
    "way": ("Find the way", "connections/#way"),
    "tape": ("The tape", "connections/#tape"),
    "instruments": ("Who plays what", "connections/#instruments"),
    "duos": ("Duos", "connections/#duos"),
    "made": ("Behind the sound and the look", "connections/#made"),
    "career": ("Through the galaxies", "connections/#career"),
    "scene": ("What makes a scene", "connections/#scene"),
    "family": ("What makes a family", "connections/#family"),
    "styles": ("The map of styles", "connections/#styles"),
    "places": ("Where your music comes from", "connections/#places"),
    "studios": ("Made in the same room", "connections/#studios"),
    "plants": ("The pressing plants", "connections/#plants"),
}


def help_about(part: str) -> dict:
    """Gives what a ? on a page needs.

    Args:
        part (str): The part of the page, of `HELP`.

    Returns:
        dict: The `name` of the part, and the `address` of its text in the guide.
    """
    name, address = HELP[part]
    return {"name": name, "address": "/help/user/" + address}


def guide(endpoint: str | None) -> str:
    """Gives the address of the help about a screen.

    Args:
        endpoint (str | None): The screen, None for an address that is not there.

    Returns:
        str: The address, that of the start of the guide for a screen without a part of its own.
    """
    return "/help/user/" + GUIDE.get(endpoint, "")


def place(endpoint: str | None) -> tuple[Part | None, Tab | None]:
    """Finds where in the menu a page belongs.

    Args:
        endpoint (str | None): The page, None for an address that is not there.

    Returns:
        tuple[Part | None, Tab | None]: Its part and tab, both None for a page outside the parts.
    """
    for part in PARTS:
        for tab in part.tabs:
            if endpoint == tab.endpoint or endpoint in tab.pages:
                return part, tab
    return None, None
