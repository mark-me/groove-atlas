"""Tests for the collection through the years: the pictures of the page Figures."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def collection(app_dir, load):
    """Five records: a reissue, one that is there twice, one without a year and one of 1971 itself."""
    load(11, 12, 14, 17)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM artist_masters")
    db.execute_sql("UPDATE release SET id_master = NULL")
    db.execute_sql("UPDATE collection_items SET id_master = 0, date_added = '2020-01-01T00:00:00-08:00'")
    # The reissue is of an album that two artists have in their list, which counts it once
    db.execute_sql("UPDATE collection_items SET year_released = 2020, id_master = 900 WHERE id_release = 11")
    for id_artist in (1, 2):
        db.execute_sql(f"INSERT INTO artist_masters (id_artist, id_master, type, role, year) VALUES ({id_artist}, 900, 'master', 'Main', 1971)")
    db.execute_sql("UPDATE collection_items SET year_released = 1971 WHERE id_release = 12")
    db.execute_sql("UPDATE collection_items SET year_released = 1974 WHERE id_release = 14")
    db.execute_sql("INSERT INTO collection_items SELECT * REPLACE ('2023-06-01T00:00:00-07:00' AS date_added, 99999 AS id_instance) FROM collection_items WHERE id_release = 14")
    db.execute_sql("UPDATE collection_items SET year_released = 0 WHERE id_release = 17")


@pytest.fixture
def figures(app_dir):
    from app_explorer.analytics import Figures

    return Figures(file_db=str(app_dir / "collection.db"))


def shown(page: str) -> list:
    """The records below a picture."""
    return [int(id_) for id_ in re.findall(r'href="/collection_item/(\d+)"', page.partition('id="chosen"')[2])]


def test_the_years_of_the_music(collection, figures):
    music = figures.music()

    # The reissue counts for the album, the one that is there twice for two, and no year goes missing
    assert music["years"] == [
        {"year": 1971, "qty": 2}, {"year": 1972, "qty": 0}, {"year": 1973, "qty": 0}, {"year": 1974, "qty": 2},
    ]
    assert (music["of_pressing"], music["without_year"]) == (3, 1)


def test_the_years_of_adding(collection, figures):
    assert [(year["year"], year["qty"]) for year in figures.added()] == [(2020, 4), (2021, 0), (2022, 0), (2023, 1)]


def test_the_page_says_the_numbers(collection, client):
    page = client.get("/figures").text

    assert 'aria-label="1971: 2 records"' in page and 'aria-label="2023: 1 record"' in page
    assert 'aria-label="1972' not in page
    assert "Of 3 records only the year of the pressing is known" in page
    assert re.search(r'href="/figures\?music=0#chosen">1 record</a> without a year is not in the picture', page)
    assert 'id="chosen"' not in page


@pytest.mark.parametrize(
    ("query", "records"),
    [
        ("music=1971", [11, 12]), ("music=1974", [14, 14]), ("music=0", [17]), ("music=1972", []),
        ("added=2020", [11, 12, 14, 17]), ("added=2023", [14]), ("music=1971&added=2023", [11, 12]),
    ],
)
def test_a_year_shows_its_records(collection, client, query, records):
    page = client.get(f"/figures?{query}").text

    assert sorted(shown(page)) == records
    assert f"{len(records)} record{'' if len(records) == 1 else 's'}</h3>" in page


def test_what_is_no_year_shows_no_records(collection, client):
    page = client.get("/figures?music=then&added=")

    assert page.status_code == 200 and 'id="chosen"' not in page.text


def test_a_collection_without_any_year(collection, app_dir, client):
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM artist_masters")
    db.execute_sql("UPDATE collection_items SET year_released = 0, date_added = NULL")
    page = client.get("/figures").text

    assert "None of your records has a year" in page and 'id="added"' not in page
    assert "5 records</a> without a year are not in the picture" in page


def test_the_rays_go_round_with_the_clock(app_dir):
    from app_explorer.analytics.figures import INNER, NAMES, OUTER, rays

    for qty_years in (1, 2, 9, 44, 70, 130):
        years = [{"year": 1900 + i, "qty": (i * 7) % 5} for i in range(qty_years)]
        years[-1]["qty"] = 9
        found = rays(years)
        assert [ray["year"] for ray in found if ray["is_most"]] == [years[-1]["year"]]
        assert all((ray["path"] is None) == (ray["qty"] == 0) for ray in found)
        # From the top to the right, and the longest reaches the edge and no further
        first = found[0]
        assert first["x"] > 0 and first["y"] < 0
        lengths = [
            max((float(x) ** 2 + float(y) ** 2) ** 0.5 for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", ray["path"]))
            for ray in found if ray["path"]
        ]
        assert max(lengths) == pytest.approx(OUTER, abs=0.2) and min(lengths) > INNER
        # The years at the edge do not touch each other
        names = [(ray["name_x"], ray["name_y"]) for ray in found if ray["name_x"] is not None]
        assert all(abs(x**2 + y**2 - NAMES**2) < 100 for x, y in names)
        assert all(abs(a[0] - b[0]) > 40 or abs(a[1] - b[1]) > 18 for i, a in enumerate(names) for b in names[:i])
    assert rays([]) == []


@pytest.mark.parametrize(("query", "years"), [
    # The reissue has both, and what was pressed in the year of its music one
    ("music=1971", ["1971", "1971 · 2020 pressing"]),
    # Of these the year of the music is not known, so it is that of the pressing
    ("music=1974", ["1974", "1974"]),
    ("music=0", []),
    ("added=2020", ["1971", "1971 · 2020 pressing", "1974"]),
])
def test_a_cover_has_the_year_it_was_chosen_by(collection, client, query, years):
    page = client.get(f"/figures?{query}").text.partition('id="chosen"')[2]

    assert sorted(re.findall(r"<span>(\d{4}(?: · \d{4} pressing)?)", page)) == years


@pytest.mark.parametrize(("music", "pressing", "text"), [
    (1971, 2020, "1971 · 2020 pressing"), (1971, 1971, "1971"), (1971, None, "1971"), (1971, 0, "1971"),
    (None, 2020, "2020"), (0, 0, ""),
])
def test_the_two_years_are_written_in_one_way(client, music, pressing, text):
    macro = client.application.jinja_env.get_template("macro_cards.html").module.both_years

    assert str(macro(music, pressing)) == text


@pytest.mark.parametrize("address", ["/collection_item/11", "/figures/rare"])
def test_a_reissue_has_both_years(collection, app_dir, client, address):
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE release SET year = 2020 WHERE id_release = 11")
    db.execute_sql("UPDATE release_stats SET qty_want = 100, qty_has = 10")

    assert "1971 · 2020 pressing" in client.get(address).text
