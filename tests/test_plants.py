"""Tests for who pressed the records: what counts, the picture through the years, and the pages."""

import re

import pytest
from fake_discogs import COMPANIES

from db_operations import DBStorage

HAARLEM = (800, "CBS, Haarlem")
OPTIMAL = (801, "Optimal Media GmbH (2)")


@pytest.fixture
def pressed(records, monkeypatch, app_dir):
    """Loads records, each with its year of pressing and who did what for it."""

    def run(*rows: tuple) -> None:
        for id_release, _, *companies in rows:
            monkeypatch.setitem(COMPANIES, id_release, [(*company, role) for company, role in companies])
        records(*[(id_release, [500], ["Rock"], []) for id_release, *_ in rows])
        db = DBStorage(str(app_dir / "collection.db"))
        for id_release, year, *_ in rows:
            db.execute_sql(f"UPDATE release SET year = {year} WHERE id_release = {id_release}")
            db.execute_sql(f"UPDATE collection_items SET year_released = {year} WHERE id_release = {id_release}")

    return run


@pytest.fixture
def plants(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics import Plants

    return lambda: Plants(file_db=str(app_dir / "collection.db"))


def test_the_numbers_and_the_years(pressed, plants):
    by_haarlem, by_optimal = (HAARLEM, "Pressed By"), (OPTIMAL, "Pressed By")
    pressed(
        (3000, 1975, by_haarlem), (3001, 1975, by_haarlem), (3002, 1982, by_haarlem),
        # Without a year it counts, and has no place in time
        (3003, 0, by_haarlem),
        (3004, 2015, by_optimal), (3005, 2019, by_optimal, by_haarlem),
        # A company without a press, perhaps
        (3006, 1980, (HAARLEM, "Manufactured By"), (OPTIMAL, "Made By")),
    )  # fmt: skip

    found = plants().most()

    assert (found["qty"], found["qty_records"], found["qty_all"]) == (2, 6, 7)
    haarlem, optimal = found["plants"]
    assert (haarlem["name"], haarlem["qty"], haarlem["qty_undated"]) == ("CBS, Haarlem", 5, 1)
    assert [(dot["year"], dot["qty"]) for dot in haarlem["dots"]] == [(1975, 2), (1982, 1), (2019, 1)]
    assert haarlem["dots"][0]["size"] > haarlem["dots"][1]["size"]
    assert (optimal["name"], optimal["qty"], optimal["qty_undated"]) == ("Optimal Media GmbH", 2, 0)
    # The same year is at the same place for each, and all is within the picture
    places = {(dot["year"], dot["x"]) for plant in found["plants"] for dot in plant["dots"]} | {(line["year"], line["x"]) for line in found["years"]}
    assert len({year for year, _ in places}) == len(places)
    assert [x for _, x in sorted(places)] == sorted(x for _, x in places) and all(0 < x < 100 for _, x in places)


def test_plants_of_the_same_time_are_near_each_other(pressed, plants):
    # By the year in the middle, whatever the number of records
    pressed(
        *((3000 + i, 2015 + i, ((1, "New"), "Pressed By")) for i in range(4)),
        *((3010 + i, year, ((2, "Old, and once later"), "Pressed By")) for i, year in enumerate((1970, 1971, 2020))),
        (3020, 1990, ((3, "Between"), "Pressed By")),
        (3021, 0, ((4, "Who knows when"), "Pressed By")),
    )

    assert [one["id_plant"] for one in plants().most()["plants"]] == [2, 3, 1, 4]


def test_the_twenty_with_the_most_and_then_all(pressed, client):
    pressed(
        *((3000 + i, 1970 + i, ((700 + i, f"Plant {i}"), "Pressed By"), ((800, "Everywhere"), "Pressed By")) for i in range(21)),
        (3100, 2000),
    )

    page = client.get("/places").text
    picture = page[page.index('id="plants"') : page.index("As a table")]
    assert "22 plants, on 21 of your 22 records. Of the others" in page
    assert picture.count('href="/plant/') == 20 and 'href="/plant/800"' in picture and "Show all 22 plants" in page

    page = client.get("/places?plants=all").text
    assert page.count('href="/plant/') == 22 and "Show all 22 plants" not in page


def test_the_table_has_the_numbers_of_the_picture(pressed, client, plants):
    pressed((3000, 1975, (HAARLEM, "Pressed By")), (3001, 1975, (HAARLEM, "Pressed By")), (3002, 0, (HAARLEM, "Pressed By")), (3003, 2019, (OPTIMAL, "Pressed By")))

    page = client.get("/places").text
    table = re.findall(r"<tr><td>(.*?)</td><td[^>]*>(\d+)</td><td>(.*?)</td></tr>", page)

    assert table == [("CBS, Haarlem", "3", "1975: 2, no year: 1"), ("Optimal Media GmbH", "1", "2019: 1")]
    assert re.findall(r'title="(\d+: [^"]+)"', page) == ["1975: 2 records", "2019: 1 record"]


def test_the_page_of_a_record_leads_to_its_plant(pressed, client):
    pressed((3000, 1982, (HAARLEM, "Pressed By")), (3001, 1975, (HAARLEM, "Pressed By")), (3002, 1990))

    assert '<a href="/plant/800">CBS, Haarlem</a>' in client.get("/collection_item/3000").text
    assert "/plant/" not in client.get("/collection_item/3002").text

    page = client.get("/plant/800").text
    assert "2 records of yours were pressed here, from 1975 to 1982." in page
    # By the year of the pressing
    assert re.findall(r'href="/collection_item/(\d+)"', page) == ["3001", "3000"]
    assert client.get("/plant/801").status_code == 404


def test_two_pressings_of_an_album_count_both(pressed, plants, app_dir):
    pressed((3000, 1975, (HAARLEM, "Pressed By")), (3001, 2019, (OPTIMAL, "Pressed By")))
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE collection_items SET id_master = 77")

    found = plants().most()

    assert (found["qty_records"], [one["qty"] for one in found["plants"]]) == (2, [1, 1])


def test_without_any_plant_or_year_the_page_works(pressed, client):
    pressed((3000, 1975))
    assert "does not say for any of your records who pressed it" in client.get("/places").text

    pressed((3000, 0, (HAARLEM, "Pressed By")))
    assert "no year: 1" in client.get("/places").text
    assert "1 record of yours was pressed here." in client.get("/plant/800").text


def test_before_the_next_load_the_pages_work_and_say_what_to_do(load, client, app_dir):
    load(11)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE release_companies")

    assert "The next load brings the plants" in client.get("/places").text
    assert client.get("/collection_item/11").status_code == 200
    assert client.get("/plant/800").status_code == 404
