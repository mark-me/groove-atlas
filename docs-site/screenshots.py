"""Makes the screenshots in the user guide, from the app with a real collection and with a made-up one.

Run it from the repository after a change to a screen, and before each release:

    uv run --group screenshots playwright install chromium   # once
    uv run --group screenshots python docs-site/screenshots.py
    uv run --group screenshots python docs-site/screenshots.py --collection <collection.db>

The first makes the screens with prices and settings, from a collection that it loads from a Discogs of
its own. The second makes the screens in OWN, from a copy of a real collection. Each is opened in a
browser without a window, and saved in docs/images/screens/. A screen that does not open or logs an
error stops it, and so do screenshots that are larger than MAX_TOTAL together. `--only <name>` makes
one of them.

In the made-up collection the pictures are drawn here. The covers and faces of a real one come from
Discogs, which gives them for personal use: the browser only gets them blurred, so they cannot be
recognised. It needs no Redis or account, and only reads the collection. The pages get Bootstrap from
the internet, as they always do.
"""

import argparse
import datetime
import hashlib
import html
import io
import logging
import math
import os
import re
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "docs" / "images" / "screens"
MAX_TOTAL = 5 * 1024 * 1024 // 2
WIDTH, HEIGHT = 1280, 800
API = "https://api.discogs.com"
PICTURES = "https://pictures.example"

# name: (address, the part of the page, or None for what fits in the window)
SCREENS = {
    "universe": ("/galaxies", None),
    "galaxy": ("/galaxies?album=1005", "#universe"),
    "open-stars": ("/galaxies?missed=release-70000", "#universe"),
    "growth": ("/galaxies?until=2021", "#universe"),
    "just-in": ("/", "#just-in"),
    "did-you-know": ("/", "#did-you-know"),
    "forgotten": ("/", "#forgotten"),
    "search": ("/people", None),
    "artists": ("/artists?genre=Rock", None),
    "records": ("/collection_items?genre=Rock&style=Folk+Rock", None),
    "artist": ("/artist/1", None),
    "around": ("/artist/1#around", "#around"),
    "work": ("/artist/1", "#work"),
    # Not the one of today, which would be another each time
    "discover": ("/discover?worth=release-10000", "#today"),
    "radar": ("/discover", "#radar"),
    "stack": ("/discover", "#radar"),
    "next": ("/where_next", None),
    "evening": ("/evening", ".evening"),
    "set": ("/set/1", None),
    "explorer": ("/explore/artist/1", None),
    # After the explorer, as it makes a journey first
    "brought": ("/explore/", None),
    "how-long": ("/how_long", ".how-long"),
    "guess": ("/guess?game=5", ".guess"),
    "shop": ("/in_the_shop?q=lanterns", None),
    "song": ("/songs", None),
    "album": ("/album/release/10000", None),
    "record": ("/collection_item/1001", None),
    "close": ("/collection_item/1001", "#close"),
    "label": ("/label/1", None),
    "connections": ("/connections", None),
    "way": ("/connections?artist=13&to=12", "#network .net-sky"),
    "people": ("/people", None),
    "instruments": ("/instruments", None),
    "instrument": ("/instrument/guitar", None),
    "duos": ("/duos", None),
    "person": ("/person/42", None),
    "career": ("/person/42", "#career"),
    "scenes": ("/scenes", None),
    "family": ("/family/2", None),
    "styles": ("/styles?style=Folk+Rock", None),
    "places": ("/places?place=Q2&pressed=1", None),
    "studios": ("/places", "#studios"),
    "plants": ("/places", "#plants"),
    "special": ("/figures/rare", "#special"),
    "figures": ("/figures", "#music .figures-sky"),
    "reissues": ("/figures", "#reissues .figures-sky"),
    "year": ("/figures/year/2026", "#came-in"),
    "trip": ("/trip?year=1973", None),
    "value": ("/figures/value", "#value .figures-sky"),
    "changed": ("/figures/value", "#changed .figures-sky"),
    "balloons": ("/figures/value", "#purchases .figures-sky"),
    "desk": ("/figures/value", "#desk .figures-sky"),
    "wanted": ("/figures/rare", "#wanted .figures-sky"),
    "load": ("/config", "#load-card"),
    "settings": ("/config", None),
    "about": ("/about", None),
}

# What to choose on a screen first
CHOSEN = {"stack": "#look-through", "search": ".search-open"}
# And what to type then
TYPED = {"search": "night"}

# The screens that show a real collection when there is one, and where they are in it. Not those with
# what it is worth, nor the settings
OWN = {
    "universe": "/galaxies", "galaxy": "/galaxies?album=1993722", "growth": "/galaxies?until=2021", "just-in": "/", "did-you-know": "/", "forgotten": "/", "search": "/people",
    "artists": "/artists?genre=Rock",
    "records": "/collection_items?genre=Rock&style=Folk+Rock", "artist": "/artist/36665", "around": "/artist/36665#around",
    "work": "/artist/36665", "discover": "/discover", "radar": "/discover", "stack": "/discover", "next": "/where_next",
    "evening": "/evening?from_q=Miles+Davis&to_q=Portishead", "set": "/set/1", "explorer": "/explore/artist/36665", "brought": "/explore/", "how-long": "/how_long?time=45", "guess": "/guess?game=5", "shop": "/in_the_shop?q=Tom+Waits", "song": "/song/my-funny-valentine", "record": "/collection_item/380464", "close": "/collection_item/380464", "label": "/label/281", "connections": "/connections?artist=36665",
    "way": "/connections?q=PJ+Harvey&to_q=Johnny+Cash", "people": "/people", "instruments": "/instruments",
    "instrument": "/instrument/vibraphone", "duos": "/duos", "person": "/person/20661",
    "career": "/person/20661", "scenes": "/scenes", "family": "/family/231577", "styles": "/styles?style=Hard+Bop",
    "places": "/places?place=Q1297&pressed=1", "studios": "/places", "plants": "/places", "figures": "/figures",
    "reissues": "/figures", "year": "/figures/year/2026", "trip": "/trip?year=1973",
}
# The records of the set, each with its first track, in the made-up collection and in the real one
IN_SET = 1001, 1002, 1003, 1004, 1005
OWN_IN_SET = 2506823, 18097726, 22635017, 2079432, 13602821
# Where the journey leaves from, and after how many flights the screen with what it brought is made
FROM, FLIGHTS = "/explore/artist/36665?kind=start", 6
OWN_CHOSEN = {"stack": "#look-through", "search": ".search-open"}
# A part that is as long as the work of an artist shows its beginning only
CUT_OFF = {"work": HEIGHT, "studios": 478}
# Where the covers and faces of a real collection come from. Discogs gives them for personal use, so of each
# only this many patches of colour are left on a side: enough to see that it is a cover, too few to know which
DISCOGS_PICTURES = "https://i.discogs.com"
PATCHES = 6

# id: name, members. A person's groups follow from these
GROUPS = {
    1: ("The Paper Lanterns", [31, 32, 33, 34, 35, 46]),
    2: ("Copper Sky", [31, 36]),
    3: ("Night Ferry", [32, 37, 38]),
    4: ("Velvet Harbour", [33, 39]),
    5: ("Glass Orchard", [40, 41, 34]),
    6: ("Low Tide Quartet", [42, 43]),
    7: ("Static Bloom", [38, 44]),
    8: ("The Salt Roads", [45]),
    9: ("Marble Arcade", []),
    10: ("Moth & Ember", [41]),
    11: ("Sundial Club", []),
    12: ("Northern Relay", [44]),
    13: ("Harbour Lights Orchestra", []),
}
PEOPLE = {
    31: "Ida Marlowe", 32: "Jonas Fieldhouse", 33: "Mara Lindqvale", 34: "Oskar Pennrose", 35: "Ruth Caldermoor",
    36: "Eli Stroomdal", 37: "Nina Quillfeather", 38: "Theo Harrowgate", 39: "June Albrook", 40: "Sam Oakhollow",
    41: "Vera Tidewell", 42: "Milo Brackwater", 43: "Hanna Winterbourne", 44: "Pim Larkspur", 45: "Dora Eastmere",
    46: "Lars Dunemark",  # A member who is on no record, so only Discogs has a page
}
NAMES = {id_: name for id_, (name, _) in GROUPS.items()} | PEOPLE
ROLES = ("Drums", "Bass", "Guitar", "Piano", "Producer", "Backing Vocals", "Saxophone", "Violin")

# id: title, artist, year, genres, styles, who plays on it besides the members
ROCK, FOLK, JAZZ, ELECTRONIC = ["Rock"], ["Folk, World, & Country"], ["Jazz"], ["Electronic"]
RECORDS = {
    1001: ("Letters to the Lighthouse", 1, 1974, ROCK, ["Folk Rock", "Psychedelic Rock"], [36, 42, 45, 39]),
    1002: ("Paper Moons", 1, 1976, ROCK, ["Folk Rock", "Art Rock"], [42, 40]),
    1003: ("The Long Field", 1, 1979, ROCK, ["Art Rock", "Prog Rock"], [37, 45]),
    1004: ("Lantern Songs", 1, 1983, ["Rock", "Pop"], ["Soft Rock"], [39, 41]),
    1005: ("Copper Sky", 2, 1979, ROCK, ["Folk Rock"], [42, 33]),
    1006: ("Weathervane", 2, 1984, ROCK, ["Folk Rock", "Art Rock", "Prog Rock"], [45]),
    1007: ("Last Boat Out", 3, 1983, ["Electronic", "Rock"], ["New Wave", "Synth-pop"], [44, 40]),
    1008: ("Harbour Radio", 3, 1985, ELECTRONIC, ["Synth-pop"], [44]),
    1009: ("Velvet Harbour", 4, 1979, ROCK, ["Dream Pop", "Art Rock"], [42, 31]),
    1010: ("An Orchard at Night", 5, 1990, ROCK, ["Dream Pop", "Shoegaze"], [36, 38]),
    1011: ("Windfall", 5, 1993, ROCK, ["Shoegaze", "Dream Pop"], [39]),
    1012: ("Four in the Morning", 6, 1961, JAZZ, ["Cool Jazz", "Modal"], [40]),
    1013: ("Brackish", 6, 1964, JAZZ, ["Cool Jazz", "Modal"], [45, 40]),
    1014: ("Interference", 7, 1995, ELECTRONIC, ["Ambient", "IDM"], [41]),
    1015: ("Salt", 8, 1972, FOLK, ["Folk"], [42, 31]),
    1016: ("The Road Home", 8, 1975, FOLK, ["Folk", "Folk Rock"], [43]),
    1017: ("Penny Falls", 9, 1979, ROCK, ["Prog Rock", "Art Rock"], [37]),
    1018: ("Ember Days", 10, 2004, ["Folk, World, & Country", "Rock"], ["Folk Rock", "Folk"], [36]),
    1019: ("Noon", 11, 1985, ELECTRONIC, ["Ambient", "Synth-pop"], [38]),
    1020: ("Relay One", 12, 1998, ELECTRONIC, ["IDM", "Ambient"], [38]),
    1021: ("Evening Tides", 13, 1966, JAZZ, ["Modal", "Big Band", "Cool Jazz"], [42, 43]),
    1022: ("Songs Without a Map", 31, 1984, ["Rock", "Folk, World, & Country"], ["Folk Rock"], [42, 45]),
    1023: ("Fieldhouse", 32, 1990, ROCK, ["Art Rock", "Shoegaze"], [36]),
    1024: ("Two Rooms", 38, 2001, ELECTRONIC, ["Ambient", "IDM"], [44, 40]),
}
# What the first artists released and you do not have: title, year, how many people have it
MISSING = {
    1: [("The Paper Lanterns", 1972, 18240), ("Live at the Boathouse", 1977, 9120), ("Kites", 1981, 6480), ("Morning Post", 1973, 2210),
        ("The Long Field Demos", 1980, 860), ("Lamplighter", 1986, 540), ("Winter Single", 1975, 310), ("Reunion", 1999, 125)],
    2: [("Rooftops", 1987, 4300), ("Copper Wire", 1989, 720)],
    3: [("Night Ferry", 1980, 12750), ("Timetables", 1988, 1930)],
    5: [("Greenhouse", 1996, 7800)],
    6: [("Low Tide", 1959, 15400), ("The Lost Session", 1963, 480)],
    7: [("Signal to Noise", 1997, 3650)],
    8: [("Crossroads and Kilns", 1970, 5240)],
    9: [("Marble Arcade", 1976, 8900), ("Tokens", 1980, 1480)],
    11: [("Shadows Move", 1989, 2670)],
}
# Of those, by artist and place, and one by someone who is not in the collection
WANTED = (10001, 10002, 30000, 60000, 90001, 990000)
PROFILE = (
    "Folk rock band, formed in 1971 in a lighthouse keeper's cottage by [a=Ida Marlowe] and [a32].\n\n"
    "Their first records were quiet and acoustic. From [i]The Long Field[/i] on, the songs grew longer and the "
    "arrangements larger, with strings and a borrowed church organ. After 1986 the members went on in "
    "[a=Copper Sky], [a=Night Ferry] and [a=Velvet Harbour]. They came together once more in 1999."
)

# What the page of a load shows, as the worker would tell it
PROGRESS = {
    "status": "PROGRESS", "step": "records", "continued": False, "with_wikidata": True, "record": 612, "total": 1483, "artist": None, "artists": None,
    "now": "Nick Cave & The Bad Seeds, releases, page 2 of 4", "waiting": False, "seconds_left": 15600, "seconds_running": 11400, "share": 0.3927,
}


def reference(id_artist: int, **fields) -> dict:
    """An artist as another answer of Discogs names them."""
    return {"id": id_artist, "name": NAMES[id_artist], "resource_url": f"{API}/artists/{id_artist}", **fields}


def artist(id_: int) -> dict:
    """What Discogs answers for an artist. Some have no picture."""
    data = reference(id_, uri="https://www.discogs.com", releases_url=f"{API}/artists/{id_}/releases")
    data["profile"] = PROFILE if id_ == 1 else ""
    if id_ in GROUPS and GROUPS[id_][1]:
        data["members"] = [reference(member, active=True) for member in GROUPS[id_][1]]
    if groups := [group for group, (_, members) in GROUPS.items() if id_ in members]:
        data["groups"] = [reference(group, active=True) for group in groups]
    if id_ % 7 != 5:
        url = f"{PICTURES}/face/{id_}.svg"
        data["images"] = [{"type": "primary", "uri": url, "resource_url": url, "uri150": url, "width": 600, "height": 450}]
    return data


# What is special about a record: the terms of Discogs, and its text. Each has one of these
PRESSED = (
    (["Limited Edition"], "Olive Green & Bone Mix, 180g"), (["Mono"], ""), (["Numbered", "Limited Edition"], "Blue Translucent"),
    (["Record Store Day"], "Gold With White & Red Splatter"), ([], "Gatefold"), (["Misprint"], "Orange"), (["Promo"], "Black & White Split"),
)


def release(id_: int) -> dict:
    """What Discogs answers for a record."""
    title, by, year, genres, styles, guests = RECORDS[id_]
    players = [who for who in (*GROUPS.get(by, ("", []))[1], *guests) if who != 46]
    return {
        "id": id_, "title": title, "year": year, "uri": "https://www.discogs.com", "country": "Netherlands",
        "artists": [reference(by, role="", join="")],
        "extraartists": [reference(who, role=ROLES[(who + place) % len(ROLES)]) for place, who in enumerate(players)],
        "genres": genres, "styles": styles,
        "videos": [
            {"uri": "https://videos.example", "title": f"{NAMES[by]} - {name}", "duration": 200, "description": "", "embed": True}
            for name in (f"Under the {title.split()[-1]}", f"{title}, live at the Boathouse")
        ],
        "labels": [{"id": 1, "name": "Tidemark", "catno": f"TM {id_ % 1000}", "resource_url": ""}],
        "formats": [{"name": "CD" if year > 1988 else "Vinyl", "qty": "1", "descriptions": ["Album", *PRESSED[id_ % len(PRESSED)][0]], "text": PRESSED[id_ % len(PRESSED)][1]}],
        "tracklist": [
            {"position": f"{side}{number}", "type_": "track", "title": f"{word} {title.split()[-1]}", "duration": f"{2 + (number * 5 + place) % 4}:{10 + number * 7}"}
            for place, (side, words) in enumerate({"A": ("Before the", "Under the", "Beyond the", "Far from the"), "B": ("Back at the", "Song for the", "Last night at the")}.items())
            for number, word in enumerate(words, start=1)
        ],
        "community": {"have": 900, "want": 120, "rating": {"average": 4.4, "count": 80}},
    }


def album(id_: int) -> dict:
    """What Discogs answers for something that is missing, with who plays on its tracks."""
    by, number = divmod(id_, 10000)
    title, year, has = MISSING[by][number]
    like = next(record for record in RECORDS.values() if record[1] == by)
    guests = [who for who in PEOPLE if who != 46 and who % 5 == number % 5][:4]
    cover = f"{PICTURES}/cover/{id_}.svg"
    tracks = [
        (f"{side}{place}", f"{word} {title.split()[-1]}", f"{2 + (place * 5 + number) % 4}:{10 + place * 7}")
        for side, words in {"A": ("Towards the", "Around the", "Without the"), "B": ("Another", "Song of the", "Goodbye to the")}.items()
        for place, word in enumerate(words, start=1)
    ]
    players = [*GROUPS.get(by, ("", []))[1], *guests]
    return {
        "id": id_, "title": title, "year": year, "genres": like[3], "styles": like[4],
        "images": [{"type": "primary", "uri": cover, "resource_url": cover, "uri150": cover, "width": 600, "height": 600}],
        "tracklist": [
            {"position": position, "type_": "track", "title": name, "duration": duration, "extraartists": [
                reference(who, role=ROLES[(who + place) % len(ROLES)]) for place, who in enumerate(players) if who != 46
            ]}
            for position, name, duration in tracks
        ],
        "videos": [
            {"uri": "https://videos.example", "title": f"{NAMES[by]} - {name}", "duration": 200, "description": "", "embed": True}
            for name in (tracks[0][1], tracks[4][1])
        ],
        "community": {"have": has, "want": has // 9},
    }


def releases(id_artist: int) -> list:
    """The list of what an artist released: what is in the collection, and what is not."""

    def row(id_: int, title: str, year: int, has: int) -> dict:
        return {
            "id": id_, "title": title, "type": "release", "artist": NAMES[id_artist], "role": "Main", "year": year,
            "thumb": f"{PICTURES}/cover/{id_}.svg", "format": "LP, Album",
            "stats": {"community": {"in_collection": has, "in_wantlist": has // 9}},
        }

    owned = [row(id_, r[0], r[2], 400 * (1 + id_ * 5 % 7) ** 2) for id_, r in RECORDS.items() if r[1] == id_artist]
    missing = MISSING.get(id_artist, [])
    return owned + [row(id_artist * 10000 + number, *item) for number, item in enumerate(missing)]


def respond(url: str) -> dict:
    """What this Discogs answers for an address."""
    from discogs_client.exceptions import HTTPError

    path, user = urlsplit(url).path.strip("/").split("/"), f"{API}/users/demo"
    match path:
        case ["oauth", "identity"]:
            return {"id": 1, "username": "demo", "resource_url": user}
        case ["users", "demo"]:
            return {"id": 1, "username": "demo", "name": "Demo", "num_collection": len(RECORDS), "collection_folders_url": f"{user}/collection/folders", "wantlist_url": f"{user}/wants"}
        case ["users", "demo", "wants"]:
            wants = [{"id": id_, "rating": 0, "basic_information": {"id": id_, "title": "", "master_id": 0}} for id_ in WANTED]
            return {"pagination": {"pages": 1, "items": len(wants)}, "wants": wants}
        case ["users", "demo", "collection", "value"]:
            return {"maximum": "€900.00", "median": "€600.00", "minimum": "€300.00"}
        case ["users", "demo", "collection", "folders"]:
            return {"folders": [{"id": 0, "name": "All", "count": len(RECORDS), "resource_url": f"{user}/collection/folders/0"}]}
        case ["users", "demo", "collection", "folders", "0", "releases"]:
            return {"pagination": {"pages": 1, "items": len(RECORDS)}, "releases": [_item(id_) for id_ in RECORDS]}
        case ["releases", id_] if int(id_) in RECORDS:
            return release(int(id_))
        case ["releases", id_] if int(id_) % 10000 < len(MISSING.get(int(id_) // 10000, [])):
            return album(int(id_))
        case ["marketplace", "stats", _]:
            return {"lowest_price": {"currency": "EUR", "value": 18.0}, "num_for_sale": 7, "blocked_from_sale": False}
        case ["artists", id_] if int(id_) in NAMES:
            return artist(int(id_))
        case ["artists", id_, "releases"] if parse_qs(urlsplit(url).query).get("page", ["1"]) == ["1"]:
            rows = releases(int(id_))
            return {"pagination": {"pages": 1, "items": len(rows)}, "releases": rows}
    raise HTTPError("Not found.", 404)


def _item(id_: int) -> dict:
    title, _, year, *_ = RECORDS[id_]
    cover = f"{PICTURES}/cover/{id_}.svg"
    return {
        "id": id_, "instance_id": id_, "date_added": f"{2016 + id_ * id_ % 11}-05-01T00:00:00-08:00", "rating": 0, "folder_id": 1,
        "basic_information": {
            "id": id_, "title": title, "year": year, "master_id": 0, "master_url": None,
            "resource_url": f"{API}/releases/{id_}", "thumb": cover, "cover_image": cover,
        },
    }


COLOURS = ("#FFD166", "#FF7A59", "#3FA9B5", "#EF476F", "#8D6A9F", "#7FB069", "#F2E8CF", "#D1495B", "#30638E", "#EDAE49")


def draw(kind: str, name: str) -> str:
    """A cover or a face as SVG. The same name gives the same picture."""
    seed = hashlib.sha256(f"{kind}{name}".encode()).digest()
    ground, first, second = [COLOURS[(seed[0] + step * (1 + seed[1] % 3)) % len(COLOURS)] for step in range(3)]
    if kind == "face":
        hair = 95 + seed[2] % 40
        shapes = (
            f'<path d="M120 450 Q120 300 300 300 T480 450Z" fill="{first}"/><rect x="265" y="250" width="70" height="80" fill="#E0AC85"/>'
            f'<circle cx="300" cy="185" r="{hair}" fill="{second}"/><ellipse cx="300" cy="205" rx="78" ry="92" fill="#F0C39B"/>'
            '<circle cx="272" cy="195" r="7" fill="#333"/><circle cx="328" cy="195" r="7" fill="#333"/>'
            '<path d="M270 243 Q300 268 330 243" stroke="#333" stroke-width="6" fill="none"/>'
        )
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" width="600" height="450"><rect width="600" height="450" fill="{ground}"/>{shapes}</svg>'
    match seed[2] % 4:
        case 0:
            shapes = "".join(f'<circle cx="300" cy="300" r="{r}" fill="{c}"/>' for r, c in ((230, first), (150, second), (70, ground)))
        case 1:
            shapes = "".join(f'<rect y="{100 + 90 * i}" width="600" height="45" fill="{(first, second)[i % 2]}"/>' for i in range(5))
        case 2:
            shapes = f'<path d="M0 600 L220 200 L380 430 L460 300 L600 600Z" fill="{first}"/><circle cx="430" cy="150" r="75" fill="{second}"/>'
        case _:
            shapes = f'<path d="M0 0 L600 600 L0 600Z" fill="{first}"/><circle cx="300" cy="300" r="120" fill="{second}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600"><rect width="600" height="600" fill="{ground}"/>{shapes}</svg>'


def _add_history(file_db: str) -> None:
    """Makes up a year of weekly loads, up to a fixed day so the pictures stay the same.

    In it five records are bought and a second copy leaves, some prices rise and others fall.
    """
    import datetime as dt

    from db_operations import DBStorage

    db, last = DBStorage(file_db), dt.datetime(2026, 12, 27, 3)
    records = list(RECORDS)
    values, copies, stats = [], [], []
    added = {
        id_release: last.date() - dt.timedelta(days=130 - 20 * (place - 19) if place >= 19 else 420 + 75 * (18 - place))
        for place, id_release in enumerate(records)
    }
    for week in range(53):
        at = last - dt.timedelta(weeks=52 - week)
        there = {id_release: id_release for id_release in (records[:19] if week <= 30 else records)}
        if week <= 30:
            there[1] = records[3]
        # Up slowly, with ups and downs, and a jump where records were bought
        middle = 430 + 2.2 * week + 14 * math.sin(week / 4) + 9 * math.sin(week * 1.7) + 45 * (week > 30)
        amounts = ", ".join(f"'€{amount:,.2f}'" for amount in (middle * 1.55, middle, middle * 0.52))
        values.append(f"('{at}', {len(there)}, {amounts})")
        copies += [f"('{at}', {id_instance}, {id_release}, '{added[id_release]}')" for id_instance, id_release in there.items()]
        for id_release in set(there.values()):
            # A price of its own, which goes its own way. One record is not for sale at first
            start, way = 6 + id_release * 7 % 19, (id_release * 5 % 11 - 4) / 12
            # How many have and want it differs per record, and grows
            have, want = 60 + (id_release * 37 % 23) * 40, 200 + (id_release * 13 % 17) * 45 + week * (id_release % 5)
            price = "NULL" if id_release == 1006 and week < 20 else f"{start * (1 + way * week / 52):.2f}"
            stats.append(f"({id_release}, '{at + dt.timedelta(hours=1)}', {(9 - week // 13) if id_release != 1015 else 0}, {price}, {have}, {want}, 4.2, 90, 'EUR')")
    for table, rows in (("collection_value", values), ("collection_copies", copies), ("release_stats", stats)):
        db.execute_sql(f"DELETE FROM {table}")
        db.execute_sql(f"INSERT INTO {table} VALUES {', '.join(rows)}")


def _add_places(file_db: str) -> None:
    """Makes up where the artists come from. Wikidata is not asked."""
    from db_operations import DBStorage

    towns = (
        ("Q1", "Glasgow", "GB", -4.25, 55.86), ("Q2", "Bristol", "GB", -2.58, 51.45), ("Q3", "Utrecht", "NL", 5.12, 52.09),
        ("Q4", "Chicago", "US", -87.63, 41.88), ("Q5", "Gothenburg", "SE", 11.97, 57.71), ("Q6", "Dakar", "SN", -17.45, 14.69),
        ("Q7", "Recife", "BR", -34.9, -8.05),
    )
    rows = []
    for id_artist in GROUPS:
        id_, name, country, east, north = towns[id_artist % len(towns)]
        rows.append(f"({id_artist}, now(), 'formed', '{id_}', '{name}', '{country}', {east}, {north})")
    DBStorage(file_db).execute_sql(f"INSERT INTO artist_place VALUES {', '.join(rows)}")


def _derive(file_db: str) -> None:
    """Works out again what the pages show, as the last load can be from before a page was there. Discogs is not asked."""
    from unittest.mock import MagicMock

    from app_explorer.discogs_extractor.derive import DiscogsDerive
    from app_explorer.discogs_extractor.schema import create_tables
    from db_operations import DBStorage

    create_tables(DBStorage(file_db))
    DiscogsDerive(file_db=file_db).start(MagicMock())


def start_app(folder: Path, collection: Path | None = None) -> str:
    """Serves the app from a folder of its own, with the made-up collection or a copy of a real one.

    Args:
        folder (Path): An empty folder.
        collection (Path | None): The database of a real collection. It is only read.

    Returns:
        str: The address of the app.
    """
    import kombu
    import yaml
    from discogs_client import Client
    from werkzeug.serving import make_server

    (folder / "src").mkdir()
    config = yaml.safe_load((ROOT / "src" / "config.yml").read_text())
    config["db_file"] = str(folder / "collection.db")
    (folder / "src" / "config.yml").write_text(yaml.safe_dump(config))
    # All of src is that of the repository, besides its configuration
    for part in (ROOT / "src").iterdir():
        if part.name != "config.yml":
            (folder / "src" / part.name).symlink_to(part)
    os.chdir(folder)
    for name in [name for name in os.environ if name.startswith(("GROOVE_ATLAS_", "DISCOGS_")) or name == "REDIS_URL"]:
        del os.environ[name]
    os.environ |= {"DISCOGS_CONSUMER_KEY": "key", "DISCOGS_CONSUMER_SECRET": "secret"}
    sys.path.insert(0, str(ROOT / "src"))
    # As in the tests: no waiting for Redis, and no secrets file
    kombu.Connection.ensure_connection = lambda *args, **kwargs: None
    from utils.secrets_yaml import SecretsYAML

    # At a fixed place otherwise, where the real access to Discogs can be
    SecretsYAML._SecretsYAML__create_path = lambda self: setattr(self, "_file", str(folder / "secrets.yml"))
    Client._request = lambda self, method, url, data=None: respond(url)

    import app_explorer  # noqa: F401
    from app_explorer.tasks import discogs_etl

    from app_explorer.analytics import growth
    from app_explorer.discogs_extractor import Discogs
    from app_explorer.settings import WIKIDATA, save_settings

    if not collection:
        # This collection is smaller than those of which the first page shows how they grew
        growth.ALBUMS = 10

    # With access to Discogs, or the settings page has no load on it
    Discogs.has_keys = Discogs.check_user_tokens = lambda self: True
    logging.disable(logging.WARNING)
    if collection:
        shutil.copyfile(collection, config["db_file"])
        _derive(config["db_file"])
    else:
        discogs_etl.update_state = lambda **state: None
        discogs_etl.run()
        _add_history(config["db_file"])
        _add_places(config["db_file"])
    # After the load, which would ask Wikidata
    save_settings(places=WIKIDATA)
    # The same day each time, so the same app gives the same screenshots
    sys.modules["app_explorer.app"].today = lambda: datetime.date(2026, 12, 29)
    server = make_server("127.0.0.1", 0, sys.modules["app_explorer.app"].app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def looks_the_same(new: io.BytesIO, file: Path) -> bool:
    """Whether a screenshot shows what the one that is there shows, so Git sees no change.

    The browser draws text a shade differently from one time to another. A word that changed
    differs in hundreds of pixels.

    Args:
        new (io.BytesIO): The new screenshot.
        file (Path): The one that is there, or not.

    Returns:
        bool: Whether they look the same.
    """
    from PIL import Image, ImageChops

    if not file.exists():
        return False
    one, other = (Image.open(source).convert("L") for source in (new, file))
    if one.size != other.size:
        return False
    return sum(ImageChops.difference(one, other).histogram()[25:]) < 50


def blur(data: bytes) -> bytes:
    """A cover or a face that cannot be recognised any more.

    Args:
        data (bytes): The picture.

    Returns:
        bytes: The blurred one, as a PNG of the same size.
    """
    from PIL import Image

    picture, result = Image.open(io.BytesIO(data)).convert("RGB"), io.BytesIO()
    patches = picture.resize((PATCHES, PATCHES), Image.Resampling.BOX)
    patches.resize(picture.size, Image.Resampling.BICUBIC).save(result, "PNG")
    return result.getvalue()


def make_set(base: str, releases: tuple) -> None:
    """Puts the first track of some records in a set, as the page does it.

    Args:
        base (str): The address of the app.
        releases (tuple): The records.
    """
    def post(address: str, **form) -> None:
        urlopen(Request(base + address, urlencode(form).encode(), {"X-Groove-Atlas": "1", "HX-Request": "true"})).close()

    post("/sets")
    post("/set/1/about", name="A Friday in January", starts="20:30")
    for id_release in releases:
        post("/set_track", type="release", id=id_release, place=0, set=1)


def make_journey(base: str) -> None:
    """Goes from star to star in the explorer, each time by the first way to an artist who is not in the collection.

    Args:
        base (str): The address of the app.
    """
    asks = {"X-Groove-Atlas": "1", "Cookie": "explorer-only=new"}
    with urlopen(Request(base + FROM, headers=asks)) as answer:
        address = answer.geturl()
    for _ in range(FLIGHTS):
        with urlopen(Request(address, b"", asks)) as answer:
            way = re.search(r'class="way [^"]*" href="([^"]*)"', answer.read().decode())
        address = base + html.unescape(way[1])


def shoot(base: str, names: list, own: bool = False) -> None:
    """Saves the screenshots.

    Args:
        base (str): The address of the app.
        names (list): Which ones.
        own (bool): Whether the app has a real collection.
    """
    from PIL import Image
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, reduced_motion="reduce", locale="en-GB")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def picture(route) -> None:
            kind, name = urlsplit(route.request.url).path.strip("/").removesuffix(".svg").split("/")
            route.fulfill(body=draw(kind, name), content_type="image/svg+xml")

        def blurred(route) -> None:
            address = route.request.url
            if address not in seen:
                answer = route.fetch()
                if not answer.ok:
                    errors.append(f"{address} answers {answer.status}.")
                    return route.abort()
                seen[address] = blur(answer.body())
            route.fulfill(body=seen[address], content_type="image/png")

        seen = {}
        page.route(f"{PICTURES}/**", picture)
        page.route(f"{DISCOGS_PICTURES}/**", blurred)
        # Nothing of YouTube is played or shown
        page.route("https://www.youtube-nocookie.com/**", lambda route: route.fulfill(body="<body style='background: #000'>", content_type="text/html"))
        # The settings are shown without a load that runs, which would take the place of the button
        page.route("**/task_etl_id", lambda route: route.fulfill(json={"task_id": None if name == "settings" else "demo"}))
        page.route("**/check_task**", lambda route: route.fulfill(json=PROGRESS))
        for name in names:
            address, part = SCREENS[name]
            if own:
                address = OWN[name]
            chosen = (OWN_CHOSEN if own else CHOSEN).get(name)
            if name == "brought":
                make_journey(base)
            # Another part of the page that is open would not be loaded again
            page.goto("about:blank")
            answer = page.goto(base + address, wait_until="networkidle" if name != "load" else "load")
            page.wait_for_timeout(2500 if name == "load" else 300)
            if not answer.ok or errors:
                raise SystemExit(f"{name}: {address} answers {answer.status}. {' '.join(errors)}")
            if name in ("explorer", "brought"):
                # The stars come after the page, and the planets grow after that
                page.wait_for_selector("#sky:not([hidden])")
                page.wait_for_timeout(3000)
            if name == "brought":
                page.locator("#see-road").click()
                page.locator("[data-show=brought]").click()
                page.mouse.move(0, 0)
                page.wait_for_timeout(3000)
            if chosen:
                page.locator(chosen).first.click()
                page.mouse.move(0, 0)
            if name in TYPED:
                page.keyboard.type(TYPED[name])
                page.wait_for_selector("[data-found]")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(500)
            if part:
                # The menu stays at the top of the window, so it would be in front of a part
                page.add_style_tag(content=".sticky-top, .universe-growth { position: static !important }")
            data = page.locator(part).screenshot() if part else page.screenshot()
            new, file = io.BytesIO(), OUT / f"{name}.webp"
            shot = Image.open(io.BytesIO(data)).convert("RGB")
            if own and name in CUT_OFF:
                shot = shot.crop((0, 0, shot.width, min(shot.height, CUT_OFF[name])))
            shot.save(new, "WEBP", quality=82, method=6)
            if not looks_the_same(new, file):
                file.write_bytes(new.getvalue())
            print(f"{name:12} {(OUT / f'{name}.webp').stat().st_size // 1024:5} KB")
        browser.close()
    total = sum(file.stat().st_size for file in OUT.glob("*.webp"))
    if total > MAX_TOTAL:
        raise SystemExit(f"Together they are {total // 1024} KB, more than {MAX_TOTAL // 1024} KB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", choices=SCREENS, help="only this screen; can be repeated")
    parser.add_argument("--collection", type=Path, help="the database of a real collection, for the screens in OWN")
    arguments = parser.parse_args()
    own = arguments.collection is not None
    names = arguments.only or [name for name in SCREENS if (name in OWN) == own]
    if own and (others := set(names) - set(OWN)):
        parser.error(f"not from a real collection: {', '.join(sorted(others))}")
    with tempfile.TemporaryDirectory() as folder:
        base = start_app(Path(folder), arguments.collection and arguments.collection.resolve())
        if "set" in names:
            make_set(base, OWN_IN_SET if own else IN_SET)
        shoot(base, names, own)
        os.chdir(ROOT)
