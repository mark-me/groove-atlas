"""The Discogs API with a made-up collection: what the client library gets back per address."""

from urllib.parse import parse_qs, urlsplit

from discogs_client.exceptions import HTTPError

API = "https://api.discogs.com"

# id: name, members, groups, aliases, pages of releases
ARTISTS = {
    1: ("The Duo", [3, 4], [], [], 2),
    2: ("Other Band", [3], [], [], 1),
    3: ("Ann O'Neil", [], [1, 2], [7], 1),
    4: ("Bob", [], [1], [], 0),
    5: ("Solo", [], [], [], 1),
    7: ("Annie", [], [], [3], 1),
    194: ("Various", [], [], [], 1),
    355: ("Unknown Artist", [], [], [], 1),
    118760: ("No Artist", [], [], [], 1),
}
NO_ARTIST = 118760
# Named on a record, but "not found" when asked for, as at Discogs
WITHOUT_PAGE = (194, 355, NO_ARTIST)
# id: title, artists, genres, styles, credits
RELEASES = {
    11: ("First", [1], ["Rock"], ["Indie Rock"], [(3, "Guitar"), (4, "Artwork")]),
    12: ("Second", [2], ["Rock"], ["Indie Rock", "Punk"], [(2, "Written-By")]),
    13: ("Third", [3, 4], ["Jazz"], None, []),
    14: ("Fourth", [5], ["Electronic"], ["Ambient"], []),
    15: ("Fifth", [1], ["Rock"], ["Punk"], [(3, "Vocals")]),
    16: ("Sixth", [7], ["Rock"], ["Punk"], []),
    17: ("Hits", [194], ["Rock"], ["Punk"], []),
    18: ("Test Tones", [NO_ARTIST], ["Non-Music"], None, []),
}
UNKNOWN_RELEASE = 99
# What an artist released, by id, for a test that makes up its own
LISTS = {}
# The master of a release that is a pressing of the same album as another one, and when a release was added
MASTERS, ADDED = {}, {}
# The labels of a release, each an id, a name and a number, when they are not the usual one
LABELS = {}
# Who did something for a release and is no artist, each an id, a name and what it did
COMPANIES = {}
# The formats of a release, each a name, its fixed terms and its free text, when it is not the usual one
FORMATS = {}


def _by_solo(id_: int, title: str, kind: str = "master", role: str = "Main", has: int | None = None, artist: str = "Solo") -> dict:
    row = {"id": id_, "title": title, "type": kind, "artist": artist, "role": role, "year": 1990, "thumb": ""}
    return row if has is None else row | {"stats": {"community": {"in_collection": has, "in_wantlist": 1}}}


# Of artist 5, who has release 14 in the collection: a version of master 114. Release 12 is a version
# of master 112
DISCOGRAPHY = [
    _by_solo(114, "Fourth"),
    _by_solo(14, "Fourth again", "release"),
    _by_solo(201, "Little known", has=3),
    _by_solo(202, "Well known", has=5000),
    _by_solo(203, "One version", "release"),
    _by_solo(204, "Bootleg", role="UnofficialRelease"),
    _by_solo(205, "Someone else's", role="Appearance", artist="Someone else"),
    _by_solo(206, "Hits of the year", role="TrackAppearance", has=700, artist="Various"),
    _by_solo(112, "Second", role="TrackAppearance", has=20, artist="The Duo"),
    _by_solo(13, "Third", "release", role="Appearance", has=10, artist="The Duo"),
    _by_solo(202, "Well known", role="TrackAppearance", has=5000),
    _by_solo(207, "Made for another", role="Producer", has=9000, artist="Someone else"),
]


# What the tester wants: a page for each. `_want` makes one
WANTS = []


def _want(id_release: int, id_master: int = 0, title: str = "Wanted", artists: tuple = ("Someone Else (2)",)) -> dict:
    about = {"id": id_release, "title": title, "master_id": id_master, "year": 1999, "thumb": "", "artists": [{"id": 900, "name": name} for name in artists]}
    return {"id": id_release, "rating": 0, "basic_information": about}


def _artist_ref(id_artist: int, **fields) -> dict:
    name = ARTISTS[id_artist][0]
    return {"id": id_artist, "name": name, "resource_url": f"{API}/artists/{id_artist}", **fields}


def _artist(id_artist: int) -> dict:
    _, members, groups, aliases, _ = ARTISTS[id_artist]
    data = _artist_ref(id_artist, releases_url=f"{API}/artists/{id_artist}/releases")
    data |= {"uri": "https://www.discogs.com/artist", "profile": "A profile"}
    # As at Discogs: a part without anything in it is left out, and so is a missing thumbnail
    if members:
        data["members"] = [_artist_ref(i, active=True) for i in members]
    if groups:
        data["groups"] = [_artist_ref(i, active=False, thumbnail_url=f"thumb-{i}") for i in groups]
    if aliases:
        data["aliases"] = [_artist_ref(i) for i in aliases]
    if id_artist != 5:
        data["urls"] = ["https://example.org"]
        data["images"] = [
            {"type": kind, "uri": f"{kind}.jpg", "resource_url": "", "uri150": "", "width": 6, "height": 6}
            for kind in ("primary", "secondary")
        ]
    return data


def _release(id_release: int) -> dict:
    title, artists, genres, styles, credits = RELEASES[id_release]
    data = {
        "id": id_release,
        "title": title,
        "year": 1990,
        "uri": f"https://www.discogs.com/release/{id_release}",
        "artists": [_artist_ref(i, role="", join="") for i in artists],
        "extraartists": [_artist_ref(i, role=role) for i, role in credits],
        "genres": genres,
        "labels": [
            {"id": id_, "name": name, "catno": catno, "resource_url": ""} for id_, name, catno in LABELS.get(id_release, [(1, "Label", "none")])
        ],
        "companies": [
            {"id": id_, "name": name, "catno": "", "entity_type": "23", "entity_type_name": role, "resource_url": ""}
            for id_, name, role in COMPANIES.get(id_release, [])
        ],
        "formats": [
            # As at Discogs: without a text, the field is not there
            {"name": name, "qty": "1", "descriptions": terms} | ({"text": text} if text else {})
            for name, terms, text in FORMATS.get(id_release, [("Vinyl", ["LP"], None)])
        ],
        "tracklist": [
            {"position": "A1", "type_": "track", "title": "One", "duration": "", "extraartists": [_artist_ref(3, role="Bass")]},
            {"position": "A2", "type_": "track", "title": "Two", "duration": "3:10"},
        ],
        "community": {"have": 3, "want": 2, "rating": {"average": 4.5, "count": 2}},
    }
    if styles:
        data["styles"] = styles
    if id_release != 11:
        data |= {"master_id": MASTERS.get(id_release, 100 + id_release), "country": "Netherlands"}
        data["videos"] = [{"uri": "https://example.org/v", "title": "Video", "duration": 100, "description": "", "embed": True}]
    return data


def _album(id_master: int) -> dict:
    """What Discogs has of an album, whichever version: less than of a release."""
    return {
        "id": id_master,
        "title": f"Album {id_master}",
        "genres": ["Jazz", "Rock"],
        "styles": ["Fusion"],
        "tracklist": [
            {"position": "", "type_": "heading", "title": "Side one", "duration": ""},
            {"position": "A1", "type_": "track", "title": "Start", "duration": "4:05", "extraartists": [_artist_ref(3, role="Guitar")]},
        ],
        "images": [{"type": kind, "uri": f"{kind}-{id_master}.jpg"} for kind in ("secondary", "primary")],
        "videos": [{"uri": f"https://example.org/{id_master}", "title": "Start", "duration": 245, "description": "", "embed": True}],
    }


def _collection_item(id_release: int) -> dict:
    title = RELEASES[id_release][0] if id_release in RELEASES else "Gone"
    return {
        "id": id_release,
        "instance_id": 1000 + id_release,
        "date_added": ADDED.get(id_release, "2020-01-01T00:00:00-08:00"),
        "rating": 0,
        "folder_id": 1,
        "basic_information": {
            "id": id_release,
            "title": title,
            "year": 1990,
            "master_id": 0,
            "master_url": None,
            "resource_url": f"{API}/releases/{id_release}",
            "thumb": "thumb.jpg",
            "cover_image": "cover.jpg",
        },
    }


def respond(url: str, collection: list) -> dict:
    """What Discogs answers for an address.

    Args:
        url (str): The address.
        collection (list): The ids of the releases in the user's collection.

    Returns:
        dict: The answer.
    """
    path = urlsplit(url).path.strip("/").split("/")
    page = int(parse_qs(urlsplit(url).query).get("page", ["1"])[0])
    user = f"{API}/users/tester"
    match path:
        case ["oauth", "identity"]:
            return {"id": 1, "username": "tester", "resource_url": user}
        case ["users", "tester"]:
            return {"id": 1, "username": "tester", "name": "Tester", "num_collection": len(collection), "collection_folders_url": f"{user}/collection/folders", "wantlist_url": f"{user}/wants"}
        case ["users", "tester", "wants"]:
            return {"pagination": {"pages": max(len(WANTS), 1), "items": len(WANTS)}, "wants": WANTS[page - 1 : page]}
        case ["users", "tester", "collection", "value"]:
            return {"maximum": "€30.00", "median": "€20.00", "minimum": "€10.00"}
        case ["users", "tester", "collection", "folders"]:
            return {"folders": [{"id": 0, "name": "All", "count": len(collection), "resource_url": f"{user}/collection/folders/0"}]}
        case ["users", "tester", "collection", "folders", "0", "releases"]:
            return {"pagination": {"pages": 1, "items": len(collection)}, "releases": [_collection_item(i) for i in collection]}
        case ["releases", id_release] if int(id_release) in RELEASES:
            return _release(int(id_release))
        case ["masters", id_master]:
            return _album(int(id_master))
        case ["marketplace", "stats", id_release] if int(id_release) in RELEASES:
            currency = parse_qs(urlsplit(url).query).get("curr_abbr", ["EUR"])[0]
            if currency not in ("EUR", "GBP"):
                raise HTTPError("Invalid currency abbreviation.", 422)
            price = None if id_release == "11" else {"currency": currency, "value": 12.5}
            return {"lowest_price": price, "num_for_sale": 0 if price is None else 4, "blocked_from_sale": False}
        case ["artists", id_artist] if int(id_artist) in ARTISTS and int(id_artist) not in WITHOUT_PAGE:
            return _artist(int(id_artist))
        case ["artists", id_artist, "releases"] if int(id_artist) in ARTISTS:
            if int(id_artist) == 194:
                raise AssertionError("The releases of Various are never asked for")
            if int(id_artist) == 5:
                return {"pagination": {"pages": 1, "items": len(DISCOGRAPHY)}, "releases": DISCOGRAPHY}
            if (listed := LISTS.get(int(id_artist))) is not None:
                return {"pagination": {"pages": 1, "items": len(listed)}, "releases": listed}
            pages = ARTISTS[int(id_artist)][4]
            row = {"id": int(id_artist) * 100 + page, "title": "R", "type": "release", "artist": "A", "role": "Main", "year": 1990, "thumb": ""}
            return {"pagination": {"pages": pages, "items": pages}, "releases": [row] if pages else []}
    raise HTTPError("Not found.", 404)
