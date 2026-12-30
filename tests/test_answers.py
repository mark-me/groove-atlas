"""Tests for the file with the answers of Discogs, `answers.db`."""

import json
import shutil
import sqlite3
import zlib
from urllib.parse import urlsplit

import fake_discogs
import pytest
from discogs_client.client import Client
from discogs_client.exceptions import HTTPError
from discogs_client.fetchers import OAuth2Fetcher

ALL = (11, 12, 13, 14, 15, 16)
# The real one, as the fixture `load` takes its place
REQUEST = Client._request


@pytest.fixture
def file(app_dir):
    """Where the answers are. There is none before a test, nor after it."""
    file = app_dir / "answers.db"

    def clear() -> None:
        for path in app_dir.glob("answers.db*"):
            path.rmdir() if path.is_dir() else path.unlink()

    clear()
    yield file
    clear()


@pytest.fixture
def fetch(load, file, monkeypatch):
    """Loads as `load` does, with Discogs answering in bytes. Returns the addresses with their answers."""
    from app_explorer.tasks import discogs_etl

    def run(*collection: int, before=lambda url: None, instead: dict | None = None) -> dict:
        """`before` can make the load fail, `instead` has another content and status for a path."""
        given = {}

        def answer(self, client, method, url, **kwargs) -> tuple:
            before(url)
            if urlsplit(url).path in (instead or {}):
                return instead[urlsplit(url).path]
            try:
                content = json.dumps(fake_discogs.respond(url, collection)).encode()
            except HTTPError as e:
                return json.dumps({"message": e.args[0]}).encode(), e.status_code
            given[url] = content
            return content, 200

        monkeypatch.setattr(Client, "_request", REQUEST)
        monkeypatch.setattr(OAuth2Fetcher, "fetch", answer)
        monkeypatch.setattr("app_explorer.discogs_extractor.patience.time.sleep", lambda seconds: None)
        monkeypatch.setattr(discogs_etl, "update_state", lambda **state: None)
        discogs_etl.run()
        return given

    return run


def kept(file) -> dict:
    with sqlite3.connect(file) as con:
        return {address: zlib.decompress(content) for address, content in con.execute("SELECT address, content FROM answers")}


def test_every_answer_of_a_load_is_kept_as_it_came(fetch, file):
    given = fetch(*ALL)

    login = {url for url in given if "/oauth/" in url}
    assert len(login) == 1 and kept(file) == {url: content for url, content in given.items() if url not in login}
    paths = {urlsplit(url).path for url in kept(file)}
    assert {"/releases/12", "/artists/2", "/artists/2/releases", "/marketplace/stats/12", "/users/tester/collection/value"} <= paths


def test_the_last_answer_of_an_address_takes_the_place_of_the_one_before(fetch, file):
    fetch(12)
    path, new = "/marketplace/stats/12", json.dumps({"lowest_price": None, "num_for_sale": 9, "blocked_from_sale": False}).encode()
    before = kept(file)

    fetch(12, instead={path: (new, 200)})

    after = kept(file)
    assert set(after) == set(before)
    assert [content for url, content in after.items() if urlsplit(url).path == path] == [new]


@pytest.mark.parametrize("answer", [(b"<html>Busy</html>", 200), (b'{"message": "Busy"}', 503), (b'{"message": "Gone"}', 404)])
def test_what_is_no_answer_leaves_the_one_before(fetch, file, answer):
    fetch(11, 12)
    before = kept(file)

    fetch(11, 12, instead={"/artists/2/releases": answer, "/releases/12": answer})

    after = kept(file)
    assert {url for url in before if "/releases" in url} <= set(after)
    assert b"Busy" not in b"".join(after.values()) and b"Gone" not in b"".join(after.values())


def test_a_load_that_stops_has_lost_no_answer_and_goes_on(fetch, file, query):
    asked = []

    def stop(url: str) -> None:
        if urlsplit(url).path == "/releases/14":
            raise MemoryError
        asked.append(url)

    with pytest.raises(MemoryError):
        fetch(*ALL, before=stop)
    assert set(kept(file)) == {url for url in asked if "/oauth/" not in url}
    first = kept(file)

    fetch(*ALL)

    assert set(first) < set(kept(file))
    assert query("SELECT COUNT(*) FROM release") == [(len(ALL),)]


def test_what_a_killed_worker_leaves_has_every_answer(app_dir, file, tmp_path):
    from app_explorer.discogs_extractor.answers import Answers

    answers = Answers(file)
    for number in range(20):
        answers.keep(f"{fake_discogs.API}/releases/{number}", b'{"id": 1}')
    # Before it is closed
    for path in app_dir.glob("answers.db*"):
        shutil.copy(path, tmp_path)
    answers.close()

    assert len(kept(tmp_path / file.name)) == 20


def test_nothing_of_the_login_is_in_it(fetch, file, app_dir):
    secrets = app_dir / "secrets.yml"
    secrets.write_text("discogs:\n  key: key\n  name: Tester\n  secret: hidden-secret\n  token: hidden-token\n  user: tester\n")
    try:
        fetch(12)
    finally:
        secrets.unlink()

    everything = "".join(f"{url} {content.decode()}" for url, content in kept(file).items()).lower()
    for hidden in ("hidden", "oauth", "token", "secret", "consumer"):
        assert hidden not in everything


@pytest.mark.parametrize("damage", ["no database", "damaged inside"])
def test_a_damaged_file_makes_place_for_a_new_one(fetch, file, query, caplog, damage):
    fetch(11, 12)
    if damage == "no database":
        file.write_bytes(b"something else " * 1000)
    else:
        content = file.read_bytes()
        file.write_bytes(content[:4096] + b"\xff" * (len(content) - 4096))

    given = fetch(11, 12)

    assert set(kept(file)) == {url for url in given if "/oauth/" not in url}
    assert "answers.db is damaged" in caplog.text
    assert query("SELECT COUNT(*) FROM collection_items") == [(2,)]


def test_a_load_does_without_the_file(fetch, file, query, caplog):
    file.mkdir()

    fetch(11, 12)

    assert query("SELECT COUNT(*) FROM collection_items") == [(2,)]
    assert caplog.text.count("The answers of Discogs are not kept") == 1


def test_only_a_load_keeps_answers(fetch, file, app_dir):
    from app_explorer.discogs_extractor import Discogs

    fetch(12)
    file.unlink()
    # As the settings page has it
    discogs = Discogs(file_secrets=str(app_dir / "secrets.yml"), file_db=str(app_dir / "collection.db"), consumer_key="key", consumer_secret="secret")

    assert discogs.client_discogs._get(f"{fake_discogs.API}/releases/12")["id"] == 12

    assert not file.exists()


def test_the_log_says_how_large_it_is(fetch, file, caplog):
    caplog.set_level("INFO")

    fetch(12)

    assert f"Kept {len(kept(file))} answers of Discogs in " in caplog.text
