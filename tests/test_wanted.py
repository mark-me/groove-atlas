"""Tests for the records that many people want and few have: the queues of the page Figures."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def numbers(app_dir, load):
    """Sets what the last load found, as `record: (want, have, for sale, price)`."""
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))

    def store(found: dict, currency: str = "EUR"):
        db.execute_sql("DELETE FROM release_stats")
        for id_release, (want, have, for_sale, price) in found.items():
            db.execute_sql(
                "INSERT INTO release_stats (id_release, dt_loaded, qty_want, qty_has, qty_for_sale, amt_price_lowest, currency) "
                f"VALUES ({id_release}, now()::TIMESTAMP + INTERVAL 1 DAY, {want}, {have}, {for_sale}, {price or 'NULL'}, {currency})"
                .replace(f", {currency})", ", NULL)" if currency is None or price is None else f", '{currency}')")
            )

    return store


@pytest.fixture
def wanted(app_dir):
    from app_explorer.analytics import Wanted

    return Wanted(file_db=str(app_dir / "collection.db"))


def section(client) -> str:
    """The part of the page about these records, with the spaces as a browser shows them."""
    return re.sub(r"\s+", " ", client.get("/figures/rare").text.partition('id="wanted"')[2])


def test_the_order_is_how_many_want_it_for_each_who_has_it(numbers, wanted):
    numbers({11: (100, 50, 3, 9.5), 12: (5000, 9000, 40, 4), 14: (60, 10, 0, None)})
    found = wanted.records()

    assert [(record["id_release"], round(record["ratio"], 2)) for record in found["records"]] == [(14, 6), (11, 2), (12, 0.56)]
    assert (found["qty"], found["too_few"], found["unknown"]) == (3, 0, 0)


def test_only_the_last_load_counts(numbers, wanted, app_dir):
    numbers({11: (100, 50, 3, 9.5), 12: (90, 50, 3, 9.5)})
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("INSERT INTO release_stats (id_release, dt_loaded, qty_want, qty_has) VALUES (11, '2020-01-01', 900, 1), (14, '2020-01-01', 900, 1)")
    found = wanted.records()

    assert [record["want"] for record in found["records"]] == [100, 90]
    assert found["unknown"] == 1


def test_a_record_that_few_want_does_not_count(numbers, wanted, client):
    from app_explorer.analytics.wanted import MIN_WANT

    numbers({11: (MIN_WANT, 50, 3, 9.5), 12: (MIN_WANT - 1, 1, 3, 9.5), 14: (0, 0, 0, None)})
    found = wanted.records()
    assert [record["id_release"] for record in found["records"]] == [11] and found["too_few"] == 2
    assert f"2 records that fewer than {MIN_WANT} people want do not count" in section(client)

    numbers({11: (1, 50, 3, 9.5), 12: (0, 1, 3, 9.5), 14: (0, 0, 0, None)})
    assert f"None of your records is wanted by {MIN_WANT} people or more" in section(client)


def test_the_page_says_the_numbers_and_what_is_not_for_sale(numbers, client):
    numbers({11: (1200, 100, 3, 9.5), 14: (60, 10, 0, None)})
    page = section(client)

    assert "For each one who has <b>First</b>, 12 people want it" in page
    assert "1,200 want it, 100 have it · 3 for sale from €9.50" in page
    assert "60 want it, 10 have it · none for sale" in page
    assert re.findall(r'href="/collection_item/(\d+)" class="queue"', page) == ["11", "14"]
    assert "Each figure is one person" in page
    assert "Of 1 record the last load has no numbers" in page


def test_a_round_number_has_no_decimals(numbers, client):
    numbers({11: (100, 50, 3, 9.5)})
    assert "2 people want it" in section(client)
    numbers({11: (125, 50, 3, 9.5)})
    assert "2.5 people want it" in section(client)


def test_a_price_has_its_currency(numbers, client, app_dir):
    numbers({11: (100, 50, 3, 9.5)}, currency="GBP")
    assert "from £9.50" in section(client)

    # Loaded before the currency was kept: that of the account
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE release_stats SET currency = NULL")
    assert "from €9.50" in section(client)


def test_a_record_that_is_there_twice_has_one_queue(numbers, wanted, app_dir):
    numbers({11: (100, 50, 3, 9.5)})
    DBStorage(str(app_dir / "collection.db")).execute_sql(
        "INSERT INTO collection_items SELECT * REPLACE (99 AS id_instance) FROM collection_items WHERE id_release = 11"
    )

    assert len(wanted.records()["records"]) == 1


@pytest.mark.parametrize(
    ("ratios", "people", "figures"),
    [([6, 0.5], 1, [6, 0.5]), ([20], 1, [20]), ([33, 4], 2, [16.5, 2]), ([900, 45], 50, [18, 0.9]), ([90000], 4500, [20]), ([], 1, [])],
)
def test_the_longest_queue_fits(app_dir, ratios, people, figures):
    from app_explorer.analytics import queues

    found = queues([{"ratio": ratio} for ratio in ratios])
    assert (found["people"], [record["figures"] for record in found["records"]]) == (people, figures)


def test_without_a_collection_there_is_nothing(numbers, client, app_dir):
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM collection_items")
    assert section(client) == ""
