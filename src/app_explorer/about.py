"""The page **About**, and the link to the data at Discogs that the terms of its API ask for."""

import re
from pathlib import Path
from urllib.parse import quote

from flask import Blueprint, current_app, render_template

from app_explorer.analytics import Value
from app_explorer.navigation import place
from app_explorer.settings import asks_wikidata, load_installation, load_settings
from app_explorer.settings_page import discogs

blueprint = Blueprint("about", __name__)

file_db = load_installation()["db_file"]

DISCOGS = "https://www.discogs.com/"
SOURCE = "https://github.com/mark-me/groove-atlas"
CHANGELOG = "https://mark-me.github.io/groove-atlas/project/changelog/"

# The pages about one thing. They say themselves, near the top, which page at Discogs has it
OF_ONE_THING = {"artist", "person", "label", "album", "collection_item"}


def data_at(endpoint: str | None) -> str | None:
    """Where at Discogs the data of a page is, for the line below what it shows.

    Args:
        endpoint (str | None): The page, None for an address that is not there.

    Returns:
        str | None: The collection of the owner. For what they miss, which is on no page there, the front
            page. None for a page without data, or one that has the line near its top.
    """
    _, tab = place(endpoint)
    if tab is None or endpoint in OF_ONE_THING:
        return None
    return DISCOGS if tab.endpoint == "discover" else collection_at_discogs()


def collection_at_discogs() -> str:
    """The address of the collection at Discogs, or of its front page when it is not known whose it is."""
    name = discogs.user_name()
    return f"{DISCOGS}user/{quote(name, safe='')}/collection" if name else DISCOGS


def whats_new(version: str) -> str:
    """Where the changelog is about a version. One that is not released has no place in it."""
    return f"{CHANGELOG}#v{version.replace('.', '')}" if re.fullmatch(r"\d+\.\d+\.\d+", version) else CHANGELOG


@blueprint.route("/about")
def page():
    """What the app is, where its data is from, and what leaves the computer. It asks nothing of anyone."""
    settings = load_settings()
    return render_template(
        "about.html",
        last_load=Value(file_db=file_db).last_load() if Path(file_db).exists() else None,
        at_discogs=collection_at_discogs(),
        asks_wikidata=asks_wikidata(settings),
        sends_messages=bool(settings["ntfy_url"]),
        whats_new=whats_new(current_app.jinja_env.globals["app_version"]),
        source=SOURCE,
        title="About",
    )
