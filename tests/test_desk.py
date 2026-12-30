"""Tests for where the change of the prices comes from: the mixing desk of the page Figures."""

import re

import pytest
from test_prices import ONE, THREE, TWO, history, prices  # noqa: F401

from db_operations import DBStorage


@pytest.fixture
def genres(app_dir, history):  # noqa: F811
    """Gives records genres of their own. Call it after the history is there."""
    db = DBStorage(str(app_dir / "collection.db"))

    def store(**names):
        db.execute_sql("DELETE FROM release_genres")
        for id_release, of_record in names.items():
            for name in of_record:
                db.execute_sql(f"INSERT INTO release_genres (id_release, name_genre) VALUES ({id_release[1:]}, '{name}')")

    return store


@pytest.fixture
def desk(app_dir, prices):  # noqa: F811
    from app_explorer.analytics import Desk

    def sliders(since=None, **options):
        return Desk(file_db=str(app_dir / "collection.db")).sliders(prices.changed(since), **options)

    return sliders


def shown(found: dict) -> dict:
    """The change and number of records of each slider, in their order, after checking the sum."""
    assert sum(slider["change"] for slider in found["sliders"]) == pytest.approx(found["total"])
    return {slider["name"]: (round(slider["change"], 2), slider["qty"]) for slider in found["sliders"]}


def section(client, query: str = "") -> str:
    """The part of the page about the desk, with the spaces as a browser shows them."""
    return re.sub(r"\s+", " ", client.get(f"/figures/value{query}").text.partition('id="desk"')[2].partition('id="wanted"')[0])


def test_the_sliders_add_up_to_what_rose_and_fell(history, genres, desk, prices):  # noqa: F811
    history(
        # 12 is there twice, 14 is bought, 15 leaves, 16 never had a price
        (ONE, {1: 11, 2: 12, 3: 12, 5: 15, 6: 16}, {11: 20, 12: 10, 15: 7, 16: None}),
        (TWO, {1: 11, 2: 12, 3: 12, 4: 14, 6: 16}, {11: 26, 12: 7, 14: 30, 16: None}),
    )
    genres(r11=["Rock", "Jazz"], r12=["Rock"], r15=["Blues"])
    found = desk()

    # What is in two genres gives each half, and what is bought or left changed no price
    assert shown(found) == {"Jazz": (3, 1), "Rock": (-3, 3), "No genre": (0, 1)}
    steps = {step["key"]: step["amount"] for step in prices.changed()["steps"]}
    assert found["total"] == pytest.approx(steps["rose"] + steps["fell"]) == 0
    assert (found["best"]["name"], found["worst"]["name"]) == ("Jazz", "Rock")
    assert [slider["few"] for slider in found["sliders"]] == [True, False, True]


def test_the_sliders_stay_in_the_picture(history, genres, desk):  # noqa: F811
    history((ONE, {1: 11, 2: 12, 3: 14}, {11: 20, 12: 10, 14: 5}), (TWO, {1: 11, 2: 12, 3: 14}, {11: 30, 12: 5, 14: 5}))
    genres(r11=["Rock"], r12=["Jazz"], r14=["Folk"])
    up, same, down = desk()["sliders"]

    assert (up["name"], same["name"], down["name"]) == ("Rock", "Folk", "Jazz")
    assert desk()["height"] > up["place"] > desk()["zero"] == same["place"] > down["place"] > 0
    assert up["reach"] == pytest.approx(2 * down["reach"], abs=0.2)


def test_other_ways_to_divide(history, desk, app_dir):  # noqa: F811
    history((ONE, {1: 11, 2: 12}, {11: 5, 12: 5}), (TWO, {1: 11, 2: 12}, {11: 8, 12: 4}))
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM artist_masters")
    db.execute_sql("UPDATE release SET id_master = NULL")
    db.execute_sql("UPDATE collection_items SET id_master = 0, year_released = CASE id_release WHEN 11 THEN 1979 WHEN 12 THEN 0 END")

    assert shown(desk(by="decade")) == {"1970s": (3, 1), "No year": (-1, 1)}
    assert shown(desk(by="format")) == {"Vinyl": (2, 2)}
    assert shown(desk(by="label")) == {"Label": (2, 2)}
    assert desk(by="nonsense")["by"] == "genre"


def test_many_groups_share_the_last_slider(history, genres, desk):  # noqa: F811
    from app_explorer.analytics.desk import MAX_SLIDERS

    records = {i: 100 + i for i in range(20)}
    history(
        (ONE, records, dict.fromkeys(records.values(), 10)),
        (TWO, records, {id_release: 10 + i for i, id_release in records.items()}),
    )
    genres(**{f"r{id_release}": [f"Genre {i:02}", "Tiny"] if i < 2 else [f"Genre {i:02}"] for i, id_release in records.items()})
    found = desk(chosen="Others")

    assert len(found["sliders"]) == MAX_SLIDERS and found["total"] == sum(range(20))
    assert found["sliders"][-1]["name"] == "Others"
    # Two of them are in two of the groups that are together, and count once
    assert found["chosen"]["qty"] == len(found["chosen"]["records"]) == 9
    assert sum(record["share"] for record in found["chosen"]["records"]) == pytest.approx(sum(range(9)))


def test_a_slider_shows_its_records_with_what_changed_at_discogs(history, genres, client, app_dir):  # noqa: F811
    history((ONE, {1: 11, 2: 12, 3: 14}, {11: 20, 12: 10, 14: 5}), (TWO, {1: 11, 2: 12, 3: 14}, {11: 21, 12: 4, 14: 9}))
    genres(r11=["Rock", "Jazz"], r12=["Rock"], r14=["Folk"])
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM artist_masters")
    db.execute_sql("UPDATE collection_items SET id_master = 900, year_released = 2020 WHERE id_release = 11")
    db.execute_sql("INSERT INTO artist_masters (id_artist, id_master, type, role, year) VALUES (1, 900, 'master', 'Main', 1971)")
    db.execute_sql(f"UPDATE release_stats SET qty_want = 100, qty_for_sale = 9 WHERE dt_loaded < '{TWO}'")
    db.execute_sql(f"UPDATE release_stats SET qty_want = 130, qty_for_sale = 4 WHERE dt_loaded >= '{TWO}'")

    page = section(client, "?group=Rock")
    records = page.partition('id="desk-records"')[2]
    assert re.findall(r'href="/collection_item/(\d+)"', records) == ["12", "11"]
    assert "−€6.00" in records and "+€0.50 here" in records
    assert '130 <span class="text-body-secondary">(+30)</span>' in records
    assert '4 <span class="text-body-secondary">(−5)</span>' in records
    assert "too few records" in records
    assert records.count("1971 · 2020 pressing") == 1
    # One that does not exist shows nothing
    assert 'id="desk-records"' not in section(client, "?group=Polka")


def test_the_page_says_the_answer(history, genres, client):  # noqa: F811
    history(*((day, {1: 11, 2: 12}, {11: a, 12: b}) for day, a, b in ((ONE, 20, 10), (TWO, 25, 9), (THREE, 25, 9))))
    genres(r11=["Rock"], r12=["Jazz"])

    page = section(client)
    assert "changed by <b>+€4.00</b>" in page
    assert "<b>Rock</b> gained the most:" in page and "<b>Jazz</b> lost the most:" in page
    assert 'aria-label="Rock: +€5.00 · 1 record, too few to say much"' in page
    # The choices keep each other
    assert "/figures/value?since=first&amp;by=decade#desk" in page
    assert "/figures/value?since=last&amp;by=label#desk" in section(client, "?by=label")
    page = section(client, "?since=last")
    assert "No price changed since 11 January 2026" in page and 'class="fader' not in page


def test_without_two_loads_there_is_no_desk(history, client):  # noqa: F811
    history((ONE, {1: 11}, {11: 5}))

    assert section(client) == ""
