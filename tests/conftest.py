"""The app without Redis, Discogs or /data."""

import os
import sys
from pathlib import Path

import fake_discogs
import kombu
import pytest
import yaml
from discogs_client import Client
from fake_discogs import respond

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def app_dir(tmp_path_factory):
    """A folder to run the app from: it reads its configuration from the folder it starts in."""
    folder = tmp_path_factory.mktemp("app")
    (folder / "src").mkdir()
    config = yaml.safe_load((ROOT / "src" / "config.yml").read_text())
    config["db_file"] = str(folder / "collection.db")
    (folder / "src" / "config.yml").write_text(yaml.safe_dump(config))
    # All of src is that of the repository, besides its configuration
    for part in (ROOT / "src").iterdir():
        if part.name != "config.yml":
            (folder / "src" / part.name).symlink_to(part)
    before = os.getcwd()
    os.chdir(folder)
    with pytest.MonkeyPatch.context() as patch:
        # Importing the app waits for Redis
        patch.setattr(kombu.Connection, "ensure_connection", lambda *args, **kwargs: None)
        # Nor what the environment or a .env of whoever runs the tests says
        for name in ("GROOVE_ATLAS_URL", "GROOVE_ATLAS_PASSWORD", "GROOVE_ATLAS_NTFY_URL", "GROOVE_ATLAS_LOAD_AT", "GROOVE_ATLAS_CURRENCY", "REDIS_URL"):
            patch.delenv(name, raising=False)
        patch.setenv("DISCOGS_CONSUMER_KEY", "key")
        patch.setenv("DISCOGS_CONSUMER_SECRET", "secret")
        # The access to Discogs is at a fixed place, where the real one of whoever runs the tests can be
        patch.setattr(
            "utils.secrets_yaml.SecretsYAML._SecretsYAML__create_path",
            lambda self: setattr(self, "_file", str(folder / "secrets.yml")),
        )
        yield folder
    os.chdir(before)


@pytest.fixture
def load(app_dir, monkeypatch):
    """Loads a collection with these releases, as the worker does; returns the progress reported."""
    from app_explorer.tasks import discogs_etl

    def run(*collection: int, before=lambda url: None) -> list:
        """`before` gets each address that is asked for, and can make the load fail there."""
        reported = []

        def request(self, method, url, data=None):
            before(url)
            return respond(url, collection)

        monkeypatch.setattr(Client, "_request", request)
        monkeypatch.setattr(discogs_etl, "update_state", lambda **state: reported.append(state))
        discogs_etl.run()
        return reported

    for file in app_dir.glob("collection*"):
        file.unlink()
    of_guests = (f"{name}-guests.yml" for name in ("trip", "journey", "course"))
    for name in ("hidden.yml", "shopping.yml", "trip.yml", "sets.yml", "journey.yml", "course.yml", *of_guests):
        (app_dir / name).unlink(missing_ok=True)
    return run


@pytest.fixture
def records(load, monkeypatch):
    """Loads these records: id, artists, styles, and who plays drums on it."""

    def run(*rows: tuple) -> None:
        found = {id_: (f"Record {id_}", by, ["Rock"], styles, [(i, "Drums") for i in on]) for id_, by, styles, on in rows}
        everyone = {i for _, by, _, on in rows for i in (*by, *on)}
        made_up = {i: (f"Player {i}", [], [], [], 0) for i in everyone if i not in fake_discogs.ARTISTS}
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | made_up)
        monkeypatch.setattr(fake_discogs, "RELEASES", found)
        load(*found)

    return run


@pytest.fixture
def apart(monkeypatch):
    """The made-up records have a bass player, a label and the titles of their tracks in common. Here only what a test says."""
    release = fake_discogs._release

    def made(id_release: int) -> dict:
        data = release(id_release)
        data["tracklist"] = [{"position": "A1", "type_": "track", "title": f"Track of {id_release}", "duration": ""}]
        return data | {"labels": data["labels"] if id_release in fake_discogs.LABELS else []}

    monkeypatch.setattr(fake_discogs, "_release", made)


@pytest.fixture
def query(app_dir):
    """Runs a query on the database that the pages read."""
    from db_operations import DBStorage

    return lambda sql: DBStorage(str(app_dir / "collection.db")).read_sql(sql).rows()


@pytest.fixture
def settings(web, app_dir):
    """Changes settings in the file, as its owner would. Afterwards the file is as it was."""
    file = app_dir / "settings.yml"
    before = file.read_bytes()

    def change(**changed) -> None:
        file.write_text(yaml.safe_dump(yaml.safe_load(file.read_text()) | changed))

    yield change
    file.write_bytes(before)


@pytest.fixture
def web(app_dir):
    """The module with the routes; `app_explorer.app` by itself is the Flask app."""
    import app_explorer  # noqa: F401

    return sys.modules["app_explorer.app"]


@pytest.fixture
def settings_page(web):
    """The module with the settings, the access to Discogs and the start of a load."""
    from app_explorer import settings_page

    return settings_page


@pytest.fixture
def client(web):
    web.app.config["PROPAGATE_EXCEPTIONS"] = True
    return web.app.test_client()


@pytest.fixture
def wants(monkeypatch):
    """Puts versions on the wantlist: (release, master), with 0 for one without a master."""
    return lambda *rows: monkeypatch.setattr(fake_discogs, "WANTS", [fake_discogs._want(*row) for row in rows])
