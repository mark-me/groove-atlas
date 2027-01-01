"""The settings of the app: those of the installation, and those of its owner in settings.yml.

The owner's are in one file next to the database, so an update of the app leaves them alone. The
environment only gives them the first time, when there is no file yet.
"""

import os
import re
from collections.abc import Mapping
from pathlib import Path
from threading import Lock

import yaml
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from log_config import logging
from utils.whole_file import write_whole

logger = logging.getLogger(__name__)

# What is in settings.yml, with the remark that goes above it
REMARKS = {
    "url": "The address at which you open the app. Discogs sends you back to it",
    "password": "Asked for when you open the app. Nothing here: no login. Write a new one between quotes, and\n"
    "# the app replaces it by its hash, from which nobody can read it",
    "guest_password": "Who logs in with this one looks around, and changes nothing of yours. It needs a password above.\n"
    "# Nothing here: no guests. Write a new one between quotes, and the app replaces it by its hash",
    "discogs_consumer_key": "The key and secret of the app, from https://www.discogs.com/settings/developers",
    "discogs_consumer_secret": None,
    "currency": "The currency for the price of a record, such as EUR. Nothing here: the one of your Discogs account",
    "load_at": "When a load starts by itself: a day in English and a time, such as sunday 03:00 for every\n"
    "# week, or day 15 03:00 for every month, with a day from 1 to 28.\n"
    "# Nothing here: only when you start one",
    "ntfy_url": "The address of your topic at ntfy, for a message when a load is done or has stopped.\n"
    "# Nothing here: no messages",
    "places": "Where the app finds where your artists come from, and which of their albums are studio albums:\n"
    "# wikidata, which then gets their numbers at Discogs. Nothing here: neither is looked up",
    "backups": "How many backups of the collection stay, one for each day there was a load: a number between quotes,\n"
    "# such as '10'. Nothing here: 5",
}

# The settings that the file has the hash of
PASSWORDS = ("password", "guest_password")

# How many backups stay when the owner has not chosen, and what the page has to choose from
BACKUPS, BACKUPS_CHOICES = 5, (3, 5, 10, 20)

# The one source of places there is
WIKIDATA = "wikidata"

# The environment variables that the file is made from, the first time
FROM_ENVIRONMENT = {
    "GROOVE_ATLAS_URL": "url",
    "GROOVE_ATLAS_PASSWORD": "password",
    "GROOVE_ATLAS_NTFY_URL": "ntfy_url",
    "GROOVE_ATLAS_LOAD_AT": "load_at",
    "GROOVE_ATLAS_CURRENCY": "currency",
    "DISCOGS_CONSUMER_KEY": "discogs_consumer_key",
    "DISCOGS_CONSUMER_SECRET": "discogs_consumer_secret",
}

# How a password looks once it is a hash
HASH = re.compile(r"scrypt:\d+:\d+:\d+\$[^$]+\$[0-9a-f]+")

# What was read last, with which file that was, as each page asks for the settings
_last: tuple | None = None
# One change at a time, or the second would be made in what the first had not written yet
_saving = Lock()


class SettingsError(Exception):
    """The file with settings cannot be used. The text says why, with nothing of what is in the file."""


def load_installation() -> dict:
    """Reads what belongs to the installation, from the folder the app is started in.

    Returns:
        dict: What is in config.yml. REDIS_URL in the environment, or in a file .env, is used for
            both the broker and the results.
    """
    load_dotenv(".env")
    with open("src/config.yml") as file:
        installation = yaml.safe_load(file)
    if redis_url := os.environ.get("REDIS_URL"):
        installation["celery_broker_url"] = installation["celery_result_backend"] = redis_url
    return installation


def load_settings() -> dict:
    """Reads all settings, as they are in the file now.

    Returns:
        dict: Those of the installation and those of the owner. One that is not filled in is None,
            except the address of the app, and the passwords are hashes.

    Raises:
        SettingsError: If the file is not there, or something in it is wrong.
    """
    installation = load_installation()
    file = settings_file(installation)
    settings = _read(file)
    if any(settings[name] and not HASH.fullmatch(settings[name]) for name in PASSWORDS):
        settings = _hide_passwords(file, settings)
    return installation | settings | {"url": settings["url"] or installation["url"]}


def asks_wikidata(settings: Mapping) -> bool:
    """Whether the owner lets the app ask Wikidata, where the artists come from and what kind their albums are, and show it."""
    return settings["places"] == WIKIDATA


def backups_to_keep(settings: Mapping) -> int:
    """How many backups stay.

    Raises:
        ValueError: If the setting is no number from 1 on.
    """
    chosen = settings["backups"]
    if not chosen:
        return BACKUPS
    if not (chosen.isascii() and chosen.isdigit() and int(chosen) >= 1):
        raise ValueError(f"{chosen} is not a number from 1 on")
    return int(chosen)


def save_settings(**changes) -> None:
    """Changes some settings in the file, and leaves the others as they are.

    Args:
        **changes: The new values by name, None for a setting that is not used any more. The
            passwords come as they were typed, and are kept as a hash.

    Raises:
        SettingsError: If the file cannot be used.
        OSError: If it cannot be written. It is then as it was.
    """
    changes |= {name: generate_password_hash(changes[name]) for name in PASSWORDS if changes.get(name)}
    with _saving:
        # Also makes a hash of a password that was written there
        load_settings()
        file = settings_file(load_installation())
        _write(file, _read(file) | changes)


def settings_file(installation: dict) -> Path:
    """Where the file is: next to the database."""
    return Path(installation["db_file"]).parent / "settings.yml"


def make_settings_file() -> None:
    """Makes the file from the environment, when there is none: at the first start.

    When that does not work the app starts nevertheless, to say on its pages what is wrong.
    """
    installation = load_installation()
    file = settings_file(installation)
    if os.path.lexists(file):
        return
    settings = {name: installation.get(name) for name in REMARKS}
    settings |= {name: os.environ.get(variable) or settings[name] for variable, name in FROM_ENVIRONMENT.items()}
    if settings["password"]:
        settings["password"] = generate_password_hash(settings["password"])
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        # The web app and the worker start at once, and may both do this: what they write is the same
        _write(file, settings)
        logger.info(f"Made {file} from the environment, which is not used for these settings any more")
    except OSError as e:
        logger.error(f"Cannot make the file with settings: {e}")


def unused_variables() -> list:
    """The variables in the environment that have done their work, as the file has the settings."""
    return [variable for variable in FROM_ENVIRONMENT if os.environ.get(variable)]


def _which(file: Path) -> tuple:
    """What tells one version of the file from another."""
    about = file.stat()
    return str(file), about.st_ino, about.st_size, about.st_mtime_ns, about.st_ctime_ns


def _read(file: Path) -> dict:
    global _last
    try:
        # Before reading: a change in between is then seen the next time
        which = _which(file)
        if _last and _last[0] == which:
            return dict(_last[1])
        settings = _parse(file.read_bytes())
    except FileNotFoundError:
        raise SettingsError("The file is not there. When the app starts again, it makes a new one.") from None
    except OSError as e:
        raise SettingsError(f"The file cannot be opened: {e.strerror}.") from None
    _last = which, settings
    return dict(settings)


def _parse(content: bytes) -> dict:
    """Takes the settings from the content of the file.

    Nothing is guessed: a password with a mistake in its name would otherwise be no password.
    """
    try:
        node = yaml.compose(content, Loader=yaml.SafeLoader)
    except yaml.YAMLError as e:
        # Not the error itself, as that has a piece of the file in it
        mark = getattr(e, "problem_mark", None)
        raise SettingsError(f"{f'Line {mark.line + 1}' if mark else 'The file'} is not YAML.") from None
    if node is None:
        raise SettingsError("The file is empty.")
    if not isinstance(node, yaml.MappingNode):
        raise SettingsError("The file has to have a line for each setting, with its name, a colon and a space.")
    settings = dict.fromkeys(REMARKS)
    seen = set()
    for key, value in node.value:
        line = key.start_mark.line + 1
        if not isinstance(key, yaml.ScalarNode) or key.value not in REMARKS:
            raise SettingsError(f"Line {line} has a name that is not one of the settings.")
        if key.value in seen:
            raise SettingsError(f"Line {line} has {key.value} for the second time.")
        seen.add(key.value)
        if value.tag == "tag:yaml.org,2002:null":
            continue
        # A password 0123 would be read as the number 83
        if value.tag != "tag:yaml.org,2002:str":
            raise SettingsError(f"Line {line}: what comes after {key.value} has to be between quotes.")
        settings[key.value] = value.value or None
    _check_passwords(settings)
    return settings


def _check_passwords(settings: dict) -> None:
    """Refuses a file with a password for guests that would make them the owner."""
    if settings["guest_password"] and not settings["password"]:
        # Without one of the owner everybody would be the owner
        raise SettingsError("It has a guest_password and no password, so nobody would be a guest. Fill in both, or neither.")
    if settings["password"] and settings["guest_password"] == settings["password"]:
        raise SettingsError("password and guest_password are the same, so nobody would be a guest. Choose another for one of them.")


def _hide_passwords(file: Path, settings: dict) -> dict:
    """Replaces each password that was written in the file by its hash, there too."""
    global _last
    before = _last
    settings = settings | {name: generate_password_hash(settings[name]) for name in PASSWORDS if settings[name] and not HASH.fullmatch(settings[name])}
    try:
        # Someone may have saved the file again meanwhile. Then the next look does it
        if before and _which(file) == before[0]:
            _write(file, settings)
            _last = _which(file), dict(settings)
    except OSError as e:
        logger.warning(f"Cannot replace a password in the file with settings by its hash: {e}")
        # Or each look would give another hash, and end the logins
        _last = before and (before[0], dict(settings))
    return settings


def _write(file: Path, settings: dict) -> None:
    """Writes the whole file or nothing, for the user that the app runs as alone."""
    lines = ["# The settings of Groove Atlas. A change counts at once, without starting the app again.\n"]
    for name, remark in REMARKS.items():
        value = settings.get(name)
        lines.append(f"\n# {remark}\n" if remark else "")
        lines.append(yaml.safe_dump({name: value}, allow_unicode=True, width=float("inf")) if value else f"{name}:\n")
    write_whole(file, "".join(lines))
