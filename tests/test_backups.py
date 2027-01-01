"""Tests for the backups: which stay, the room a load needs, and what the settings show of both."""

import datetime as dt
import re
import shutil
from types import SimpleNamespace

import pytest

from utils.backups import Backups
from utils.manage_db import in_words

NOW = dt.datetime(2027, 1, 1, 20, 0)
FROM_THE_APP = {"X-Groove-Atlas": "1"}


@pytest.fixture
def backups(tmp_path):
    return Backups(tmp_path, name="collection")


def make(backups: Backups, *moments: dt.datetime) -> None:
    for moment in moments:
        backups.path_at(moment).write_bytes(b"x" * 10)


def left(backups: Backups) -> list[dt.datetime]:
    return [backup.at for backup in backups.all()]


@pytest.mark.parametrize("days", [1, 7, 30], ids=["daily", "weekly", "monthly"])
def test_after_many_loads_the_last_ones_are_left(backups, days):
    loads = [NOW + dt.timedelta(days=days * number) for number in range(40)]
    for moment in loads:
        make(backups, moment)
        backups.clean(5)

    assert left(backups) == loads[:-6:-1]


def test_of_one_day_the_first_stays_and_the_newest_until_a_later_day(backups):
    yesterday = NOW - dt.timedelta(days=1)
    hours = [NOW - dt.timedelta(hours=hours) for hours in (3, 2, 1, 0)]
    for moment in (yesterday, *hours):
        make(backups, moment)
        backups.clean(2)
    assert left(backups) == [hours[-1], hours[0], yesterday]

    tomorrow = NOW + dt.timedelta(days=1)
    make(backups, tomorrow)
    backups.clean(2)

    assert left(backups) == [tomorrow, hours[0]]


def test_only_what_has_the_name_of_a_backup_goes(backups, tmp_path):
    others = ["notes.txt", "mine.db", "collection.db", "collection_old.db", "collection_20200101_200000.db.bak", "collection_20209999_200000.db"]
    others += ["my_collection_20200101_200000.db"]
    for name in others:
        (tmp_path / name).touch()
    (tmp_path / "collection_20200102_200000.db").mkdir()
    make(backups, NOW, dt.datetime(2020, 1, 1))

    backups.clean(1)

    assert {file.name for file in tmp_path.iterdir()} == {*others, "collection_20200102_200000.db", backups.path_at(NOW).name}


def test_without_a_folder_there_are_none(tmp_path):
    backups = Backups(tmp_path / "none", name="collection")
    backups.clean(1)
    assert backups.all() == []


def test_one_that_cannot_be_removed_stays_and_the_others_go(backups, monkeypatch):
    make(backups, *(NOW - dt.timedelta(days=days) for days in range(4)))
    stuck = backups.path_at(NOW - dt.timedelta(days=2))
    unlink = type(stuck).unlink

    def remove(file):
        if file == stuck:
            raise PermissionError("no")
        unlink(file)

    monkeypatch.setattr(type(stuck), "unlink", remove)
    backups.clean(1)

    assert left(backups) == [NOW, NOW - dt.timedelta(days=2)]


@pytest.mark.parametrize(
    ("size", "text"),
    [(0, "0 MB"), (12, "1 MB"), (267_000_000, "267 MB"), (999_600_000, "1.0 GB"), (1_335_000_000, "1.3 GB"), (196e9, "196 GB"), (2e12, "2,000 GB")],
)
def test_a_size_in_words(size, text):
    assert in_words(size) == text


@pytest.fixture
def folder(load, app_dir):
    """The folder with backups, with six old ones of six days, next to a collection that is loaded."""
    load(11)
    folder = app_dir / "backup"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    make(Backups(folder, name="collection"), *(dt.datetime(2026, 12, day, 20, 15) for day in range(1, 7)))
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


@pytest.fixture
def no_room(monkeypatch):
    """Leaves nothing free on the disk."""
    return lambda: monkeypatch.setattr("utils.manage_db.shutil.disk_usage", lambda path: SimpleNamespace(free=0))


@pytest.mark.parametrize(("setting", "stay"), [(None, 5), ("3", 3), ("7", 7), ("none", 7), ("0", 7), ("-1", 7), ("²", 7)])
def test_a_load_keeps_as_many_as_the_settings_say_and_all_with_a_mistake_in_them(load, folder, settings, setting, stay):
    settings(backups=setting)
    load(11)
    assert len(list(folder.iterdir())) == stay


def test_a_backup_that_fails_leaves_all_others(load, folder, monkeypatch, settings):
    settings(backups="3")
    before = sorted(folder.iterdir())

    def full_disk(source, target):
        raise OSError("No space left on device")

    monkeypatch.setattr("utils.manage_db.shutil.copyfile", full_disk)
    with pytest.raises(OSError):
        load(11)

    assert sorted(folder.glob("*.db")) == before


def test_without_room_a_load_does_not_begin_and_says_why(load, folder, app_dir, no_room, client, settings_page, monkeypatch):
    before = sorted(folder.iterdir())
    collection = (app_dir / "collection.db").read_bytes()
    said = []
    monkeypatch.setattr("app_explorer.tasks.say_no_room", said.append)
    no_room()

    with pytest.raises(Exception, match=r"too little room on the disk. A load needs \d+ MB, .* and 0 MB is free") as stopped:
        load(11, 12)

    assert type(stopped.value).__name__ == "NoRoomError"
    assert len(said) == 1
    assert sorted(folder.iterdir()) == before
    assert (app_dir / "collection.db").read_bytes() == collection
    assert not (app_dir / "collection_load.db").exists()

    # The page that followed it
    monkeypatch.setattr(settings_page.celery_app.backend, "get_task_meta", lambda id_: {"status": "FAILURE", "result": stopped.value})
    assert client.get("/check_task/x").json["failure"] == {"problem": str(stopped.value)}


def test_without_room_the_button_starts_none(folder, no_room, client, settings_page, monkeypatch):
    monkeypatch.setattr(settings_page, "celery_tasks_running", lambda: None)
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    no_room()

    answer = client.post("/discogs_etl", headers=FROM_THE_APP).json

    assert answer["task_id"] is None
    assert "too little room" in answer["problem"]
    page = client.get("/config/loading").text
    assert "There is too little room on the disk" in page
    assert "there is too little room for a load" in page


def test_a_first_load_and_one_that_goes_on_need_no_room(load, folder, app_dir, no_room, query):
    def stop(url):
        if "/releases/12" in url:
            raise ConnectionAbortedError

    with pytest.raises(ConnectionAbortedError):
        load(11, 12, before=stop)
    no_room()
    load(11, 12)
    assert len(query("SELECT id_release FROM release")) == 2

    (app_dir / "collection.db").unlink()
    load(11)
    assert len(query("SELECT id_release FROM release")) == 1


def test_what_is_left_of_an_earlier_copy_counts_as_room(folder, app_dir, no_room, settings_page):
    db = settings_page.ManageDB(settings_page.file_db)
    no_room()
    (app_dir / "collection_load_new.db").write_bytes(b"x" * 1000)

    assert db.room()["free"] == 1000


def part(client) -> str:
    page = client.get("/config/loading").text
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.search(r'<section id="backups">.*?</section>', page, re.S)[0]))


def test_the_settings_show_the_backups(folder, client):
    (folder / "notes.txt").touch()

    text = part(client)

    assert "Now 6 backups , together 1 MB" in text
    assert "free." in text
    assert re.search(r"6 December 2026, 20:15 the last 1 MB 5 December 2026, 20:15 1 MB", text), text


def test_the_settings_without_backups(folder, client):
    shutil.rmtree(folder)
    assert "There are none yet" in part(client)


def test_the_number_is_chosen_on_the_page(client, settings, app_dir):
    from app_explorer.settings import load_settings

    settings(backups=None)
    assert '<option selected>5</option>' in client.get("/config/loading").text

    page = client.post("/config/backups", data={"keep": "10"}, headers=FROM_THE_APP).text
    assert load_settings()["backups"] == "10"
    assert "<option selected>10</option>" in page

    assert "Choose one of the list." in client.post("/config/backups", data={"keep": "0"}, headers=FROM_THE_APP).text
    assert load_settings()["backups"] == "10"


def test_a_number_written_in_the_file_is_on_the_list(client, settings):
    settings(backups="7")
    page = client.get("/config/loading").text
    assert re.findall(r"<option[^>]*>(\d+)</option>", page[page.index('id="keep"') :]) == ["3", "5", "7", "10", "20"]
    assert "<option selected>7</option>" in page


def test_a_mistake_in_the_file_is_said(client, settings):
    settings(backups="many")
    page = client.get("/config/loading").text
    assert "No backup is removed:" in page
    assert "no backup is removed" in page
