"""Tests for the load that starts by itself."""

import datetime as dt
import os
import shutil
import time
from contextlib import nullcontext
from unittest.mock import Mock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError
from test_loading import Stopped, stop_at

# A Sunday
SUNDAY = dt.datetime(2027, 1, 3, 3, 0)
WEEK = dt.timedelta(days=7)
MINUTE = dt.timedelta(minutes=1)


@pytest.mark.parametrize(
    "now, expected",
    [
        (SUNDAY - MINUTE, SUNDAY),
        (SUNDAY - dt.timedelta(days=6), SUNDAY),
        (SUNDAY, SUNDAY + WEEK),
        (SUNDAY + MINUTE, SUNDAY + WEEK),
    ],
)
def test_the_next_one_is_the_first_after_now(app_dir, now, expected):
    from app_explorer.schedule import next_load

    assert next_load("Sunday 3:00", now) == expected


@pytest.mark.parametrize(
    "moment, now, expected",
    [
        ("day 15 03:00", (2027, 1, 3, 3, 0), (2027, 1, 15, 3, 0)),
        ("Day 15 3:00", (2027, 1, 15, 2, 59), (2027, 1, 15, 3, 0)),
        ("day 15 03:00", (2027, 1, 15, 3, 0), (2027, 2, 15, 3, 0)),
        ("day 1 03:00", (2027, 1, 31, 12, 0), (2027, 2, 1, 3, 0)),
        ("day 28 03:00", (2027, 1, 28, 12, 0), (2027, 2, 28, 3, 0)),
        ("day 28 03:00", (2027, 2, 28, 12, 0), (2027, 3, 28, 3, 0)),
        ("day 28 03:00", (2027, 1, 31, 12, 0), (2027, 2, 28, 3, 0)),
        ("day 1 00:00", (2027, 12, 31, 23, 59), (2028, 1, 1, 0, 0)),
        ("day 01 00:00", (2027, 12, 1, 0, 0), (2028, 1, 1, 0, 0)),
    ],
)
def test_the_next_one_of_a_month_is_the_first_after_now(app_dir, moment, now, expected):
    from app_explorer.schedule import next_load

    assert next_load(moment, dt.datetime(*now)) == dt.datetime(*expected)


def test_each_month_has_every_day_that_can_be_chosen(app_dir):
    from app_explorer.schedule import DATES, next_load

    for date in DATES:
        now, starts = dt.datetime(2027, 1, 1), []
        for _ in range(24):
            now = next_load(f"day {date} 03:00", now)
            starts.append((now.year, now.month, now.day))
        assert starts == [(year, month, date) for year in (2027, 2028) for month in range(1, 13)]


@pytest.mark.parametrize("moment", [None, "", " "])
def test_it_is_off_without_a_moment(app_dir, moment):
    from app_explorer.schedule import next_load

    assert next_load(moment, SUNDAY) is None


@pytest.mark.parametrize("moment", ["sunday", "03:00", "zondag 03:00", "sunday 25:00", "sunday 3", "sunday 03:00 utc", "day 03:00", "day 0 03:00", "day -1 03:00", "day 29 03:00", "15 03:00", "day 15", "day x 03:00", "day 1 5 03:00"])
def test_a_moment_that_is_wrong_is_refused(app_dir, moment):
    from app_explorer.schedule import next_load

    with pytest.raises(ValueError, match="sunday 03:00"):
        next_load(moment, SUNDAY)


@pytest.fixture
def clock(load, settings, monkeypatch):
    """The clock of the worker: gives the tasks, the loads that were queued, and a way to set it."""
    from app_explorer import tasks

    settings(load_at="sunday 03:00")
    monkeypatch.setattr(tasks.Discogs, "check_user_tokens", lambda self: True)
    queued = []
    monkeypatch.setattr(tasks.discogs_etl, "delay", lambda state: queued.append(state))
    current = Mock(wraps=dt.datetime)
    monkeypatch.setattr(tasks, "dt", Mock(datetime=current, timedelta=dt.timedelta))

    def look(at: dt.datetime, planned: dt.datetime | None = SUNDAY):
        current.now = lambda: at
        return tasks.start_if_planned(planned)

    return Mock(tasks=tasks, queued=queued, look=look, current=current)


def test_a_load_starts_once_at_its_moment(load, settings_page, clock):
    load(11)

    assert clock.look(SUNDAY - MINUTE) == SUNDAY
    assert clock.queued == []
    planned = clock.look(SUNDAY + MINUTE / 2)
    assert planned == SUNDAY + WEEK
    clock.look(SUNDAY + MINUTE * 2, planned)
    assert clock.queued == [settings_page.ManageDB(settings_page.file_db).state()]


def test_a_load_starts_once_in_a_month(clock, settings):
    settings(load_at="day 15 03:00")
    moment, next_one = dt.datetime(2027, 1, 15, 3, 0), dt.datetime(2027, 2, 15, 3, 0)

    assert clock.look(moment - MINUTE, moment) == moment
    assert clock.queued == []
    assert clock.look(moment, moment) == next_one
    assert clock.look(moment + MINUTE, next_one) == next_one
    assert clock.queued == ["empty"]


@pytest.mark.parametrize("runs", [True, False])
def test_a_new_moment_starts_no_load_next_to_one_that_runs(settings_page, clock, settings, monkeypatch, runs):
    """The owner chooses another moment while a load runs, and that moment comes before it is done."""
    times = iter([SUNDAY - MINUTE * 3, SUNDAY - MINUTE * 3, SUNDAY - MINUTE * 2, SUNDAY - MINUTE * 2, *[SUNDAY] * 9])
    clock.current.now = lambda: next(times)
    looks = []

    def sleep(seconds):
        looks.append(list(clock.queued))
        settings(load_at="day 3 02:59")
        if len(looks) == 4:
            raise Stopped

    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=sleep))
    running = settings_page.ManageDB(settings_page.file_db).only_load() if runs else nullcontext()
    with running, pytest.raises(Stopped):
        clock.tasks._keep_looking()

    # Once, and only when no other one runs
    assert looks == [[], [], *[[] if runs else ["empty"]] * 2]


def test_a_moment_that_was_slept_through_waits_for_the_next_week(clock):
    assert clock.look(SUNDAY + dt.timedelta(hours=5)) == SUNDAY + WEEK
    assert clock.queued == []


def test_the_worker_starts_the_load_while_it_looks(clock, monkeypatch):
    times = iter([SUNDAY - MINUTE, SUNDAY - MINUTE, SUNDAY, SUNDAY, SUNDAY + MINUTE])
    clock.current.now = lambda: next(times)
    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=Mock(side_effect=[None, None, Stopped])))

    with pytest.raises(Stopped):
        clock.tasks._keep_looking()

    assert clock.queued == ["empty"]


def test_another_moment_counts_without_starting_the_worker_again(clock, settings, monkeypatch):
    monday = SUNDAY + dt.timedelta(days=1)
    # The first moment passes unnoticed: it is another one before that
    times = iter([SUNDAY - MINUTE * 2, SUNDAY - MINUTE * 2, SUNDAY - MINUTE, SUNDAY - MINUTE, SUNDAY, monday, monday])
    clock.current.now = lambda: next(times)
    looks = []

    def sleep(seconds):
        looks.append(list(clock.queued))
        if len(looks) == 1:
            settings(load_at="monday 03:00")
        if len(looks) == 4:
            raise Stopped

    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=sleep))
    with pytest.raises(Stopped):
        clock.tasks._keep_looking()

    assert looks == [[], [], [], ["empty"]]


def test_a_mistake_in_the_file_does_not_end_the_looking(clock, settings, app_dir, monkeypatch, caplog):
    file = app_dir / "settings.yml"
    good = file.read_text()
    file.write_text("pasword: sesame")
    times = iter([SUNDAY - MINUTE, SUNDAY - MINUTE, SUNDAY, SUNDAY])
    clock.current.now = lambda: next(times)

    def sleep(seconds):
        if clock.queued:
            raise Stopped
        file.write_text(good)

    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=sleep))
    with pytest.raises(Stopped):
        clock.tasks._keep_looking()

    assert clock.queued == ["empty"]
    assert "Line 1" in caplog.text and "sesame" not in caplog.text


def test_a_start_after_the_moment_does_not_make_up_for_it(clock, monkeypatch):
    clock.current.now = lambda: SUNDAY + MINUTE
    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=Mock(side_effect=[None, Stopped])))

    with pytest.raises(Stopped):
        clock.tasks._keep_looking()

    assert clock.queued == []


def test_a_load_that_cannot_be_queued_is_tried_again(clock, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(clock.tasks.discogs_etl, "delay", Mock(side_effect=RedisConnectionError))
        times = iter([SUNDAY - MINUTE, SUNDAY, SUNDAY + MINUTE, SUNDAY + MINUTE])
        clock.current.now = lambda: next(times)

        def redis_is_back(seconds):
            if clock.queued:
                raise Stopped
            patch.setattr(clock.tasks.discogs_etl, "delay", lambda state: clock.queued.append(state))

        patch.setattr(clock.tasks, "time", Mock(sleep=redis_is_back))
        with pytest.raises(Stopped):
            clock.tasks._keep_looking()

    assert clock.queued == ["empty"]


def test_no_second_load_starts_next_to_one_that_runs(load, settings_page, clock, monkeypatch):
    load(11)
    with settings_page.ManageDB(settings_page.file_db).only_load():
        assert clock.look(SUNDAY) == SUNDAY + WEEK

    running = Mock()
    running.name = "tasks.discogs_etl"
    monkeypatch.setattr(clock.tasks, "reserved_requests", [running])
    clock.look(SUNDAY)

    assert clock.queued == []


def test_a_load_that_failed_goes_on(load, query, settings_page, clock):
    with pytest.raises(Stopped):
        load(11, 12, before=stop_at("/releases/12"))
    assert settings_page.ManageDB(settings_page.file_db).failure()

    clock.look(SUNDAY)

    assert clock.queued == ["unfinished"]
    load(11, 12)
    assert query("SELECT id_release FROM collection_items ORDER BY 1") == [(11,), (12,)]


def test_an_interrupted_load_is_queued_once_and_gets_all_its_chances(load, app_dir, settings_page, clock, monkeypatch):
    load(11)
    shutil.copy(app_dir / "collection.db", app_dir / "collection_load.db")
    db = settings_page.ManageDB(settings_page.file_db)
    db.set_times_continued(3)
    times = iter([SUNDAY - MINUTE, SUNDAY, SUNDAY])
    clock.current.now = lambda: next(times)
    monkeypatch.setattr(clock.tasks, "time", Mock(sleep=Mock(side_effect=Stopped)))

    with pytest.raises(Stopped):
        clock.tasks._keep_looking()

    assert clock.queued == ["unfinished"]
    assert db.times_continued() == 0


def test_without_access_to_discogs_nothing_starts(clock, monkeypatch):
    monkeypatch.setattr(clock.tasks.Discogs, "check_user_tokens", lambda self: False)

    assert clock.look(SUNDAY) == SUNDAY + WEEK
    assert clock.queued == []


@pytest.mark.parametrize("moment", ["", "zondag 03:00"])
def test_the_worker_goes_on_without_a_moment_or_with_a_wrong_one(clock, settings, moment):
    settings(load_at=moment)

    assert clock.tasks._next_planned() is None
    assert clock.look(SUNDAY, planned=None) is None


@pytest.mark.parametrize(
    "moment, says",
    [
        ("sunday 03:00", "The next load starts by itself on Sunday "),
        ("day 15 03:00", " at 03:00."),
        ("zondag 03:00", "No load starts by itself"),
        (None, None),
    ],
)
def test_the_settings_page_says_when_the_next_one_is(settings_page, client, settings, monkeypatch, moment, says):
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    settings(load_at=moment)

    page = client.get("/config/loading").text

    assert says in page if says else "starts by itself" not in page


def test_the_moment_is_in_the_time_zone_of_the_owner(settings):
    from app_explorer import tasks

    settings(load_at="sunday 03:00")
    before = os.environ.get("TZ")
    moments = []
    try:
        for zone in ("Pacific/Auckland", "America/Los_Angeles"):
            os.environ["TZ"] = zone
            time.tzset()
            planned = tasks._next_planned()
            assert (planned.weekday(), planned.hour) == (6, 3)
            moments.append(planned.timestamp() % WEEK.total_seconds())
    finally:
        os.environ.pop("TZ") if before is None else os.environ.update(TZ=before)
        time.tzset()

    assert moments[0] != moments[1]
