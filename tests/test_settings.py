"""Tests for the file with settings: how it comes to be, what is read from it, and what a mistake does."""

import re
import stat

import pytest
import yaml
from werkzeug.security import check_password_hash

VARIABLES = {
    "GROOVE_ATLAS_URL": "https://music.example.org",
    "GROOVE_ATLAS_PASSWORD": "sésame: '0'",
    "GROOVE_ATLAS_NTFY_URL": "https://:tk_x@ntfy.example.org/topic",
    "GROOVE_ATLAS_LOAD_AT": "sunday 03:00",
    "GROOVE_ATLAS_CURRENCY": "EUR",
    "DISCOGS_CONSUMER_KEY": "0123",
    "DISCOGS_CONSUMER_SECRET": "yes",
}


@pytest.fixture
def file(settings, app_dir):
    """The file; `settings` puts it back afterwards."""
    return app_dir / "settings.yml"


def read() -> dict:
    from app_explorer.settings import load_settings

    return load_settings()


def test_an_installation_that_updates_keeps_its_settings(file, monkeypatch):
    from app_explorer.settings import make_settings_file

    for variable, value in VARIABLES.items():
        monkeypatch.setenv(variable, value)
    file.unlink()
    make_settings_file()
    # From here on the environment does not count
    for variable in VARIABLES:
        monkeypatch.setenv(variable, "other")
    make_settings_file()

    settings = read()

    assert check_password_hash(settings["password"], VARIABLES["GROOVE_ATLAS_PASSWORD"])
    assert {name: settings[name] for name in ("url", "ntfy_url", "load_at", "currency", "discogs_consumer_key", "discogs_consumer_secret")} == {
        "url": "https://music.example.org", "ntfy_url": "https://:tk_x@ntfy.example.org/topic", "load_at": "sunday 03:00",
        "currency": "EUR", "discogs_consumer_key": "0123", "discogs_consumer_secret": "yes",
    }
    assert "sésame" not in file.read_text()
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    assert [left.name for left in file.parent.glob("settings.yml*")] == ["settings.yml"]


def test_a_new_installation_gets_a_file_with_every_setting(file, monkeypatch):
    from app_explorer.settings import REMARKS, make_settings_file

    for variable in VARIABLES:
        monkeypatch.delenv(variable, raising=False)
    file.unlink()
    make_settings_file()

    assert yaml.safe_load(file.read_text()) == dict.fromkeys(REMARKS) | {"url": "http://localhost:5000"}
    assert read()["password"] is None


def test_redis_stays_with_the_installation(settings, monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")

    assert read()["celery_broker_url"] == read()["celery_result_backend"] == "redis://redis:6379/0"


def test_a_password_that_was_written_in_the_file_becomes_a_hash_there(file, client):
    file.write_text("# mine\npassword: open sesame\ncurrency: EUR\n")

    assert client.get("/nowhere").status_code == 401
    hashed = yaml.safe_load(file.read_text())

    assert "sesame" not in file.read_text() and check_password_hash(hashed["password"], "open sesame")
    assert hashed["currency"] == "EUR"
    client.post("/login", data={"password": "open sesame"})
    assert client.get("/nowhere").status_code == 404
    # The hash itself opens nothing
    client.post("/logout")
    assert client.post("/login", data={"password": hashed["password"]}).status_code == 401


def test_a_password_keeps_working_when_the_file_cannot_be_written(file, client, monkeypatch):
    def refuse(*args):
        raise OSError("Read-only file system")

    monkeypatch.setattr("app_explorer.settings.os.replace", refuse)
    file.write_text("password: sesame\n")

    client.post("/login", data={"password": "sesame"})

    assert client.get("/nowhere").status_code == 404
    assert [left.name for left in file.parent.glob("settings.yml*")] == ["settings.yml"]


def test_taking_the_password_out_opens_the_app(file, client):
    file.write_text("password: sesame\n")
    assert client.get("/nowhere").status_code == 401

    file.write_text("currency:\n")
    assert client.get("/nowhere").status_code == 404


@pytest.mark.parametrize(
    ("content", "says"),
    [
        ("pasword: sesame", "Line 1 has a name"),
        ("currency: EUR\n sesame: [", "is not YAML"),
        ("password: 0123", "Line 1: what comes after password has to be between quotes"),
        ("currency: NO", "Line 1: what comes after currency has to be between quotes"),
        ("password: [sesame]", "Line 1: what comes after password"),
        ("password: sesame\npassword:\n", "Line 2 has password for the second time"),
        ("sesame", "a line for each setting"),
        ("- password: sesame", "a line for each setting"),
        ("<<: {password: sesame}", "Line 1 has a name"),
        ("# sesame", "The file is empty"),
        ("", "The file is empty"),
        (b"password: sesame\xff\x00", "is not YAML"),
        (None, "The file is not there"),
    ],
)
def test_a_file_that_cannot_be_used_opens_nothing_and_says_why(web, file, client, caplog, content, says):
    from app_explorer.login import WITHOUT_SETTINGS

    file.unlink() if content is None else file.write_bytes(content if isinstance(content, bytes) else content.encode())

    for rule in web.app.url_map.iter_rules():
        if rule.endpoint in WITHOUT_SETTINGS:
            continue
        address = re.sub(r"<[^>]+>", "1", rule.rule)
        answer = client.open(address, method="GET" if "GET" in rule.methods else "POST", headers={"X-Groove-Atlas": "1"})
        assert answer.status_code == 503 and says in answer.text, address
        assert "sesame" not in answer.text
    assert "sesame" not in caplog.text
    # It is left as it is
    assert content is None or file.read_bytes() == (content if isinstance(content, bytes) else content.encode())


def test_once_corrected_the_app_opens_again(file, client):
    file.write_text("pasword: sesame")
    assert client.get("/nowhere").status_code == 503

    file.write_text("password:\n")
    assert client.get("/nowhere").status_code == 404


def test_a_new_key_for_discogs_counts_at_once(settings_page, settings, client, monkeypatch):
    monkeypatch.setattr(settings_page.discogs.user_secrets_file, "read_secrets", lambda: {"token": "t", "secret": "s", "key": "new"})
    settings(discogs_consumer_key=None, discogs_consumer_secret=None)
    assert "no key to identify itself" in client.get("/config/discogs").text

    settings(discogs_consumer_key="new", discogs_consumer_secret="other")
    assert "The app has access to your account" in client.get("/config/discogs").text
    used = settings_page.discogs.client_discogs
    client.get("/config")
    # A login at Discogs that is under way keeps its client
    assert settings_page.discogs.client_discogs is used


def test_the_settings_page_names_what_can_be_removed_and_shows_no_value(settings, client, monkeypatch):
    for variable, value in VARIABLES.items():
        monkeypatch.setenv(variable, value)

    page = client.get("/config").text

    assert all(f"<code>{variable}</code>" in page for variable in VARIABLES)
    assert "tk_x" not in page
    for variable in VARIABLES:
        monkeypatch.delenv(variable)
    assert "can be removed" not in client.get("/config").text


def test_a_file_that_cannot_be_made_does_not_keep_the_app_from_starting(file, client, monkeypatch):
    from app_explorer.settings import make_settings_file

    def refuse(*args):
        raise OSError("Read-only file system")

    file.unlink()
    monkeypatch.setattr("app_explorer.settings.os.replace", refuse)
    make_settings_file()

    assert client.get("/nowhere").status_code == 503
