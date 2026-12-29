"""Tests for what changed the value: the steps of the page Figures, from the price of each record."""

import datetime as dt
import math
import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def history(app_dir, load):
    """Puts loads in the history. Each is a day, the copies there were, as `instance: record`, and the
    prices found, as `record: amount`; and the currency when it is not the euro.
    """
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))

    def store(*loads):
        for table in ("collection_value", "collection_copies", "release_stats"):
            db.execute_sql(f"DELETE FROM {table}")
        for day, copies, prices, *currency in loads:
            code = currency[0] if currency else "EUR"
            db.execute_sql(f"INSERT INTO collection_value VALUES ('{day} 03:00:00', {len(copies)}, '€3.00', '€2.00', '€1.00')")
            for id_instance, id_release in copies.items():
                db.execute_sql(f"INSERT INTO collection_copies VALUES ('{day} 03:00:00', {id_instance}, {id_release}, '2020')")
            for id_release, amount in prices.items():
                values = "NULL, 0, 0, 0, 0, NULL" if amount is None else f"{amount}, 0, 0, 0, 0, '{code}'"
                db.execute_sql(f"INSERT INTO release_stats VALUES ({id_release}, '{day} 04:00:00', 1, {values})")

    return store


@pytest.fixture
def prices(app_dir):
    from app_explorer.analytics import Prices

    return Prices(file_db=str(app_dir / "collection.db"))


def steps(changed: dict) -> dict:
    """The amount and number of records of each step, after checking that they add up."""
    assert changed["then"] + sum(step["amount"] for step in changed["steps"]) == pytest.approx(changed["now"])
    return {step["key"]: (round(step["amount"], 2), step["qty"]) for step in changed["steps"]}


def section(client, query: str = "") -> str:
    """The part of the page about what changed, with the spaces as a browser shows them."""
    return re.sub(r"\s+", " ", client.get(f"/figures/value{query}").text.partition('id="changed"')[2])


ONE, TWO, THREE = "2026-01-04", "2026-01-11", "2026-01-18"


def test_every_kind_of_step_adds_up(history, prices):
    history(
        # 12 is there twice, 14 is not for sale yet, 15 will leave
        (ONE, {1: 11, 2: 12, 3: 12, 4: 14, 5: 15}, {11: 20, 12: 10, 14: None, 15: 7}),
        (TWO, {1: 11, 2: 12, 3: 12, 4: 14, 6: 16, 7: 17}, {11: 15, 12: 12, 14: 30, 16: 8, 17: None}),
    )
    changed = prices.changed()

    assert (changed["then"], changed["now"]) == (47, 77)
    assert steps(changed) == {"bought": (8, 1), "rose": (4, 2), "fell": (-5, 1), "left": (-7, 1), "first": (30, 1)}
    assert (changed["qty"], changed["without_price"]) == (6, 1)
    assert changed["steps"][2]["most"] == ("First", -5)


def test_what_you_bought_counts_from_its_first_price(history, prices):
    history((ONE, {1: 11}, {11: 5}), (TWO, {1: 11, 2: 12, 3: 14}, {11: 5, 12: 10}), (THREE, {1: 11, 2: 12, 3: 14}, {11: 5, 12: 13, 14: 4}))

    # That 12 rose after it came is no part of what was bought, and 14 had no price when it came
    assert steps(prices.changed("first")) == {"bought": (10, 1), "rose": (3, 1), "first": (4, 1)}


def test_what_came_and_left_in_between_changes_nothing(history, prices):
    history((ONE, {1: 11}, {11: 5}), (TWO, {1: 11, 2: 12}, {11: 5, 12: 10}), (THREE, {1: 11}, {11: 5}))

    assert steps(prices.changed("first")) == {}
    assert steps(prices.changed("last")) == {"left": (-10, 1)}


@pytest.mark.parametrize(
    ("found", "now"),
    [
        ([10], 10), ([10, 90], 90), ([10, 90, 12], 12), ([10, 11, 500], 11), ([10, 11, 500, 12], 12),
        # Not for sale: the last price stays, and does not make the odd one count twice
        ([10, None], 10), ([10, 11, 500, None, None], 11), ([None, None], None),
    ],
)
def test_a_price_is_the_middle_one_of_three(history, prices, found, now):
    days = [dt.date(2026, 1, 4) + dt.timedelta(weeks=i) for i in range(len(found))]
    history(*((day, {1: 11, 2: 12}, {11: amount, 12: 1}) for day, amount in zip(days, found, strict=True)))
    changed = prices.changed()

    assert changed["now"] == 1 + (now or 0)
    assert changed["without_price"] == (now is None)


def test_a_load_that_is_not_finished_does_not_count(history, prices, app_dir):
    history((ONE, {1: 11}, {11: 5}), (TWO, {1: 11}, {11: 6}), (THREE, {1: 11}, {11: 99}))
    # The copies are kept when all records are in
    DBStorage(str(app_dir / "collection.db")).execute_sql(f"DELETE FROM collection_copies WHERE dt_loaded >= '{THREE}'")

    assert prices.changed()["now"] == 6


def test_another_currency_begins_again(history, prices):
    before = [(ONE, {1: 11}, {11: 5}), (TWO, {1: 11}, {11: 6}, "GBP")]
    history(*before)
    changed = prices.changed()
    assert (changed["currency"], changed["now"], changed["periods"], changed["other_currency"]) == ("GBP", 6, [], 1)

    # Back again: what is in between is left out, also what was only there then
    history(before[0], (TWO, {1: 11, 2: 12}, {11: 6, 12: 3}, "GBP"), (THREE, {1: 11, 2: 12}, {11: 8, 12: 4}))
    changed = prices.changed()
    assert (changed["currency"], changed["other_currency"]) == ("EUR", 1)
    assert steps(changed) == {"bought": (4, 1), "rose": (3, 1)}


def test_the_periods(history, prices):
    def weekly(qty):
        return [(dt.date(2024, 1, 7) + dt.timedelta(weeks=i), {1: 11}, {11: 5 + i}) for i in range(qty)]

    history(*weekly(2))
    assert (prices.changed()["periods"], prices.changed()["chosen"]) == (["first"], "first")
    history(*weekly(3))
    assert (prices.changed()["periods"], prices.changed()["chosen"]) == (["last", "first"], "first")
    history(*weekly(60))
    changed = prices.changed("nonsense")
    assert (changed["periods"], changed["chosen"]) == (["last", "year", "first"], "year")
    assert (changed["until"] - changed["since"]).days == 364


def test_without_prices_there_is_nothing_to_compare(history, prices, client):
    history()
    assert prices.changed() is None and section(client) == ""

    # Loaded before the copies were kept
    history((ONE, {}, {11: 5}))
    assert prices.changed() is None and "From the next load on" in section(client)


def test_the_page_with_one_load(load, client):
    load(11, 12)
    page = section(client)

    assert "<b>€12.50</b>" in page and "From the next load on" in page
    assert "stairs-step" not in page and "<table" not in page
    assert "1 record has never been for sale" in page


def test_the_page_says_the_steps(history, client):
    history((ONE, {1: 11, 2: 12}, {11: 20, 12: 10}), (TWO, {1: 11, 2: 12, 3: 14}, {11: 15, 12: 10, 14: 8}))
    page = section(client)

    assert "<b>€3.00 more</b> than on 4 January 2026" in page
    assert "The largest step is what you bought: +€8.00" in page
    assert re.findall(r'class="stairs-step[^"]*" role="img" aria-label="([^"]+)"', page) == [
        "4 January 2026: €30.00",
        "Bought: +€8.00 · 1 record: Fourth",
        "Fell: −€5.00 · 1 record: First",
        "11 January 2026: €33.00",
    ]
    assert 'aria-label="Since when"' not in page


def test_the_page_shows_the_period_that_is_chosen(history, client):
    history(*((day, {1: 11}, {11: amount}) for day, amount in ((ONE, 5), (TWO, 9), (THREE, 9))))

    assert "<b>€4.00 more</b> than on 4 January 2026" in section(client)
    page = section(client, "?since=last")
    assert "as much as on 11 January 2026" in page and "stairs-step" not in page
    assert 'aria-current="true">Last load' in page


@pytest.mark.parametrize("amounts", [(0, 5), (5, 0.01), (5000, 5000.5, 4999), (3, 3), (10, 90, 12, 40)])
def test_the_stairs_stay_in_the_picture(history, prices, amounts):
    from app_explorer.analytics.prices import HEIGHT, stairs

    days = [dt.date(2026, 1, 4) + dt.timedelta(weeks=i) for i in range(len(amounts))]
    history(*((day, {1: 11, i + 2: 12}, {11: amount, 12: 1}) for i, (day, amount) in enumerate(zip(days, amounts, strict=True))))
    found = stairs(prices.changed("first"))

    level = found["then"]
    for step in found["steps"]:
        assert 0 <= step["bottom"] <= step["bottom"] + step["height"] <= HEIGHT
        # Each step starts where the one before it ends
        assert level == pytest.approx(step["bottom"] if step["amount"] > 0 else step["bottom"] + step["height"], abs=0.2)
        level = step["level"]
    assert level == pytest.approx(found["now"], abs=0.2)


def purchases(client, query: str = "") -> str:
    """The part of the page about the purchases, with the spaces as a browser shows them."""
    return re.sub(r"\s+", " ", client.get(f"/figures/value{query}").text.partition('id="purchases"')[2])


def test_the_balloons_start_at_the_first_price_after_adding(history, prices):
    from app_explorer.analytics import balloons

    history(
        (ONE, {1: 11, 4: 15}, {11: 20, 12: 99, 15: 5}),
        (TWO, {1: 11, 2: 12, 3: 14}, {11: 20, 12: 10, 14: None}),
        (THREE, {1: 11, 2: 12, 3: 14}, {11: 10, 12: None, 14: None}),
    )
    found = balloons(prices.changed("first"))

    # 11 has three prices, of which the middle one counts; 15 left; 14 was never for sale
    assert {item["id_release"]: (item["price_first"], item["price_now"], item["way"]) for item in found["items"]} == {
        11: (20, 20, "same"), 12: (10, 10, "same"),
    }
    assert (found["qty"], found["without_price"]) == (3, 1)


def test_twice_as_much_is_as_far_as_half_as_much(history, prices):
    from app_explorer.analytics import balloons

    history((ONE, {1: 11, 2: 12, 3: 14}, {11: 10, 12: 10, 14: 40}), (TWO, {1: 11, 2: 12, 3: 14}, {11: 20, 12: 5, 14: 40}))
    found = balloons(prices.changed())
    up, down, same = found["items"]

    assert (found["up"], found["down"], found["same"]) == (1, 1, 1)
    assert up["y"] - found["horizon"] == pytest.approx(found["horizon"] - down["y"]) and up["y"] > found["horizon"]
    assert same["y"] == found["horizon"]
    # The dearest one is the largest
    assert same["radius"] > up["radius"] > down["radius"]


def test_a_period_has_what_was_added_in_it(history, client):
    history((ONE, {1: 11}, {11: 5}), (TWO, {1: 11, 2: 12}, {11: 9, 12: 4}), (THREE, {1: 11, 2: 12, 3: 14}, {11: 9, 12: 4, 14: 8}))

    page = purchases(client)
    assert "Of your 3 records with a price, <b>1 gained</b>, <b>0 lost</b> and 2 stayed the same" in page
    assert re.findall(r'<a href="/collection_item/(\d+)" class="balloon', page) == ["11", "12", "14"]
    page = purchases(client, "?since=last")
    assert "Of the 1 record with a price that you added since 11 January 2026" in page
    assert re.findall(r'<a href="/collection_item/(\d+)" class="balloon', page) == ["14"]


def test_no_purchases_are_said_too(history, client):
    history(*((day, {1: 11}, {11: 5}) for day in (ONE, TWO, THREE)))
    assert "You added no records since 11 January 2026" in purchases(client, "?since=last")

    history((ONE, {1: 11}, {11: 5}), (TWO, {1: 11}, {11: 5}), (THREE, {1: 11, 2: 14}, {11: 5, 14: None}))
    page = purchases(client, "?since=last")
    assert "What you added since 11 January 2026 has no price yet" in page
    assert "1 record without a price is not in the picture" in page

    history((ONE, {1: 11}, {11: 5}))
    assert purchases(client) == ""


@pytest.mark.parametrize("qty", [1, 2, 24, 150, 1500])
@pytest.mark.parametrize("most", [1, 1.02, 7, 5000])
def test_the_balloons_stay_in_the_picture(app_dir, qty, most):
    from app_explorer.analytics import balloons

    start = dt.datetime(2026, 1, 4)
    copies = [
        {
            "id_instance": i, "id_release": i, "title": "A", "dt_first": start, "price_first": 10,
            "added": dt.date(2010, 1, 1) + dt.timedelta(days=i * 11 % 5000) if i % 9 else None,
            "price_now": 10 * most ** math.sin(i),
        }
        for i in range(qty)
    ]
    found = balloons({"copies": copies, "chosen": "first", "since": start})

    assert len(found["items"]) == qty
    for item in found["items"]:
        assert item["radius"] <= item["y"] <= found["height"] - item["radius"] and 0 < item["x"] < 100
    # In the order of adding, those without a date first
    added = [item["added"] or dt.date.min for item in found["items"]]
    assert added == sorted(added)
    places = [year["x"] * found["width"] / 100 for year in found["years"]]
    assert all(b - a >= 59 for a, b in zip(places, places[1:], strict=False))
    assert all(0 <= line["y"] <= found["height"] for line in found["lines"])
