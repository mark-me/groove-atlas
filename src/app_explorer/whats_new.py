"""What is new, after an update: whether the owner has seen it, which version that was, and where the text is.

The text is that of the changelog, which the image carries with the user guide. `static/whats_new.js` takes it from there.
"""

import functools
import os
from pathlib import Path

import yaml
from flask import Blueprint, abort, current_app, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from app_explorer.load_version import number, version_of_load
from app_explorer.login import is_guest
from app_explorer.settings import load_installation
from log_config import logging
from utils.whole_file import write_whole

logger = logging.getLogger(__name__)

blueprint = Blueprint("whats_new", __name__)

ON_THE_WEB = "https://mark-me.github.io/groove-atlas/project/changelog/"
REMARK = "# The version of the app of which the owner has seen what is new. Take the line out to see that of the newest again.\n"


def _file(file_db: str) -> Path:
    return Path(file_db).parent / "seen.yml"


@functools.lru_cache(maxsize=8)
def _say_once(text: str) -> None:
    # Each page would say it again
    logger.warning(text)


def _seen(file_db: str) -> str | None:
    """The version that was seen, None when nobody knows.

    Raises:
        OSError: If the file cannot be read.
        ValueError: If there is something else in it.
    """
    try:
        kept = yaml.safe_load(_file(file_db).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except yaml.YAMLError:
        raise ValueError("it is not YAML") from None
    if kept is None:
        return None
    version = kept.get("version") if isinstance(kept, dict) else None
    if number(version) is None:
        raise ValueError("it needs a version, such as 0.24.0")
    return version


def remember_first(file_db: str, version: str) -> None:
    """At the start of the app: a first installation has seen all there is, as everything in it is new.

    Args:
        file_db (str): The database. Without one this is a first installation.
        version (str): The version that runs.
    """
    if number(version) and not Path(file_db).exists() and not _file(file_db).exists():
        try:
            see(file_db, version)
        except OSError as e:
            _say_once(f"Cannot write seen.yml, so nothing says what is new after an update: {e}")


def see(file_db: str, version: str) -> None:
    """Keeps that what is new in a version was seen. One from before the one that is kept changes nothing.

    Args:
        file_db (str): The database that the file is next to.
        version (str): The version.

    Raises:
        OSError: If it cannot be written. It is then as it was.
    """
    try:
        before = _seen(file_db)
    except (OSError, ValueError):
        before = None
    if before is None or number(before) < number(version):
        write_whole(_file(file_db), f"{REMARK}version: {version}\n")


def news(file_db: str, version: str) -> dict | None:
    """What the owner has not seen yet.

    Args:
        file_db (str): The database that the file is next to.
        version (str): The version that runs.

    Returns:
        dict | None: The version that was seen last (`since`), None when nobody knows. None when this one was seen, when it is no release,
            and when the file cannot be used: the window would otherwise come back on each page.
    """
    if number(version) is None:
        return None
    try:
        since = _seen(file_db)
    except (OSError, ValueError) as e:
        _say_once(f"Nothing says what is new after an update, as seen.yml cannot be used: {e}")
        return None
    if since and number(since) >= number(version):
        return None
    if not os.access(_file(file_db).parent, os.W_OK):
        _say_once("Nothing says what is new after an update, as the app cannot write seen.yml")
        return None
    return {"since": since}


def of_load(file_db: str, version: str) -> dict | None:
    """What the settings need to say what a new load brings, and the script finds in the changelog whether it brings anything.

    Args:
        file_db (str): The database.
        version (str): The version that runs.

    Returns:
        dict | None: The `version` that runs, and the one that the last load was of (`since`). None without a collection, when this one did the
            last load already, when it is no release, and when the database cannot be read.
    """
    if number(version) is None or not Path(file_db).exists():
        return None
    try:
        since = version_of_load(file_db)
    except SQLAlchemyError as e:
        # The settings are also where a new load starts
        _say_once(f"Nothing says what a new load brings, as the database cannot be read: {type(e).__name__}")
        return None
    return {"version": version, "since": since} if number(since) < number(version) else None


def _can_have_window(endpoint: str | None) -> bool:
    """Not in the middle of something: a journey through the explorer, or an evening at the turntable."""
    return endpoint != "sets.turntable" and not (endpoint or "").startswith("explorer.")


def for_page(endpoint: str | None) -> dict | None:
    """What the window on a page needs, for `layout.html`.

    Args:
        endpoint (str | None): The name of the function of the page.

    Returns:
        dict | None: The `version` that runs, the one `since` which there is something new, and whether the window opens by itself
            (`is_new`). About has it at any time, for who asks for it. None on a page without the window, and for a guest.
    """
    version = current_app.jinja_env.globals["app_version"]
    if is_guest() or number(version) is None or not _can_have_window(endpoint):
        return None
    found = news(load_installation()["db_file"], version)
    if found is None and endpoint != "about.page":
        return None
    return {"version": version, "since": (found or {}).get("since"), "is_new": found is not None}


def address(version: str) -> str:
    """Where the changelog is about a version: in the app for a release, and else on the web.

    Args:
        version (str): The version that runs.
    """
    if number(version) is None:
        return ON_THE_WEB
    return url_for("help.page", path="project/changelog/", _anchor=f"v{version.replace('.', '')}")


@blueprint.post("/seen")
def close():
    """Keeps that the owner has closed the window, for all their devices. The form has the `version` that was in it."""
    version, runs = request.form.get("version"), current_app.jinja_env.globals["app_version"]
    if number(version) is None or number(runs) is None or number(version) > number(runs):
        abort(400)
    try:
        see(load_installation()["db_file"], version)
    except OSError as e:
        logger.error(f"Cannot write seen.yml: {e}")
        return {"problem": "The app cannot write seen.yml, so this comes back. The log says why."}, 500
    return {"success": True}
