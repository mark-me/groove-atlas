"""Tests for loading a collection, from the answers of Discogs to the pages."""

import pytest
from fake_discogs import UNKNOWN_RELEASE


def test_a_load_fills_the_pages(load, client):
    load(11, 12, 13, 14, 15)

    for page in ("/artists", "/artists_all", "/collection_items", "/collection_items_all"):
        assert client.get(page).status_code == 200
    duo = client.get("/artist/1").text
    assert "Group members" in duo and "Bob" in duo
    assert "Offshoots" in duo and "Other Band" in duo
    record = client.get("/collection_item/12").text
    assert "Second" in record and "Two" in record


def test_similar_artists_share_genres_and_styles(load, client):
    load(11, 12, 13, 14, 15)

    similar = client.get("/artist/1").text.split("Similar artists")[1]

    assert "Other Band" in similar
    assert "Solo" not in similar


def test_a_second_load_adds_what_is_new_and_drops_what_is_gone(load, query):
    load(11, 12)
    load(12, 16)

    assert query("SELECT id_release FROM collection_items ORDER BY 1") == [(12,), (16,)]
    assert query("SELECT id_release, count(*) FROM release GROUP BY 1 ORDER BY 1") == [(11, 1), (12, 1), (16, 1)]
    assert query("SELECT count(*) FROM collection_value") == [(2,)]
    assert query("SELECT role FROM role ORDER BY 1") == [("Artwork",), ("Bass",), ("Guitar",), ("Written-By",)]


def test_a_release_that_discogs_does_not_have_does_not_end_the_load(load, query):
    load(11, UNKNOWN_RELEASE, 12)

    assert query("SELECT id_release FROM release ORDER BY 1") == [(11,), (12,)]


def test_a_collection_of_one_loads(load, query):
    load(14)

    assert query("SELECT name_artist, is_group FROM artist") == [("Solo", 0)]


def test_all_pages_of_an_artists_releases_are_read(load, query):
    load(11, 14)

    assert query("SELECT id_artist, count(*) FROM artist_masters GROUP BY 1 ORDER BY 1") == [(1, 2), (5, 7)]


def test_who_plays_counts_as_a_tie_and_who_wrote_or_drew_does_not(load, query):
    load(11, 12)

    assert query("SELECT role, as_edge FROM role ORDER BY 1") == [
        ("Artwork", 0),
        ("Bass", 1),
        ("Guitar", 1),
        ("Written-By", 0),
    ]


def test_an_artist_has_the_thumbnail_a_group_gives(load, query):
    load(11, 13)

    assert query("SELECT url_thumbnail FROM artist WHERE id_artist = 1") == [("thumb-1",)]


def test_a_load_that_fails_keeps_the_database(load, query, monkeypatch):
    load(11)
    monkeypatch.setattr("app_explorer.discogs_extractor.derive.DeriveRelease.process", lambda self: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        load(12)

    assert query("SELECT id_release FROM collection_items") == [(11,)]
    monkeypatch.undo()


def test_a_load_reports_its_progress(load):
    reported = load(11, 12)

    assert {"current": 2, "total": 2, "item": "Second"} in [
        state["meta"]["collection_items"] for state in reported
    ]


def test_the_state_of_a_finished_task_is_its_state(client, monkeypatch):
    class Done:
        state = "SUCCESS"
        result = {"status": "Task completed!"}

    monkeypatch.setattr("app_explorer.celery_config.celery_app.AsyncResult", lambda task_id: Done())

    assert client.get("/check_task/x").json["status"] == "SUCCESS"


def test_the_worker_listens_to_the_queue_of_the_load(app_dir):
    from app_explorer.celery_config import celery_app

    route = celery_app.amqp.router.route({}, "tasks.discogs_etl")

    assert route["queue"].name == celery_app.conf.task_default_queue


def test_the_pages_show_the_new_collection_right_after_a_load(load, client):
    load(11)
    assert "First" in client.get("/collection_items_all").text

    load(12)

    page = client.get("/collection_items_all").text
    assert "Second" in page and "First" not in page


def test_a_load_leaves_only_the_database_and_a_backup(load, app_dir):
    load(11)
    load(11)

    assert [file.name for file in app_dir.glob("collection*")] == ["collection.db"]
    assert list((app_dir / "backup").iterdir())
