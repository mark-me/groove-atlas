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
    Part("Home", "house", (Tab("Home", "home"),)),
    Part(
        "Collection",
        "record-vinyl",
        (
            Tab("Artists", "artists", ("artists_all", "artist")),
            Tab("Records", "collection_items", ("collection_items_all", "collection_item")),
            Tab("Years", "figures"),
            Tab("Value", "figures_value"),
            Tab("Rare and wanted", "figures_rare"),
        ),
    ),
    Part("Discover", "compass", (Tab("Discover", "discover", ("album",)),)),
    Part(
        "Connections",
        "circle-nodes",
        (
            Tab("Network", "connections"),
            Tab("People", "people", ("person",)),
            Tab("Scenes", "scenes", ("scene",)),
            Tab("Styles", "styles"),
            Tab("Places", "places"),
        ),
    ),
)

# The pages of the collection: all that are in the menu, or below something in it
PAGES = frozenset(name for part in PARTS for tab in part.tabs for name in (tab.endpoint, *tab.pages))

# Where the user guide describes each screen: its page there, and the heading
GUIDE = {
    "home": "home/",
    "artists": "collection/#artists",
    "artists_all": "collection/#artists",
    "artist": "collection/#artists-page",
    "collection_items": "collection/#collection-items",
    "collection_items_all": "collection/#collection-items",
    "collection_item": "collection/#record",
    "discover": "discover/",
    "album": "discover/#album",
    "connections": "connections/#connections",
    "people": "connections/#people",
    "person": "connections/#person",
    "scenes": "connections/#scenes",
    "scene": "connections/#scenes",
    "styles": "connections/#styles",
    "places": "connections/#places",
    "figures": "figures/#years",
    "figures_value": "figures/#value",
    "figures_rare": "figures/#rare",
    # A tab of the settings page
    "settings.loading": "settings/#loading",
    "settings.discogs": "settings/#discogs",
    "settings.password": "settings/#password",
}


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
