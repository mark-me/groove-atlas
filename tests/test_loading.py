"""Tests for loading a collection, from the answers of Discogs to the pages."""

import json
import shutil
from pathlib import Path
from unittest.mock import Mock

import fake_discogs
import pytest
from celery.signals import worker_ready
from discogs_client.exceptions import HTTPError, MalformedResponseError
from fake_discogs import UNKNOWN_RELEASE
from redis.exceptions import ConnectionError as RedisConnectionError
from requests.exceptions import ConnectionError as RequestsConnectionError


def test_a_load_fills_the_pages(load, client):
    load(11, 12, 13, 14, 15)

    for page in ("/artists", "/collection_items"):
        assert client.get(page).status_code == 200
    duo = client.get("/artist/1").text
    assert "Group members" in duo and "Bob" in duo
    assert "Offshoots" in duo and "Other Band" in duo
    record = client.get("/collection_item/12").text
    assert "Second" in record and "Two" in record


def test_similar_artists_share_genres_and_styles(load, client):
    load(12, 14, 16)

    similar = client.get("/artist/7").text.split("Similar artists")[1]

    assert "Other Band" in similar
    assert "Solo" not in similar


def test_how_alike_two_artists_are_does_not_depend_on_how_many_styles_they_have(load, query, monkeypatch):
    many = [f"Style {i}" for i in range(12)]
    releases = dict(fake_discogs.RELEASES)
    # Artists 1 and 2 have the same twelve styles on two records each, 5 has three of them, 7 has none
    releases |= {
        2000: ("A", [1], ["Rock"], many[:8], []), 2001: ("B", [1], ["Jazz"], many[6:], []),
        2002: ("C", [2], ["Rock", "Jazz"], many, []), 2003: ("D", [2], ["Rock"], many[:1], []),
        2004: ("E", [5], ["Rock"], many[:3], []), 2005: ("F", [7], ["Folk"], None, []),
    }
    monkeypatch.setattr(fake_discogs, "RELEASES", releases)
    load(*range(2000, 2006))

    def alike(kind: str) -> dict:
        rows = query(f"SELECT id_artist, id_artist_1, similarity_jaccard FROM artist_similarity_{kind}s")
        assert len(rows) == 12  # Every pair, both ways round
        return {(a, b): value for a, b, value in rows}

    assert alike("style") == pytest.approx({
        (1, 2): 1, (2, 1): 1, (1, 5): 0.25, (5, 1): 0.25, (2, 5): 0.25, (5, 2): 0.25,
        (1, 7): 0, (7, 1): 0, (2, 7): 0, (7, 2): 0, (5, 7): 0, (7, 5): 0,
    })
    genres = alike("genre")
    assert (genres[1, 2], genres[1, 5], genres[1, 7]) == (1, 0.5, 0)


def test_an_artist_with_many_styles_has_similar_artists(load, client, monkeypatch):
    many = [f"Style {i}" for i in range(12)]
    artists, releases = dict(fake_discogs.ARTISTS), dict(fake_discogs.RELEASES)
    releases |= {2000: ("A", [1], ["Rock"], many, []), 2001: ("B", [5], ["Rock"], many, [])}
    # More who only share the genre, with one style that is their own
    for i in range(6):
        artists[100 + i] = (f"Player {i}", [], [], [], 0)
        releases[2002 + i] = (f"Record {i}", [100 + i], ["Rock"], [f"Other {i}"], [])
    monkeypatch.setattr(fake_discogs, "ARTISTS", artists)
    monkeypatch.setattr(fake_discogs, "RELEASES", releases)
    load(*range(2000, 2008))

    similar = client.get("/artist/1").text.split("Similar artists")[1]

    assert "Solo" in similar
    assert "Player" not in similar


def test_a_second_load_adds_what_is_new_and_drops_what_is_gone(load, query):
    load(11, 12)
    load(12, 16)

    assert query("SELECT id_release FROM collection_items ORDER BY 1") == [(12,), (16,)]
    assert query("SELECT id_release, count(*) FROM release GROUP BY 1 ORDER BY 1") == [(11, 1), (12, 1), (16, 1)]
    assert query("SELECT count(*) FROM collection_value") == [(2,)]


def test_a_release_that_discogs_does_not_have_does_not_end_the_load(load, query):
    load(11, UNKNOWN_RELEASE, 12)

    assert query("SELECT id_release FROM release ORDER BY 1") == [(11,), (12,)]


@pytest.mark.parametrize(
    "address, missing",
    [
        ("/releases/12", "release WHERE id_release = 12"),
        ("/marketplace/stats/12", "release_stats WHERE id_release = 12"),
        ("/artists/2", "artist WHERE id_artist = 2"),
        ("/artists/2/releases", "artist_masters WHERE id_artist = 2"),
    ],
)
def test_an_answer_that_cannot_be_read_does_not_end_the_load(load, query, address, missing):
    def error_page(url):
        if url.split("?")[0].endswith(address):
            raise MalformedResponseError(502, b"<html>Bad gateway")

    load(11, 12, 13, before=error_page)

    assert query("SELECT id_release FROM collection_items ORDER BY 1") == [(11,), (12,), (13,)]
    assert query("SELECT id_release FROM release WHERE id_release <> 12 ORDER BY 1") == [(11,), (13,)]
    assert query(f"SELECT count(*) FROM {missing}") == [(0,)]


@pytest.mark.parametrize(
    "error, stored",
    [
        (MalformedResponseError(200, b"<html>"), False),
        (HTTPError("Server error", 500), False),
        (HTTPError("Not found", 404), True),
    ],
)
@pytest.mark.parametrize("address", ["/artists/1/releases", "/artists/1/releases?page=2"])
def test_releases_that_discogs_failed_to_give_are_asked_for_again(load, query, address, error, stored):
    def fail(url):
        if address in url:
            raise error

    load(11, before=fail)
    assert query("SELECT count(*) FROM artist WHERE id_artist = 1") == [(int(stored),)]

    load(11)
    if not stored:
        assert query("SELECT count(*) FROM artist_masters WHERE id_artist = 1") == [(2,)]
    assert query("SELECT count(*) FROM artist WHERE id_artist = 1") == [(1,)]


def test_a_collection_of_one_loads(load, query):
    load(14)

    assert query("SELECT name_artist, is_group FROM artist") == [("Solo", 0)]


def test_all_pages_of_an_artists_releases_are_read(load, query):
    load(11, 14)

    assert query("SELECT id_artist, count(*) FROM artist_masters GROUP BY 1 ORDER BY 1") == [(1, 2), (5, 12)]


def test_who_plays_counts_as_a_tie_and_who_wrote_or_drew_does_not(load, query, monkeypatch):
    # Artists 3 and 4 have record 13, and are both in the credits of a record by artist 5, who knows neither
    title, artists, genres, styles, _ = fake_discogs.RELEASES[14]
    monkeypatch.setitem(
        fake_discogs.RELEASES, 14, (title, artists, genres, styles, [(3, "Guitar"), (4, "Artwork"), (4, "Written-By")])
    )
    load(13, 14)

    ties = query("SELECT id_artist_from, id_artist_to FROM artist_edge WHERE relation_type = 'credit' AND id_release = 14")
    assert ties == [(3, 5)]


def test_the_tables_that_no_page_reads_go_at_the_next_load(load, query, app_dir):
    from app_explorer.discogs_extractor.schema import UNUSED
    from db_operations import DBStorage, close_database
    from utils import ManageDB

    def there() -> list:
        return query(f"SELECT table_name FROM duckdb_tables() WHERE table_name IN {UNUSED}")

    def as_an_earlier_version(file_db: str):
        for table in UNUSED:
            DBStorage(file_db).execute_sql(f"CREATE TABLE {table} (id_artist BIGINT)")
        close_database(file_db)

    file_db = str(app_dir / "collection.db")
    load(11, 12)
    assert there() == []
    as_an_earlier_version(file_db)
    assert len(there()) == len(UNUSED)
    load(11, 12)
    assert there() == []

    # Also when an earlier version was stopped, and the load goes on in this one
    with pytest.raises(Stopped):
        load(11, 12, 13, before=stop_at("/releases/13"))
    as_an_earlier_version(ManageDB(file_db).path_load)
    load(11, 12, 13)
    assert there() == []
    assert query("SELECT id_release FROM release ORDER BY 1") == [(11,), (12,), (13,)]


def test_an_artist_has_the_thumbnail_a_group_gives(load, query):
    load(11, 13)

    assert query("SELECT url_thumbnail FROM artist WHERE id_artist = 1") == [("thumb-1",)]


def test_a_load_that_fails_keeps_the_database(load, query, monkeypatch):
    load(11)
    monkeypatch.setattr("app_explorer.discogs_extractor.derive.DeriveArtist.process", lambda self: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        load(12)

    assert query("SELECT id_release FROM collection_items") == [(11,)]
    monkeypatch.undo()


def test_a_load_reports_its_progress(load):
    reported = load(11, 12)

    told = [state["meta"] for state in reported]
    steps = [state["step"] for state in told]
    assert list(dict.fromkeys(steps)) == ["start", "value", "records", "pictures", "albums", "connections"]
    assert steps == sorted(steps, key=["start", "value", "records", "pictures", "albums", "connections"].index)
    assert (2, 2, "Second") in [(state["record"], state["total"], state["now"]) for state in told]
    assert "The Duo, releases, page 2 of 2" in [state["now"] for state in told]
    assert not any(state["continued"] for state in told)


def test_a_load_that_goes_on_says_so(load):
    with pytest.raises(Stopped):
        load(11, 12, before=stop_at("/releases/12"))

    assert all(state["meta"]["continued"] for state in load(11, 12))


def test_a_load_tells_what_it_has_loaded(load, app_dir):
    from app_explorer.tasks import discogs_etl

    load(11)
    result = discogs_etl.run()

    assert (result["records"], result["artists"]) == (1, 1)
    assert result["seconds"] >= 0


@pytest.fixture
def clock(monkeypatch):
    """A clock that only goes on when told to."""
    now = [0]
    monkeypatch.setattr("app_explorer.discogs_extractor.progress.time.monotonic", lambda: now[0])
    return lambda seconds: now.__setitem__(0, now[0] + seconds)


def test_the_time_left_follows_from_the_records_that_were_fetched(app_dir, clock):
    from app_explorer.discogs_extractor.progress import RECORDS_MIN, SECONDS, Progress

    progress = Progress(Mock(), continued=True)
    progress.step("records")
    for number in range(1, 101):
        progress.record(number, 200, "Loaded before the stop")
        progress.skip_record()
    for number in range(101, 101 + RECORDS_MIN):
        progress.record(number, 200, "New")
        assert progress.state["seconds_left"] is None
        clock(30)
    progress.record(101 + RECORDS_MIN, 200, "New")
    # And the connections, which come after the records
    assert progress.state["seconds_left"] == (100 - RECORDS_MIN) * 30 + SECONDS["connections"]

    # A failure of the network says nothing about the records to come
    progress.wait(True)
    clock(900)
    progress.wait(False)
    progress.record(102 + RECORDS_MIN, 200, "New")
    assert progress.state["seconds_left"] == (99 - RECORDS_MIN) * 30 + SECONDS["connections"]


def test_the_percentage_and_the_time_left_are_about_the_whole_load(app_dir, clock):
    """As long as the load of a real collection took, in which the records were about two thirds."""
    from app_explorer.discogs_extractor.progress import Progress

    task = Mock()
    progress = Progress(task)
    progress.plan(releases=50, pictures=200, albums=500)
    progress.step("records")
    for number in range(1, 1484):
        progress.record(number, 1483, "A record")
        clock(4)
    assert 0.6 < progress.state["share"] < 0.7
    assert progress.state["seconds_left"] > 50 * 40 + 200 * 2 + 500 * 2
    for step, qty, seconds in (("releases", 50, 40), ("pictures", 200, 2), ("albums", 500, 2)):
        progress.step(step)
        # Known at once, from what such a step usually takes
        assert progress.state["seconds_left"] >= qty * seconds
        before = progress.state["share"]
        for number in range(1, qty + 1):
            progress.artist(number, qty, "Someone")
            clock(seconds)
        assert progress.state["share"] > before
    progress.step("connections")

    shares = [call.kwargs["meta"]["share"] for call in task.update_state.call_args_list]
    assert shares == sorted(shares)
    assert 0.99 < shares[-1] < 1


def test_the_percentage_goes_forward_when_there_is_less_to_do(app_dir, clock):
    from app_explorer.discogs_extractor.progress import Progress

    task = Mock()
    progress = Progress(task)
    progress.plan(releases=0, pictures=200, albums=500)
    progress.step("records")
    for number in range(1, 101):
        progress.record(number, 100, "A record")
        # Slower and slower, so what was done seems less each time
        clock(number)
    before = progress.state["share"]
    # No pictures to fetch, and only a few albums
    progress.step("albums")
    progress.artist(1, 3, "An album")

    assert progress.state["share"] > before
    shares = [call.kwargs["meta"]["share"] for call in task.update_state.call_args_list]
    assert shares == sorted(shares)


def test_a_first_load_does_not_count_lists_to_refresh(load, monkeypatch):
    from app_explorer.discogs_extractor.progress import Progress

    planned = []
    monkeypatch.setattr(Progress, "plan", lambda self, **totals: planned.append(totals["releases"]))
    load(11)
    load(11)

    assert planned == [0, 1]


@pytest.mark.parametrize(
    "state, result, answer",
    [
        ("SUCCESS", {"records": 3}, {"status": "SUCCESS", "records": 3}),
        ("PROGRESS", {"step": "records"}, {"status": "PROGRESS", "step": "records"}),
        ("PENDING", None, {"status": "PENDING"}),
        ("REVOKED", ValueError("x"), {"status": "REVOKED"}),
        ("FAILURE", ValueError("x"), {"status": "FAILURE", "failure": {}}),
    ],
)
def test_the_page_hears_how_a_load_goes(load, settings_page, client, monkeypatch, state, result, answer):
    # Asked twice, the load could have ended in between
    look = Mock(side_effect=[{"status": state, "result": result}])
    monkeypatch.setattr(settings_page.celery_app.backend, "get_task_meta", look)

    assert client.get("/check_task/x").json == answer


def test_a_worker_that_was_stopped_is_not_a_load_that_failed(load, settings_page, client, monkeypatch, app_dir):
    load(11)
    task = {"status": "FAILURE", "result": RuntimeError("Worker exited prematurely")}
    monkeypatch.setattr(settings_page.celery_app.backend, "get_task_meta", lambda task_id: task)
    shutil.copy(app_dir / "collection.db", app_dir / "collection_load.db")

    assert client.get("/check_task/x").json == {"status": "FAILURE", "interrupted": True}


@pytest.mark.parametrize("error, no_answer", [(RequestsConnectionError, True), (ZeroDivisionError, False)])
def test_the_settings_say_where_a_load_failed(load, settings_page, client, monkeypatch, app_dir, error, no_answer):
    def fail(url):
        if "/releases/12" in url:
            raise error

    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    monkeypatch.setattr("app_explorer.discogs_extractor.patience.time.sleep", lambda seconds: None)
    with pytest.raises(error):
        load(11, 12, before=fail)

    failure = settings_page.ManageDB(settings_page.file_db).failure()
    # One of the two records is done, and most of the rest is still to come
    assert 0 < failure.pop("share") < 0.5
    assert failure == {"record": 2, "total": 2, "with_wikidata": False, "no_answer": no_answer}
    failure = settings_page.ManageDB(settings_page.file_db).failure()
    assert f"showLoads({json.dumps(failure, sort_keys=True)})" in client.get("/config").text

    # As an older version of the app left it
    (app_dir / "collection_load.failed").write_text("")
    assert "showLoads({})" in client.get("/config").text

    load(11, 12)
    assert "showLoads(null)" in client.get("/config").text


def test_a_made_up_load_reports_as_a_real_one(app_dir):
    from app_explorer.discogs_extractor.progress import Progress
    from app_explorer.task_simulator import TaskSimulator

    task = Mock()
    result = TaskSimulator(Progress(task), records=2, pause=0).start()

    assert result["records"] == 2
    assert task.update_state.call_args.kwargs["meta"]["step"] == "wikidata"


def test_the_worker_listens_to_the_queue_of_the_load(app_dir):
    from app_explorer.celery_config import celery_app

    route = celery_app.amqp.router.route({}, "tasks.discogs_etl")

    assert route["queue"].name == celery_app.conf.task_default_queue


def test_the_pages_show_the_new_collection_right_after_a_load(load, client):
    load(11)
    assert "First" in client.get("/collection_items").text

    load(12)

    page = client.get("/collection_items").text
    assert "Second" in page and "First" not in page


def test_a_load_leaves_only_the_database_and_a_backup(load, app_dir):
    load(11)
    load(11)

    assert sorted(file.name for file in app_dir.glob("collection*")) == [
        "collection.db",
        "collection_load.lock",
    ]
    assert list((app_dir / "backup").iterdir())


class Stopped(Exception):
    """What ends a load halfway in these tests."""


def stop_at(address: str, then=lambda: None):
    """Ends a load when it asks for this address."""

    def before(url):
        if address in url:
            then()
            raise Stopped

    return before


def everything(query) -> dict:
    """All that a load stores, but for the moment it did so."""
    from app_explorer.discogs_extractor.schema import TABLES

    return {
        table: sorted(query(f"SELECT COLUMNS(lambda c: c NOT LIKE 'dt_%') FROM {table}"), key=repr)
        for table in TABLES
    }


# In the middle of an artist, between two pages of releases, of a release, and in the list itself
@pytest.mark.parametrize(
    "address", ["/artists/3", "/artists/1/releases?page=2", "/releases/13", "/marketplace/stats/12", "/value"]
)
def test_a_load_that_was_stopped_goes_on_and_ends_as_if_it_was_not(load, query, app_dir, address):
    load(11, 12, 13, 14)
    whole = everything(query)
    for file in app_dir.glob("collection*"):
        file.unlink()

    with pytest.raises(Stopped):
        load(11, 12, 13, 14, before=stop_at(address))
    load(11, 12, 13, 14)

    assert everything(query) == whole


@pytest.mark.parametrize("table", ["release_videos", "release", "artist_groups", "artist"])
def test_what_was_stored_halfway_is_not_there_twice(load, query, app_dir, monkeypatch, table):
    from db_operations import DBStorage

    load(13, 12)
    whole = everything(query)
    for file in app_dir.glob("collection*"):
        file.unlink()
    store = DBStorage.store_append

    def store_until(self, df, name_table):
        if name_table == table:
            raise Stopped
        store(self, df, name_table)

    with monkeypatch.context() as patch:
        patch.setattr(DBStorage, "store_append", store_until)
        with pytest.raises(Stopped):
            load(13, 12)
    load(13, 12)

    assert everything(query) == whole


def test_a_load_that_goes_on_does_not_ask_again_for_what_it_has(load):
    asked = []
    with pytest.raises(Stopped):
        load(11, 12, 13, 14, before=stop_at("/releases/13"))

    load(11, 12, 13, 14, before=asked.append)

    assert any("/releases/13" in url for url in asked)
    assert not [url for url in asked if any(part in url for part in ("/releases/11", "/releases/12", "stats/11", "/artists/1", "/value"))]


def test_a_load_goes_on_after_the_worker_was_killed(load, query, app_dir, tmp_path):
    files = [app_dir / "collection_load.db", app_dir / "collection_load.db.wal"]

    def keep():
        for file in filter(lambda file: file.exists(), files):
            shutil.copy(file, tmp_path)

    with pytest.raises(Stopped):
        load(11, 12, 13, before=stop_at("/releases/13", then=keep))
    # As a killed worker leaves them: the last changes only in the .wal
    for file in files:
        file.unlink(missing_ok=True)
    assert (tmp_path / "collection_load.db.wal").exists()
    for file in tmp_path.iterdir():
        shutil.copy(file, app_dir)
    asked = []
    load(11, 12, 13, before=asked.append)

    assert query("SELECT id_release, count(*) FROM release GROUP BY 1 ORDER BY 1") == [(11, 1), (12, 1), (13, 1)]
    assert not [url for url in asked if "/releases/11" in url]


def test_a_load_that_failed_while_deriving_goes_on(load, query, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr("app_explorer.discogs_extractor.derive.DeriveArtistNetwork.process", lambda self: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            load(11, 13)

    load(11, 13)

    assert query("SELECT count(*) FROM artist_vertex")[0][0] > 0
    assert query("SELECT id_artist, count(*) FROM artist GROUP BY 1 HAVING count(*) > 1") == []


@pytest.mark.parametrize("content", [b"", b"not a database"])
def test_a_leftover_that_cannot_be_used_is_replaced(load, query, app_dir, content):
    (app_dir / "collection_load.db").write_bytes(content)

    load(11)

    assert query("SELECT id_release FROM release") == [(11,)]


@pytest.mark.parametrize("failing", ["create_backup", "create_load_copy"])
def test_a_load_that_stops_before_it_begins_does_not_cost_the_backup(load, app_dir, monkeypatch, failing):
    load(11)
    before = (app_dir / "collection.db").read_bytes()
    shutil.rmtree(app_dir / "backup", ignore_errors=True)

    with monkeypatch.context() as patch:
        patch.setattr(f"utils.manage_db.ManageDB.{failing}", Mock(side_effect=Stopped))
        with pytest.raises(Stopped):
            load(11, 12)
    load(11, 12)

    assert before in [file.read_bytes() for file in (app_dir / "backup").iterdir()]


def test_a_backup_that_fails_halfway_does_not_look_like_one(load, app_dir, monkeypatch):
    def full_disk(source, target):
        Path(target).write_bytes(b"half")
        raise OSError("No space left on device")

    load(11)
    shutil.rmtree(app_dir / "backup", ignore_errors=True)

    with monkeypatch.context() as patch:
        patch.setattr("utils.manage_db.shutil.copyfile", full_disk)
        with pytest.raises(OSError):
            load(11)

    assert not list((app_dir / "backup").glob("*.db"))
    load(11)
    assert [file.suffix for file in (app_dir / "backup").iterdir()] == [".db"]


@pytest.fixture
def started(app_dir, monkeypatch):
    """How many loads the start of the worker puts in the queue."""
    from app_explorer import tasks

    def start() -> int:
        queued = []
        monkeypatch.setattr(tasks.discogs_etl, "delay", lambda state: queued.append(state))
        # One look, without waiting for the next
        monkeypatch.setattr(tasks, "Thread", lambda target, daemon: Mock(start=target))
        monkeypatch.setattr(tasks, "time", Mock(sleep=Mock(side_effect=Stopped)))
        worker_ready.send(sender=None)
        return len(queued)

    return start


def test_an_interrupted_load_goes_on_when_the_worker_starts(load, started, app_dir):
    load(11)
    assert started() == 0

    # Nothing is told to a process that is killed, so all that is left is the copy
    shutil.copy(app_dir / "collection.db", app_dir / "collection_load.db")
    assert started() == 1

    load(11)
    assert started() == 0


def test_a_load_that_failed_waits_for_its_owner(load, started):
    def redis_is_gone(url):
        raise RedisConnectionError

    with pytest.raises(Stopped):
        load(11, 12, before=stop_at("/releases/12"))
    assert started() == 0

    # Its owner went on with it, and then everything stopped: Redis a moment before the app
    with pytest.raises(RedisConnectionError):
        load(11, 12, before=redis_is_gone)
    assert started() == 1


@pytest.fixture
def cut_off(load, app_dir, monkeypatch):
    """A load that was cut off; gives the tasks, and how many loads were put in the queue."""
    from app_explorer import tasks

    load(11)
    shutil.copy(app_dir / "collection.db", app_dir / "collection_load.db")
    queued = []
    monkeypatch.setattr(tasks.discogs_etl, "delay", lambda state: queued.append(state))
    return tasks, queued


def test_a_load_goes_on_while_the_worker_lives_but_not_forever(cut_off, settings_page):
    tasks, queued = cut_off
    for _ in range(tasks.MAX_TIMES + 3):
        # Nothing is remembered in the worker, which may have been stopped as well
        tasks.go_on_if_interrupted()

    assert queued == ["unfinished"] * tasks.MAX_TIMES
    # Now it waits for its owner, and the page says so
    assert settings_page.ManageDB(settings_page.file_db).failure() == {}


@pytest.mark.parametrize("by", ["finishing", "its owner"])
def test_a_load_gets_all_its_chances_again(cut_off, settings_page, client, monkeypatch, by):
    tasks, _ = cut_off
    db = settings_page.ManageDB(settings_page.file_db)
    tasks.go_on_if_interrupted()
    assert db.times_continued() == 1

    if by == "finishing":
        tasks.discogs_etl.run(state="unfinished")
    else:
        monkeypatch.setattr(settings_page, "celery_tasks_running", lambda: None)
        monkeypatch.setattr(settings_page.discogs_etl, "delay", lambda state: Mock(id=state))
        assert client.post("/discogs_etl", headers={"X-Groove-Atlas": "1"}).json["task_id"] == "unfinished"

    assert db.times_continued() == 0


def test_a_load_that_runs_is_not_an_interrupted_one(cut_off, settings_page, monkeypatch):
    tasks, queued = cut_off
    db = settings_page.ManageDB(settings_page.file_db)
    db.set_times_continued(tasks.MAX_TIMES)
    # In a process that this worker does not know
    with db.only_load():
        tasks.go_on_if_interrupted()
    # And in one of its own
    running = Mock()
    running.name = "tasks.discogs_etl"
    monkeypatch.setattr(tasks, "reserved_requests", [running])
    tasks.go_on_if_interrupted()

    assert queued == []
    assert db.failure() is None


@pytest.mark.parametrize("error", [RedisConnectionError, OSError("No space left on device")])
def test_looking_goes_on_after_any_error(cut_off, monkeypatch, error):
    tasks, _ = cut_off
    monkeypatch.setattr(tasks, "time", Mock(sleep=Mock(side_effect=[None, Stopped])))
    monkeypatch.setattr(tasks, "go_on_if_interrupted", looks := Mock(side_effect=[error, None]))

    with pytest.raises(Stopped):
        tasks._keep_looking()

    assert looks.call_count == 2


def test_a_load_that_was_asked_for_twice_runs_once(load, query, settings_page):
    from app_explorer.tasks import discogs_etl

    db = settings_page.ManageDB(settings_page.file_db)
    # The first load ever, and a later one
    for loads, before in enumerate(["empty", None], start=1):
        state = db.state()
        assert before in (None, state)
        load(11) if loads == 1 else discogs_etl.run(state=state)
        assert discogs_etl.run(state=state) == {"skipped": True}
        assert query("SELECT count(*) FROM collection_value") == [(loads,)]

    # The first one failed, and waits for its owner
    state = db.state()
    with pytest.raises(Stopped):
        load(11, 12, before=stop_at("/releases/12"))
    assert discogs_etl.run(state=state) == {"skipped": True}
    assert db.failure()


def test_a_second_load_at_the_same_time_does_nothing(load, settings_page):
    from app_explorer.tasks import discogs_etl

    load(11)
    with settings_page.ManageDB(settings_page.file_db).only_load() as is_only:
        assert is_only
        assert discogs_etl.run() == {"skipped": True}

    assert discogs_etl.run()["records"] == 1


def test_a_new_load_asks_for_each_record_again(load, query):
    load(11)
    load(11)

    assert query("SELECT count(*) FROM release_stats") == query("SELECT count(*) FROM collection_value") == [(2,)]


def test_the_settings_offer_to_go_on_after_a_load_that_did_not_finish(load, settings_page, client, monkeypatch):
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    load(11)
    assert ">Load now<" in client.get("/config").text

    with pytest.raises(Stopped):
        load(11, 12, before=stop_at("/releases/12"))

    page = client.get("/config").text
    assert ">Continue<" in page and "did not finish" in page


def test_joins_do_not_hand_filters_to_a_scan(load, query):
    """It makes DuckDB fail now and then; see `CONFIG` in `db_operations.db`."""
    load(11)

    assert query("SELECT current_setting('disabled_optimizers')") == [("join_filter_pushdown",)]


def test_each_load_gets_a_process_of_its_own(app_dir):
    from app_explorer.celery_config import celery_app

    assert celery_app.conf.worker_max_tasks_per_child == 1
