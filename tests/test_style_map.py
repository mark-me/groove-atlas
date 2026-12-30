"""Tests for the map of styles: where each style is, and the page."""

import math
import re
from collections import Counter
from types import SimpleNamespace

import pytest

from db_operations import DBStorage

STYLES = {i: {"Bop", "Modal"} for i in range(4)} | {i: {"Punk", "Oi"} for i in range(4, 8)} | {8: {"Bop"}, 9: {"Polka"}}


@pytest.fixture
def made(app_dir):
    """The module that places the styles, with `drawn`: the styles, lines and places of STYLES."""
    from app_explorer.discogs_extractor import style_map
    from app_explorer.discogs_extractor.alike import style_kinship

    def drawn(last=None, styles=STYLES):
        shown, lines = style_map.ties(*style_kinship(styles, {}), Counter(s for found in styles.values() for s in found))
        return shown, lines, style_map.places(shown, lines, last)

    return SimpleNamespace(drawn=drawn, places=style_map.places, room=style_map.ROOM)


@pytest.fixture
def map_of_styles(records):
    """Four styles in two families, on three albums or more, and one that is on a single album."""
    records(
        *((3000 + i, [100 + i], ["Bop", "Modal"], []) for i in range(3)),
        *((3010 + i, [110 + i], ["Oi", "Punk"], []) for i in range(3)),
        # One artist with an album of each, and one album with a style of its own
        (3020, [120], ["Bop"], []), (3021, [120], ["Modal"], []), (3022, [121], ["Polka"], []),
    )


def test_only_styles_on_enough_albums_are_on_the_map_and_family_has_a_line(made):
    shown, lines, spots = made.drawn()

    assert shown == ["Bop", "Modal", "Oi", "Punk"]
    assert set(lines) == {("Bop", "Modal"), ("Oi", "Punk")} and set(spots) == set(shown)
    # Family is together, also when there is little else
    assert math.dist(spots["Bop"], spots["Modal"]) < 4 * made.room[0]


def test_no_name_is_over_another_and_the_same_collection_gives_the_same_map(made):
    many = {i: {f"Style {i % 40}", f"Style {i * 7 % 40}", f"Style {i * 3 % 40}"} for i in range(200)}
    for styles in (STYLES, many):
        spots = made.drawn(styles=styles)[2]

        for one, (x, y) in spots.items():
            assert all(
                abs(x - a) >= made.room[0] - 1 or abs(y - b) >= made.room[1] - 1 for other, (a, b) in spots.items() if other != one
            )
        assert made.drawn(styles=styles)[2] == spots
        # A second load moves nothing
        assert made.drawn(spots, styles)[2] == spots
    assert made.places([], {}) == {}


def test_after_a_load_a_style_stays_where_it_was(made):
    last = {"Bop": (500, 300), "Oi": (100, 100), "Punk": (300, 100)}

    spots = made.drawn(last)[2]

    assert spots["Oi"] == (100, 100) and spots["Punk"] == (300, 100)
    # The new one is next to its family
    assert abs(spots["Modal"][0] - 500) < 2 * made.room[0] and abs(spots["Modal"][1] - 300) < 2 * made.room[1]
    # With few of them on the last map, it is drawn anew
    assert made.drawn({"Bop": (5000, 300)})[2] == made.drawn()[2]


def family(page: str) -> dict:
    """The part of each other style below the map, by name."""
    parts = page.partition('id="chosen"')[2].split('class="styles-tie"')[1:]
    return {re.search(r">([^<]+)</a></h3>", part)[1]: part.partition("</section>")[0] for part in parts}


def test_a_style_leads_to_its_family_and_the_albums_with_both(map_of_styles, client):
    page = client.get("/styles").text
    on_map = re.findall(r'<a id="style-\d+" href="([^"]+)"[^>]*aria-label="([^"]+)"', page)
    assert on_map == [
        ("/styles?style=Bop", "Bop, 4 albums"), ("/styles?style=Modal", "Modal, 4 albums"),
        ("/styles?style=Oi", "Oi, 3 albums"), ("/styles?style=Punk", "Punk, 3 albums"),
    ]
    assert "1 style is on fewer than three" in page and "Polka" not in page and 'id="chosen"' not in page

    page = client.get("/styles?style=Bop").text
    assert 'href="/artists?style=Bop"' in page and 'href="/collection_items?style=Bop"' in page
    [(name, part)] = family(page).items()
    assert name == "Modal" and "3 albums with both" in part
    assert re.findall(r'href="/collection_item/(\d+)"', part) == ["3000", "3001", "3002"]
    # Not who made an album with both
    assert re.findall(r'href="/artist/(\d+)"', part.partition("<ul")[0]) == ["120"]
    # What the links lead to is there
    assert client.get("/artists?style=Bop").status_code == client.get("/collection_items?style=Bop").status_code == 200


def test_an_album_counts_once_whichever_pressings_there_are(map_of_styles, client, app_dir):
    db = DBStorage(str(app_dir / "collection.db"))
    for table in ("collection_items", "release"):
        db.execute_sql(f"UPDATE {table} SET id_master = 77 WHERE id_release IN (3000, 3001)")

    [part] = family(client.get("/styles?style=Bop").text).values()
    assert "2 albums with both" in part and "/collection_item/3001" not in part


def test_a_style_that_is_not_on_the_map_says_so(map_of_styles, client):
    page = client.get("/styles?style=Polka")

    assert page.status_code == 200 and "Polka is not on the map" in page.text


def test_without_four_styles_there_is_no_map_and_no_tab(map_of_styles, client, app_dir):
    assert "Styles</a>" in client.get("/people").text
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM style_place WHERE name_style = 'Oi'")

    assert "There is no map of your styles" in client.get("/styles").text and "Styles</a>" not in client.get("/people").text
    # A database from before the map
    db.execute_sql("DROP TABLE style_place")
    assert "There is no map of your styles" in client.get("/styles?style=Bop").text


def test_a_load_goes_on_from_the_last_map(map_of_styles, app_dir):
    from app_explorer.discogs_extractor.derive_style_map import DeriveStyleMap

    file_db = str(app_dir / "collection.db")
    db = DBStorage(file_db)
    db.execute_sql("UPDATE style_place SET x = 777, y = 333 WHERE name_style = 'Punk'")
    DeriveStyleMap(file_db=file_db).process()

    assert db.read_sql("SELECT x, y FROM style_place WHERE name_style = 'Punk'").rows() == [(777, 333)]
