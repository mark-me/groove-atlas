"""Tests for where the albums were recorded: what a load stores, what counts, and the pages."""

import pytest
from fake_discogs import COMPANIES, MASTERS
from test_loading import Stopped, stop_at

from db_operations import DBStorage

VAN_GELDER = (900, "Van Gelder Studio")
HANSA = (901, "Hansa Tonstudios (2)")


@pytest.fixture
def made_at(monkeypatch):
    """Says who did what for a release: (id, name), and what Discogs calls it."""

    def run(id_release: int, *rows: tuple) -> None:
        monkeypatch.setitem(COMPANIES, id_release, [(*company, role) for company, role in rows])

    return run


@pytest.fixture
def studios(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics import Studios

    return lambda: Studios(file_db=str(app_dir / "collection.db"))


def test_a_load_stores_the_companies_also_of_a_record_that_was_there(load, query, made_at):
    load(11, 12)
    assert query("SELECT * FROM release_companies") == []

    made_at(11, (VAN_GELDER, "Recorded At"), (HANSA, "Pressed By"))
    load(11, 12)
    load(11, 12)

    sql = "SELECT id_release, id_company, name_company, role FROM release_companies ORDER BY id_company"
    assert query(sql) == [(11, *VAN_GELDER, "Recorded At"), (11, *HANSA, "Pressed By")]


@pytest.mark.parametrize("address", ["/releases/13", "/marketplace/stats/12", "/marketplace/stats/13"])
def test_a_load_that_was_stopped_has_them_all(load, query, made_at, address):
    load(11, 12, 13)
    for id_release in (11, 12, 13):
        made_at(id_release, (VAN_GELDER, "Recorded At"), (HANSA, "Mixed At"))

    with pytest.raises(Stopped):
        load(11, 12, 13, before=stop_at(address))
    load(11, 12, 13)

    assert query("SELECT id_release, count(*) FROM release_companies GROUP BY ALL ORDER BY 1") == [(11, 2), (12, 2), (13, 2)]


def test_what_discogs_fails_to_give_keeps_the_studios_of_before(load, query, made_at):
    from discogs_client.exceptions import HTTPError

    made_at(12, (VAN_GELDER, "Recorded At"))
    load(11, 12)

    def fail(url):
        if "/releases/12" in url:
            raise HTTPError("Busy", 500)

    load(11, 12, before=fail)

    assert query("SELECT id_release, id_company FROM release_companies") == [(12, 900)]


def test_recorded_and_only_mixed_are_apart_and_an_album_counts_once(load, studios, made_at, monkeypatch):
    # Two pressings of one album, of which one says where it was mixed
    monkeypatch.setitem(MASTERS, 11, 77)
    monkeypatch.setitem(MASTERS, 12, 77)
    made_at(11, (VAN_GELDER, "Recorded At"), (VAN_GELDER, "Engineered At"))
    made_at(12, (VAN_GELDER, "Recorded At"), (VAN_GELDER, "Mixed At"), (HANSA, "Remixed At"))
    made_at(13, (VAN_GELDER, "Tracking At"), (HANSA, "Mastered At"))
    made_at(14, (VAN_GELDER, "Mixed At"))
    # Release 11 has no master at the made-up Discogs
    load(12, 13, 14, 11)
    db = DBStorage(studios().file_db)
    db.execute_sql("UPDATE release SET id_master = 77 WHERE id_release IN (11, 12)")
    db.execute_sql("UPDATE collection_items SET id_master = 77 WHERE id_release IN (11, 12)")

    found = studios().most()

    assert (found["qty"], found["qty_albums"], found["qty_all"]) == (1, 2, 3)
    [van_gelder] = found["most"]
    assert (van_gelder["qty"], van_gelder["qty_mixed"]) == (2, 1)
    page = studios().studio(900)
    assert ([one["id_release"] for one in page["recorded"]], [one["id_release"] for one in page["mixed"]]) == ([11, 13], [14])
    # Nothing was recorded at the other one, and what was only mastered there does not count
    assert [one["id_release"] for one in studios().studio(901)["mixed"]] == [11]
    # Each pressing has the studios of both
    for id_release in (11, 12):
        assert [(one["name"], one["is_recorded"], one["is_mixed"], one["qty"]) for one in studios().of_record(id_release)] == [
            ("Van Gelder Studio", True, True, 3), ("Hansa Tonstudios", False, True, 1),
        ]


def test_places_has_the_studios_without_wikidata(load, client, made_at, monkeypatch):
    for id_release in (11, 12):
        made_at(id_release, (VAN_GELDER, "Recorded At"), *(((950 + i, f"Room {i}"), "Recorded At") for i in range(13)))
    made_at(13, ((990, "Seen once"), "Recorded At"), (VAN_GELDER, "Mixed At"))
    load(11, 12, 13, 14)

    page = client.get("/places").text

    assert "15 studios and halls, on 3 of your 4 albums. Of the others" in page
    assert page.count('href="/studio/') == 12 and "Show all 14 with two albums or more" in page
    page = client.get("/places?studios=all").text
    assert page.count('href="/studio/') == 14 and "Show all" not in page and "Seen once" not in page
    assert "2 albums, 1 more mixed here" in page


def test_the_page_of_a_record_leads_to_its_studios(load, client, made_at):
    made_at(11, (HANSA, "Mixed At"), (VAN_GELDER, "Recorded At"))
    made_at(12, (HANSA, "Mixed At"))
    load(11, 12, 13)

    page = client.get("/collection_item/11").text
    assert "Where it was recorded" in page
    assert page.index('<a href="/studio/900">Van Gelder Studio</a><span>Recorded here · 1 album of yours') < page.index(
        '<a href="/studio/901">Hansa Tonstudios</a><span>Mixed here · 2 albums of yours'
    )
    assert "Where it was mixed" in client.get("/collection_item/12").text
    assert 'id="studios"' not in client.get("/collection_item/13").text

    page = client.get("/studio/900").text
    assert "1 album of yours was recorded here, from 1990." in page and 'href="/collection_item/11"' in page
    assert "Only mixed here" not in page
    assert "Mixed here" in client.get("/studio/901").text
    assert client.get("/studio/902").status_code == 404


def test_without_any_studio_the_page_says_so(load, client):
    load(11)

    assert "does not say for any of your albums where it was recorded" in client.get("/places").text


def test_before_the_next_load_the_pages_work_and_say_what_to_do(load, client, app_dir):
    load(11)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE release_companies")

    assert "The next load brings the studios" in client.get("/places").text
    assert 'id="studios"' not in client.get("/collection_item/11").text
    assert client.get("/studio/900").status_code == 404
