"""Tests for the open stars of the first page: the albums you miss, next to those of yours they belong with."""

import math
import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def db(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def missed(records, db):
    """Five albums in two galaxies, and three that are missed: two belong in the first, one in the second."""
    records(*((3000 + n, [100 + n], ["Bop"], []) for n in range(5)))
    for table in ("album_place", "galaxy", "galaxy_line", "open_star", "open_star_next", "artist_masters", "album"):
        db(f"DELETE FROM {table}")
    db("""INSERT INTO album_place (id_album, id_release, id_galaxy, id_group, place, is_outsider, is_new) VALUES
        (-3000, 3000, 4, 1, 0, false, false), (-3001, 3001, 4, 1, 1, false, false), (-3002, 3002, 4, 2, 0, false, false),
        (-3003, 3003, 7, 1, 0, false, false), (-3004, 3004, 7, 1, 1, false, false)""")
    db("""INSERT INTO galaxy VALUES (4, NULL, ['Ann', 'Bob'], ['Bop'], 1980, 1990, 3), (4, 1, ['Ann'], ['Bop'], 1990, 1990, 2),
        (4, 2, ['Bob'], ['Dub'], 1990, 1990, 1), (7, NULL, ['Max'], ['Rock'], 1990, 1990, 2), (7, 1, ['Max'], ['Rock'], 1990, 1990, 2)""")
    for type_album, id_, artist, galaxy, place in (("master", 9000, 100, 4, 0), ("release", 9001, 101, 4, 1), ("master", 9002, 103, 7, 0)):
        db(f"INSERT INTO artist_masters (id_artist, id_master, title, type, role, year) VALUES ({artist}, {id_}, 'Missed <{id_}>', '{type_album}', 'Main', 1961)")
        db(f"INSERT INTO album (type, id_album, is_known) VALUES ('{type_album}', {id_}, true)")
        db(f"INSERT INTO open_star VALUES ('{type_album}', {id_}, {galaxy}, 1, {place})")
        others = (3001, 3002) if galaxy == 4 else (3004,)
        for n, other in enumerate(others):
            db(f"INSERT INTO open_star_next VALUES ('{type_album}', {id_}, {-other}, {n}, ['Zoe'], [], [])")


def opened(page: str) -> list:
    return re.findall(r'data-star="((?:master|release)-\d+)"', page)


def card(page: str) -> str:
    return page.partition('id="universe-album"')[2].partition("</section>")[0]


def test_an_open_galaxy_has_what_you_miss_there_and_the_overview_says_how_many(missed, client):
    assert opened(client.get("/galaxies?galaxy=4").text) == ["master-9000", "release-9001"]
    assert opened(client.get("/galaxies?galaxy=7").text) == ["master-9002"]

    page = client.get("/galaxies").text
    assert opened(page) == []
    assert "Bop ·\N{NO-BREAK SPACE}3, and 2\N{NO-BREAK SPACE}you\N{NO-BREAK SPACE}miss" in page
    # In an open galaxy that is not about the years
    assert "3, half of them from 1980" in re.sub(r"\s+", " ", client.get("/galaxies?galaxy=4").text)


def test_one_that_is_chosen_opens_its_galaxy_and_says_what_it_belongs_with(missed, client):
    page = client.get("/galaxies?missed=master-9000").text

    assert opened(page) == ["master-9000", "release-9001"]
    assert re.search(r'data-star="master-9000" class="is-missed is-open" aria-label="You miss Player 100 – Missed &lt;9000&gt; \(1961\)"', page)
    assert re.findall(r'data-star="(\d+)" class="[^"]*is-near', page) == ["3001", "3002"]
    assert 'href="/album/master/9000"' in card(page) and 'data-hide="/album/master/9000"' in card(page)
    assert '<a href="/galaxies?album=3001">Player 101 – Record 3001 (1990)</a>' in card(page) and "Both with Zoe" in card(page)
    assert re.search(r'id="universe-close"[^>]* href="/galaxies\?galaxy=4"', page)


def test_what_is_hidden_is_no_open_star_and_comes_back(missed, client):
    header = {"X-Groove-Atlas": "1"}
    before = client.get("/galaxies?galaxy=4").text
    assert opened(before) == ["master-9000", "release-9001"]

    assert client.post("/album/master/9000/hide", headers=header).status_code == 200
    # The page is asked for again at the address of the star, and its galaxy stays open
    address = re.search(r'href="([^"]*missed=master-9000)"', before)[1].replace("&amp;", "&")
    page = client.get(address).text
    assert opened(page) == ["release-9001"] and not card(page)
    assert "/album/master/9000" not in page

    client.post("/album/master/9000/bring_back", headers=header)
    assert opened(client.get("/galaxies?galaxy=4").text) == ["master-9000", "release-9001"]


def test_what_you_bought_is_no_open_star(missed, client, db):
    db("UPDATE collection_items SET id_master = 9000 WHERE id_release = 3004")

    assert opened(client.get("/galaxies?galaxy=4").text) == ["release-9001"]


def test_twelve_are_shown_and_the_next_takes_the_place_of_a_hidden_one(missed, client, db):
    for n in range(20):
        db(f"INSERT INTO artist_masters (id_artist, id_master, title, type, role) VALUES (104, {9100 + n}, 'More {n}', 'master', 'Main')")
        db(f"INSERT INTO album (type, id_album, is_known) VALUES ('master', {9100 + n}, true)")
        db(f"INSERT INTO open_star VALUES ('master', {9100 + n}, 7, 1, {n + 1})")
        db(f"INSERT INTO open_star_next VALUES ('master', {9100 + n}, -3003, 1, [], ['Bop'], [])")

    before = opened(client.get("/galaxies?galaxy=7").text)
    client.post("/album/master/9002/hide", headers={"X-Groove-Atlas": "1"})
    after = opened(client.get("/galaxies?galaxy=7").text)

    assert len(before) == len(after) == 12
    assert set(after) - set(before) == {"master-9111"} and set(before) - set(after) == {"master-9002"}


def test_it_says_for_how_many_the_details_are_not_there_yet(missed, client, db):
    assert "the details are not there yet" not in client.get("/galaxies?galaxy=4").text
    db("INSERT INTO artist_masters (id_artist, id_master, title, type, role) VALUES (100, 9500, 'Later', 'master', 'Main')")

    page = client.get("/galaxies?galaxy=4").text
    assert "Of 1 more that you miss the details are not there yet" in page
    assert opened(page) == ["master-9000", "release-9001"]


def test_the_list_has_them_with_what_they_belong_with(missed, client):
    part = client.get("/galaxies").text.partition('id="universe-missed-list"')[2].partition("</details>")[0]

    assert re.findall(r'href="/album/(\w+/\d+)"', part) == ["master/9000", "release/9001", "master/9002"]
    assert re.findall(r'href="/galaxies\?galaxy=[47]&amp;missed=([\w-]+)"', part) == ["master-9000", "release-9001", "master-9002"]
    assert part.count("Both with Zoe") == 5


@pytest.mark.parametrize("sql", ["DROP TABLE open_star", "DELETE FROM open_star"])
def test_without_open_stars_the_universe_is_as_it_was(missed, client, db, sql):
    db(sql)
    page = client.get("/galaxies?missed=master-9000").text

    assert opened(page) == [] and not card(page) and "you miss" not in page.partition('id="today"')[0]


def test_an_open_star_is_on_nothing_else_and_near_what_it_belongs_with(app_dir):
    from app_explorer.analytics.universe import OPEN, STAR, universe

    groups = [{"artists": ["A"], "styles": ["Bop"], "qty": 60, "core": list(range(first, first + 55)), "outsiders": list(range(first + 55, first + 60))} for first in (0, 100)]
    groups[0]["missed"] = [{"key": f"master-{n}", "next_to": [{"id_release": 20 + n}]} for n in range(12)]
    found = universe([{"id_galaxy": 1, "artists": ["A"], "styles": [], "qty": 120, "groups": groups}], [], [], spread=1.35)
    galaxy, zoom = found["galaxies"][0], found["r"] / STAR
    stars, missed = galaxy["stars"], galaxy["open"]

    def away(one: dict, other: dict) -> float:
        return math.hypot(one["x"] - other["x"], one["y"] - other["y"])

    assert len(missed) == 12
    assert min(away(one, star) for one in missed for star in stars) > (STAR + OPEN) * zoom
    assert min(away(one, other) for one in missed for other in missed if one is not other) > 2 * OPEN * zoom
    where = {star["id_release"]: star for star in stars}
    size = galaxy["circles"][0][2]
    assert max(away(one, where[one["next_to"][0]["id_release"]]) for one in missed) < size / 2
