"""Tests for what the collection is worth over time: the sound wave of the page Figures."""

import datetime as dt
import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def loads(app_dir, load):
    """Puts loads in the history, each a day, a number of records and the three amounts."""
    load(11, 12)
    db = DBStorage(str(app_dir / "collection.db"))

    def store(*rows):
        db.execute_sql("DELETE FROM collection_value")
        for day, qty, *amounts in rows:
            texts = ", ".join("NULL" if amount is None else f"'{amount}'" for amount in amounts)
            db.execute_sql(f"INSERT INTO collection_value (dt_loaded, qty_collection_items, amt_minimum, amt_median, amt_maximum) VALUES ('{day} 03:00:00', {qty}, {texts})")

    return store


def section(client) -> str:
    """The part of the page about the value, with the spaces as a browser shows them."""
    return re.sub(r"\s+", " ", client.get("/figures/value").text.partition('id="value"')[2])


@pytest.mark.parametrize(
    ("text", "read"),
    [
        ("€99,999.99", ("€", 99999.99)), ("$1,234,567.00", ("$", 1234567)), ("€0.00", ("€", 0)), ("£12", ("£", 12)),
        ("CA$1,250.50", ("CA$", 1250.5)), ("SEK\xa01,250.00", ("SEK", 1250)), ("¥12,345", ("¥", 12345)),
        ("", None), (None, None), ("€", None), ("1,234.00", None), ("€1.234,50", None), ("€12,34", None), ("€-5.00", None),
    ],
)
def test_an_amount_is_read(app_dir, text, read):
    from app_explorer.analytics.value import read_amount

    assert read_amount(text) == read


@pytest.mark.parametrize(
    ("amount", "currency", "text"),
    [(12.5, "€", "€12.50"), (99.999, "€", "€100"), (1234.5, "CA$", "CA$1,234"), (2500, "SEK", "SEK 2,500"), (0, "€", "€0.00")],
)
def test_an_amount_is_written(app_dir, amount, currency, text):
    from app_explorer.analytics import money

    assert money(amount, currency) == text


def test_one_load_has_only_the_amounts_of_now(load, client):
    load(11, 12)
    page = section(client)

    assert "About <b>€20.00</b>" in page and "between €10.00 and €30.00, for 2 records" in page
    assert "From the next load on" in page
    assert "wave-load" not in page and "<table" not in page


def test_without_a_load_there_is_no_value(loads, client):
    loads()

    assert section(client) == ""


def test_several_loads_say_what_changed(loads, client):
    loads(
        ("2026-03-01", 12, "€1,000.00", "€2,000.00", "€3,000.00"),
        ("2026-01-01", 10, "€900.00", "€1,800.00", "€2,900.00"),
        ("2026-02-01", 11, "€800.00", "€1,700.00", "€2,800.00"),
    )
    page = section(client)

    assert "About <b>€2,000</b> on 1 March 2026, between €1,000 and €3,000, for 12 records" in page
    assert "<b>€200 more</b> than on 1 January 2026, with 2 records more" in page
    about = re.findall(r'class="wave-load" role="img" aria-label="([^"]+)"', page)
    assert about[0] == "1 January 2026: €1,800, between €900 and €2,900 · 10 records"
    assert [text.partition(":")[0] for text in about] == ["1 January 2026", "1 February 2026", "1 March 2026"]
    # The table has the last load first
    assert re.findall(r"<tr><td>([^<]+)</td>", page) == ["1 March 2026", "1 February 2026", "1 January 2026"]


@pytest.mark.parametrize(
    ("qty", "middle", "says"),
    [
        (9, "€15.00", r"<b>€5.00 less</b> than on 1 January 2026, with 1 record fewer\."),
        (10, "€20.00", r"That is as much as on 1 January 2026, with as many records\."),
    ],
)
def test_less_and_the_same_are_said_too(loads, client, qty, middle, says):
    loads(("2026-01-01", 10, "€10.00", "€20.00", "€30.00"), ("2026-02-01", qty, "€10.00", middle, "€30.00"))

    assert re.search(says, section(client))


def test_another_currency_begins_again(loads, client):
    euros, pounds = ("€10.00", "€20.00", "€30.00"), ("£10.00", "£20.00", "£30.00")
    loads(("2026-01-01", 1, *euros), ("2026-02-01", 1, *euros), ("2026-03-01", 1, *pounds))
    page = section(client)
    assert "About <b>£20.00</b>" in page and "wave-load" not in page and "€" not in page
    assert "2 loads in another currency are not in the picture" in page

    # Back again, what was there is there again
    loads(("2026-01-01", 1, *euros), ("2026-02-01", 1, *pounds), ("2026-03-01", 1, *euros))
    page = section(client)
    assert page.count('class="wave-load"') == 2 and "£" not in page
    assert "1 load in another currency is not in the picture" in page


def test_a_load_that_cannot_be_read_is_counted_apart(loads, client):
    amounts = ("€10.00", "€20.00", "€30.00")
    loads(("2026-01-01", 1, *amounts), ("2026-02-01", 1, None, None, None), ("2026-03-01", 1, *amounts))
    page = section(client)

    assert page.count('class="wave-load"') == 2
    assert "Of 1 load the amounts cannot be read" in page


@pytest.mark.parametrize(
    ("setting", "written", "other"),
    [("GBP", "€", "GBP"), ("EUR", "€", None), ("SEK", "SEK", None), ("", "€", None), ("NOK", "€", None), ("EUR", None, None)],
)
def test_the_chosen_currency_is_compared_with_that_of_the_account(app_dir, setting, written, other):
    from app_explorer.currency import other_than_account

    assert other_than_account(setting, written) == other


def test_the_page_says_that_the_account_has_another_currency(loads, web, client, monkeypatch):
    loads(("2026-01-01", 1, "€10.00", "€20.00", "€30.00"))
    monkeypatch.setitem(web.config, "currency", "GBP")

    assert "You chose GBP for the prices of your records: this estimate stays in €" in section(client)


@pytest.mark.parametrize("days", [0, 1, 40, 200, 1200, 9000])
@pytest.mark.parametrize(("low", "high"), [(0, 0), (0.4, 0.9), (100, 100), (980, 1020), (1234, 98765)])
def test_the_wave_stays_in_the_picture(app_dir, days, low, high):
    from app_explorer.analytics.value import DATE, HEIGHT, MAX_AMOUNTS, MAX_DATES, wave

    start, qty = dt.datetime(2026, 1, 15), 9
    found = wave([
        {"at": start + dt.timedelta(days=days) * i / (qty - 1), "qty": i, "low": low, "middle": (low + high) / 2, "high": high}
        for i in range(qty)
    ])

    for load in found["loads"]:
        assert 0 <= load["bottom"] <= load["middle_y"] <= load["bottom"] + load["height"] <= HEIGHT
        assert load["left"] <= load["x"] <= load["left"] + load["width"] + 0.01
    assert sum(load["width"] for load in found["loads"]) == pytest.approx(100, abs=0.05)
    amounts = [line["amount"] for line in found["amounts"]]
    assert 2 <= len(amounts) <= MAX_AMOUNTS + 1 and amounts[0] <= low and amounts[-1] >= high
    assert 2 <= len(found["dates"]) <= MAX_DATES
    assert found["width"] >= len(found["dates"]) * DATE
