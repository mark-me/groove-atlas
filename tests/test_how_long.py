"""Tests for how long do you have: how long a record and its sides are, and three records that fit."""

import re

import pytest

from db_operations import DBStorage

LP = [("A1", "10:00"), ("A2", "8:00"), ("B1", "20:00")]


@pytest.fixture
def lengths(app_dir):
    from app_explorer.analytics.how_long import lengths

    return lengths


@pytest.fixture
def shelf(records, app_dir):
    """Loads records, each with its id, who it is by, and the position and the length of its tracks."""

    def run(albums: dict, masters: dict | None = None) -> DBStorage:
        records(*[(id_, by, ["Rock"], []) for id_, (by, _) in albums.items()])
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql("DELETE FROM release_tracks")
        for id_release, (_, tracks) in albums.items():
            for position, duration in tracks:
                db.execute_sql(
                    f"INSERT INTO release_tracks (id_release, position, title, duration) VALUES ({id_release}, '{position}', 'Song', '{duration}')"
                )
        for id_release, id_master in (masters or {}).items():
            for table in ("collection_items", "release"):
                db.execute_sql(f"UPDATE {table} SET id_master = {id_master} WHERE id_release = {id_release}")
        return db

    return run


def shown(page: str) -> dict:
    """Per release what the page says of how long it takes."""
    return {int(id_): text for text, id_ in re.findall(r'<div>\s*<p>(.*?)</p>\s*<a href="/collection_item/(\d+)"', page)}


@pytest.mark.parametrize(("tracks", "seconds", "sides"), [
    (LP, 2280, {"side A": 1080, "side B": 1200}),
    # With hours, and a disc that has no sides
    ([("1", "1:02:03"), ("2", "0:57")], 3780, {}),
    # A heading is no track
    ([("", ""), ("A", "5:00"), ("B", "4:00")], 540, {"side A": 300, "side B": 240}),
    # Without any position each line is a track
    ([("", "5:00"), (None, "4:00")], 540, {}),
    # One side alone is the whole record, and discs are no sides
    ([("A1", "5:00"), ("A2", "4:00")], 540, {}),
    ([("1-1", "5:00"), ("2-1", "4:00")], 540, {}),
    ([("A1", "5:00"), ("B1", "4:00"), ("CD1-1", "9:00")], 1080, {}),
])
def test_how_long_a_record_and_its_sides_are(lengths, tracks, seconds, sides):
    assert lengths(tracks) == {"seconds": seconds, "sides": sides}


@pytest.mark.parametrize("tracks", [[], [("A1", "5:00"), ("B1", "")], [("A1", "5:00"), ("B1", None)], [("A1", "0:00")], [("A1", "about 5")]])
def test_with_a_length_missing_it_is_not_known(lengths, tracks):
    assert lengths(tracks) is None


@pytest.mark.parametrize(("duration", "does_fit"), [("39:59", False), ("40:00", True), ("45:00", True), ("45:01", False)])
def test_it_fits_when_it_is_a_little_shorter_and_never_longer(app_dir, duration, does_fit):
    from app_explorer.analytics.how_long import fits, seconds_of

    assert fits(seconds_of(duration), 45) == does_fit


def test_three_records_by_three_artists_that_fit(shelf, client):
    fitting = [("1", "42:10")]
    shelf({
        3000: ([500], fitting), 3001: ([500], fitting), 3002: ([501], fitting), 3003: ([502], fitting), 3004: ([503], fitting),
        3005: ([504], [("1", "46:00")]), 3006: ([505], [("1", "")]),
    })

    page = client.get("/how_long?time=45").text

    found = shown(page)
    assert len(found) == 3 and not {3000, 3001} <= set(found) and set(found) <= set(range(3000, 3005))
    assert set(found.values()) == {"42 minutes"}
    assert "5 albums of yours fit." in page and "Of 1 of your 7 albums Discogs does not have every length" in page
    # The others come first: at least one that was not there
    others = re.search(r'href="(/how_long\?time=45&amp;without=[\d-]+)">Three others', page)[1].replace("&amp;", "&")
    assert set(shown(client.get(others).text)) - set(found)


def test_one_side_says_which(shelf, client):
    shelf({3000: ([500], LP), 3001: ([501], [("1", "18:00")])})

    page = client.get("/how_long?time=side").text

    assert list(shown(page)) == [3000] and shown(page)[3000] in ("Side A, 18 minutes", "Side B, 20 minutes")
    assert "1 album of yours fits." in page and "Others</a>" not in page


def test_it_goes_by_the_pressing_that_has_every_length(shelf, client):
    shelf(
        {3000: ([500], [("A1", "42:00"), ("B1", "")]), 3001: ([500], [("1", "44:00")]), 3002: ([500], [("1", "41:00")])},
        {3000: 77, 3001: 77, 3002: 77},
    )

    page = client.get("/how_long?time=45").text

    assert shown(page) == {3001: "44 minutes"}
    assert "does not have every length" not in page


def test_only_times_that_something_fits_are_there(shelf, client):
    shelf({3000: ([500], [("1", "58:00")]), 3001: ([501], [("1", "29:00")])})

    page = client.get("/how_long").text

    assert re.findall(r'href="/how_long\?time=(\w+)"', page) == ["30", "60"]
    # Three quarters is not there, so it opens with the first that is
    assert shown(page) == {3001: "29 minutes"}
    assert "None of your records fits that time any more" in client.get("/how_long?time=75").text
    assert client.get("/how_long?time=80").status_code == 404
    assert shown(client.get("/how_long?time=30&without=3001-x").text) == {3001: "29 minutes"}


def test_each_has_a_tab_when_it_is_there(shelf, client):
    db = shelf({3000 + i: ([500 + i], [("1", "43:00")]) for i in range(5)})
    db.execute_sql("DELETE FROM album_close")

    # Too few records are close for an evening
    assert client.get("/evening").location == "/how_long"
    page = client.get("/how_long").text
    assert re.search(r'<a href="/how_long"[^>]*aria-current="page"', page) and '<a href="/evening"' not in page.partition('class="part-tabs"')[2].partition("</nav>")[0]

    for i in range(4):
        db.execute_sql(f"INSERT INTO album_close VALUES ({3000 + i}, {3001 + i}, 1, [], ['Rock'], [])")
    for path in ("/evening", "/how_long"):
        page = client.get(path).text.partition('class="part-tabs"')[2].partition("</nav>")[0]
        assert '<a href="/evening"' in page and '<a href="/how_long"' in page


def test_without_any_length_the_page_says_so(shelf, client):
    shelf({3000: ([500], [("1", "")])})

    assert "None of your records fits one of the times" in client.get("/how_long").text
