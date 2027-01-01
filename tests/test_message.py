"""Tests for the message about how a load ended, with a server that takes what ntfy would."""

import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import Mock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

FAILED = "Loading your collection has stopped{}. Open the settings of the app to go on."


@pytest.fixture
def ntfy(settings):
    """The messages that were sent. Its `status` is what the server answers."""
    sent = Mock(texts=[], headers=[], status=200)

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            sent.texts.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
            sent.headers.append(self.headers)
            self.send_response(sent.status)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    settings(ntfy_url=f"http://:secret@127.0.0.1:{server.server_port}/topic")
    yield sent
    server.shutdown()
    server.server_close()


def fail(error):
    def before(url):
        if "/releases/12" in url:
            raise error

    return before


def test_a_load_that_is_done_sends_one_message(load, ntfy):
    load(11, 12)

    assert ntfy.texts == ["Your collection is loaded: 2 records."]
    assert ntfy.headers[0]["Title"] == "Groove Atlas"
    # An empty name with a token as the password, from the address
    assert ntfy.headers[0]["Authorization"] == "Basic OnNlY3JldA=="


def test_a_load_that_fails_sends_one_message_and_another_when_it_is_done(load, ntfy):
    with pytest.raises(ZeroDivisionError):
        load(11, 12, before=fail(ZeroDivisionError))
    assert ntfy.texts == [FAILED.format(" at record 2 of 2")]

    load(11, 12)
    assert ntfy.texts[1:] == ["Your collection is loaded: 2 records."]


def test_a_load_that_cannot_begin_says_so(load, ntfy, monkeypatch):
    load(11)
    monkeypatch.setattr("utils.manage_db.shutil.copyfile", Mock(side_effect=OSError("No space left on device")))

    with pytest.raises(OSError):
        load(11)

    assert ntfy.texts[1:] == [FAILED.format("")]


def test_a_load_that_goes_on_by_itself_says_nothing_until_it_waits(load, ntfy, app_dir, monkeypatch):
    from app_explorer import tasks

    with pytest.raises(RedisConnectionError):
        load(11, 12, before=fail(RedisConnectionError))
    monkeypatch.setattr(tasks.discogs_etl, "delay", lambda state: None)
    for _ in range(tasks.MAX_TIMES):
        tasks.go_on_if_interrupted()
    assert ntfy.texts == []

    for _ in range(3):
        tasks.go_on_if_interrupted()
    assert ntfy.texts == [FAILED.format("")]


def test_a_load_that_had_nothing_to_do_says_nothing(load, ntfy):
    from app_explorer.tasks import discogs_etl

    assert discogs_etl.run(state="something else") == {"skipped": True}
    assert ntfy.texts == []


def test_without_an_address_nothing_is_sent(load, monkeypatch):
    monkeypatch.setattr("app_explorer.message.requests.post", post := Mock())

    load(11)

    post.assert_not_called()


@pytest.mark.parametrize(
    "address, status",
    [
        (None, 403),
        (None, 301),
        ("http://:secret@127.0.0.1:1/topic", None),
        ("ntfy.sh/topic", None),
        ("http://[/topic", None),
        ("ftp://secret/topic", None),
    ],
)
def test_a_message_that_cannot_be_sent_does_not_change_the_load(load, query, ntfy, settings, caplog, address, status):
    ntfy.status = status
    if address:
        settings(ntfy_url=address)

    load(11)
    assert query("SELECT id_release FROM collection_items") == [(11,)]
    # The error of the load itself, not that of the message
    with pytest.raises(ZeroDivisionError):
        load(11, 12, before=fail(ZeroDivisionError))

    lines = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR and "Cannot send a message" in r.getMessage()]
    assert len(lines) == 2
    assert not any(secret in line for line in lines for secret in ("secret", "topic"))


def test_a_load_without_room_says_that_and_not_that_it_stopped(load, ntfy, monkeypatch):
    load(11)
    monkeypatch.setattr("utils.manage_db.shutil.disk_usage", lambda path: Mock(free=0))

    with pytest.raises(Exception, match="too little room"):
        load(11)

    assert ntfy.texts[1:] == ["Your collection is not loaded: there is too little room on the disk. The settings of the app say how much it needs."]
