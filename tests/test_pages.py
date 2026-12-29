"""Tests for the pages, the settings they use and the backups."""

import os
import re
import time
from types import SimpleNamespace

import pytest
from fake_discogs import UNKNOWN_RELEASE

from utils.backup_cleaner import BackupCleaner


def test_a_search_with_an_apostrophe_finds_the_artist(load, client):
    load(11, 13)

    page = client.get("/artists_search", query_string={"query": "o'neil"})

    assert "Ann O&#39;Neil" in page.text
    assert "The Duo" not in page.text


@pytest.mark.parametrize("page", ["/artists_search", "/collection_items_search"])
@pytest.mark.parametrize("text", ["nothing", "%", "' OR 1=1 --", ":x"])
def test_a_search_without_a_match_is_empty(load, client, page, text):
    load(11)

    answer = client.get(page, query_string={"query": text})

    assert answer.status_code == 200
    assert "card" not in answer.text


def test_a_collection_of_one_has_all_its_pages(load, client):
    load(14)

    for page in ("/artists", "/collection_items", "/artist/5", "/collection_item/14"):
        assert client.get(page).status_code == 200


def test_what_is_not_in_the_collection_is_not_found(load, client):
    load(11, UNKNOWN_RELEASE)

    for page in ("/artist/12345", "/collection_item/12345", f"/collection_item/{UNKNOWN_RELEASE}", "/x"):
        answer = client.get(page)
        assert answer.status_code == 404
        assert "Not found" in answer.text


@pytest.mark.parametrize("record, name", [(17, "Various"), (18, "Unknown artist")])
def test_an_artist_that_discogs_does_not_have_gets_a_name_and_no_link(load, client, record, name):
    load(14, record)

    for page in ("/collection_items_all", f"/collection_item/{record}"):
        text = client.get(page).text
        assert name in text
        assert "None" not in text
        assert "/artist/194" not in text and "/artist/900" not in text
    assert 'href="/artist/5"' in client.get("/collection_items_all").text


def test_an_artist_shows_genres_and_styles_and_a_picture_when_there_is_none(load, client):
    load(14)

    page = client.get("/artist/5").text

    assert "Electronic</span>" in page and "Ambient</span>" in page
    assert client.get("/static/images/default_artist.png").status_code == 200
    assert '<img src="/static/images/default_artist.png"' in page


@pytest.mark.parametrize(
    ("name", "plain"),
    [("Max (2)", "Max"), ("Max (2) & Ann (13)", "Max & Ann"), ("Sunn O)))", "Sunn O)))"), ("(Hed) P.E.", "(Hed) P.E."), (None, "?")],
)
def test_the_number_of_a_namesake_is_not_part_of_the_name(name, plain):
    from app_explorer.names import plain_name

    assert plain_name(name) == plain


def test_no_page_shows_the_number_of_a_namesake(load, client, app_dir):
    from db_operations import DBStorage

    load(11, 12, 13, 14)
    pages = (
        "/home_search?q=o", "/artists_all", "/artists_search?query=o", "/artist/1", "/artist/2", "/artist/3", "/artist/5", "/collection_items_all",
        "/collection_items_search?query=i", "/collection_item/13", "/discover", "/people", "/person/3", "/figures", "/figures/value", "/figures/rare", "/connections?artist=3",
    )
    before = [client.get(page).text for page in pages]
    for table in ("artist", "artist_masters", "release_credits", "release_track_artists"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"UPDATE {table} SET name_artist = name_artist || ' (2)'")

    for page, text in zip(pages, before):
        after = client.get(page).text
        assert " (2)" not in after, page
        # What is equal, such as artists that are as much alike, has no fixed order
        assert sorted(after.splitlines()) == sorted(text.splitlines()), page


def test_an_artist_without_a_primary_picture_is_there_with_another_one(load, client, app_dir):
    from db_operations import DBStorage

    load(11, 12, 13, 14)
    # In the lists and the search; as an artist, member, group, offshoot and similar artist; on a record
    pages = ("/artists", "/artists_all", "/artists_search?query=band", "/artist/1", "/artist/2", "/artist/3", "/collection_item/12")
    before = {page: client.get(page).text for page in pages}
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM artist_images WHERE type = 'primary'")

    for page, text in before.items():
        assert "primary.jpg" in text and "secondary.jpg" not in text
        answer = client.get(page)
        assert answer.status_code == 200
        assert "secondary.jpg" in answer.text
        # The five at random on /artists are all there are
        links = [sorted(set(re.findall(r'href="(/artist/\d+)"', t))) for t in (text, answer.text)]
        assert links[0] == links[1] != []


def test_without_a_collection_the_pages_go_to_the_settings(app_dir, client):
    (app_dir / "collection.db").unlink(missing_ok=True)

    for page in ("/", "/artists", "/collection_item/1", "/figures", "/figures/value", "/figures/rare"):
        assert client.get(page).location == "/config"
    assert not (app_dir / "collection.db").exists()


def test_the_files_for_installing_the_app_are_there(client):
    manifest = client.get("/manifest.json")

    assert manifest.mimetype == "application/manifest+json"
    for icon in manifest.json["icons"]:
        assert client.get("/" + icon["src"]).status_code == 200
    assert client.get("/service-worker.js").status_code == 200
    assert client.get("/offline.html").status_code == 200


def test_the_pictures_of_the_brand_are_there(load, client):
    # Only a compilation: without an artist for the sky, the first page has the banner
    load(17)

    pictures = set(re.findall(r'(?:src|href)="(/static/(?:icons|images)/[^"]+)"', client.get("/").text))

    assert {"/static/images/banner.svg", "/static/images/logo-on-dark.svg", "/static/icons/favicon.ico"} <= pictures
    for picture in pictures:
        assert client.get(picture).status_code == 200


def test_discogs_sends_the_user_back_to_the_address_of_the_settings(web, client, monkeypatch):
    asked = []
    monkeypatch.setitem(web.config, "url", "https://music.example.org/")
    monkeypatch.setattr(web.discogs, "check_user_tokens", lambda: False)
    monkeypatch.setattr(
        web.discogs, "request_user_access", lambda url_callback: asked.append(url_callback) or "https://login"
    )

    assert "https://login" in client.get("/config").text
    assert asked == ["https://music.example.org/receive-token"]


def test_the_settings_say_so_without_a_key_for_discogs(web, client, monkeypatch):
    monkeypatch.setattr(web.discogs, "consumer_key", None)

    assert "DISCOGS_CONSUMER_KEY" in client.get("/config").text


@pytest.mark.parametrize("address, task", [("/discogs_etl", "discogs_etl"), ("/simulate_etl", "simulate_etl")])
def test_only_the_app_itself_starts_a_load(web, client, monkeypatch, address, task):
    started = []
    monkeypatch.setattr(web, "celery_tasks_running", lambda: None)
    monkeypatch.setattr(getattr(web, task), "delay", lambda **_: started.append(task) or SimpleNamespace(id="1"))

    assert client.get(address).status_code == 405
    assert client.post(address, headers={"Origin": "https://elsewhere.example"}).status_code == 403
    assert started == []

    assert client.post(address, headers={"X-Groove-Atlas": "1"}).status_code in (200, 302)
    assert started == [task]


def test_the_worker_is_asked_over_a_new_connection_each_time(web, client, monkeypatch):
    used = []

    def broadcast(*args, connection=None, **kwargs):
        used.append(connection)
        return [{"worker": [{"id": "1", "name": "tasks.discogs_etl"}]}]

    monkeypatch.setattr(web.celery_app.control, "broadcast", broadcast)

    assert [client.get("/task_etl_id").json["task_id"] for _ in range(2)] == ["1", "1"]
    assert None not in used
    assert used[0] is not used[1]


def test_no_load_runs_when_the_worker_does_not_answer(web, client, monkeypatch):
    monkeypatch.setattr(web.celery_app.control, "broadcast", lambda *args, **kwargs: None)

    assert client.get("/task_etl_id").json["task_id"] is None


def test_the_environment_replaces_a_setting(app_dir, monkeypatch):
    from app_explorer.settings import load_settings

    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")
    monkeypatch.setenv("GROOVE_ATLAS_URL", "https://music.example.org")

    settings = load_settings()

    assert settings["celery_broker_url"] == settings["celery_result_backend"] == "redis://redis:6379/0"
    assert settings["url"] == "https://music.example.org"


def test_old_backups_go_and_recent_ones_and_other_files_stay(tmp_path):
    day = 24 * 3600
    for age in range(0, 800, 2):
        file = tmp_path / f"collection_{age:03}.db"
        file.touch()
        os.utime(file, (time.time() - age * day,) * 2)
    (tmp_path / "notes.txt").touch()
    os.utime(tmp_path / "notes.txt", (0, 0))

    BackupCleaner(dir_backup=str(tmp_path)).clean_old_backups()

    left = {file.name for file in tmp_path.iterdir()}
    assert {"collection_000.db", "collection_002.db", "collection_004.db", "notes.txt"} <= left
    assert 10 < len(left) < 40
