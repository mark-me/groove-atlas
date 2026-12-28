"""Tests for the work of an artist at a glance. Artist 5 made what is in the list of the fake Discogs."""

import itertools
import random
import re

import fake_discogs
import pytest


@pytest.fixture
def chart(app_dir):
    from app_explorer.analytics import chart

    return chart


def release(year: int | None, has: int | None, owned: int | None = None, title: str = "Title") -> dict:
    return {"title": title, "year": year, "qty_has": has, "id_release_owned": owned}


def section(page: str) -> str:
    return page.partition('id="works"')[2].partition("</section>")[0]


def test_the_picture_and_the_list_hold_the_same_releases(load, client):
    load(14)

    page = client.get("/artist/5").text
    links = re.findall(r'<a href="([^"]+)"([^>]*)style="left', section(page))
    missing = page.partition('id="missing"')[2].partition("</section>")[0]

    # Two in the list of Discogs are the record that is there: any version counts
    assert [link for link, _ in links if link.startswith("/")] == ["/collection_item/14"] * 2
    assert all(("is-have" in rest) == link.startswith("/") for link, rest in links)
    assert sorted(link for link, _ in links if link.startswith("https")) == sorted(
        re.findall(r'href="(https://www\.discogs\.com/[^"]+)"', missing)
    )
    assert "Well known · 1990 · 5,000 people have it" in page


def test_time_goes_to_the_right_and_the_best_known_are_highest(chart):
    found = chart([release(1990, 10000), release(1970, 100), release(1980, 10), release(1980, None)])["releases"]

    assert [r["year"] for r in found] == [1970, 1980, 1980, 1990]
    assert found[0]["x"] < found[1]["x"] < found[3]["x"]
    heights = {r["qty_has"]: r["y"] for r in found}
    # Ten times as many is always the same step up
    assert abs((heights[10000] - heights[100]) - 2 * (heights[100] - heights[10])) <= 2
    assert heights[None] < heights[10]


@pytest.mark.parametrize("qty", [0, 1, 2])
def test_with_too_few_there_is_only_the_list(chart, qty):
    assert chart([release(1990 + i, 5) for i in range(qty)] + [release(None, 5)]) is None


def test_what_has_no_year_is_counted(load, client, chart, monkeypatch):
    rows = [row | {"year": 0 if row["id"] == 201 else 1990} for row in fake_discogs.DISCOGRAPHY]
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)

    part = section(client.get("/artist/5").text)

    assert "1 without a year is not in the picture" in part
    assert "Little known" not in part


def test_without_numbers_all_are_at_one_height_and_the_page_says_so(load, client, chart):
    found = chart([release(1970 + i, None) for i in range(5)])
    assert (found["has_numbers"], found["people"], len({r["y"] for r in found["releases"]})) == (False, [], 1)
    # A database from before the numbers were kept has no such column
    assert chart([{"title": "T", "year": 1990 + i, "id_release_owned": None} for i in range(3)])["has_numbers"] is False


@pytest.mark.parametrize(("qty", "years", "known"), [(3, 1, True), (30, 40, True), (500, 60, True), (200, 3, True), (60, 2, False)])
def test_nothing_is_on_top_of_another(chart, qty, years, known):
    dice = random.Random(qty)
    rows = [release(1960 + dice.randrange(years), int(10 ** dice.uniform(0, 5)) if known else None, title="A title that is long") for _ in range(qty)]
    found = chart(sorted(rows, key=lambda r: -(r["qty_has"] or 0)))

    size = 9 if found["is_many"] else 13
    circles = [(r["x"] / 100 * found["width"], r["y"]) for r in found["releases"]]
    assert len(circles) == qty
    assert all(0 < x < found["width"] and 0 < y < found["height"] for x, y in circles)
    for (x, y), (x2, y2) in itertools.combinations(circles, 2):
        assert abs(x - x2) >= size or abs(y - y2) >= size
    assert any(r["side"] for r in found["releases"]) or qty == 60


@pytest.mark.parametrize(("first", "last"), [(1990, 1990), (1990, 1993), (1967, 2001), (1901, 2026)])
def test_there_are_a_few_years_to_go_by(chart, first, last):
    found = chart([release(first, 5), release(last, 5), release(last, 50)])

    assert 1 <= len(found["years"]) <= 7
    assert all(first <= line["year"] <= last for line in found["years"])
