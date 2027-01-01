"""Logging in with the password of the owner or the one for guests, on a page of its own, and what a guest may open."""

import datetime
import functools
import hashlib
import hmac
import os
import secrets
from pathlib import Path

from flask import Blueprint, Flask, Response, current_app, g, redirect, render_template, request, session, url_for
from flask.sessions import SecureCookieSessionInterface
from werkzeug.security import check_password_hash

from app_explorer.settings import PASSWORDS, SettingsError, load_settings
from log_config import logging

logger = logging.getLogger(__name__)

blueprint = Blueprint("login", __name__)

# What the login page and the offline page need, with nothing in it about the collection
OPEN = {"static", "login.page", "serve_manifest", "serve_sw", "offline"}
# Of those, what does not need the settings
WITHOUT_SETTINGS = OPEN - {"login.page"}

# What a guest may open. What is not here is closed to them, so a new address is too until someone chooses
FOR_GUESTS = {
    "home", "home_search", "galaxies", "search_over", "universe_artists", "help.page", "about.page", "login.logout",
    "artists", "artists_all", "artists_search", "artists_more", "artist",
    "collection_items", "collection_items_all", "collection_items_search", "collection_items_more", "collection_item", "record_videos", "label",
    "figures", "year_in_records", "figures_rare",
    "evening", "how_long", "songs", "songs_search", "song", "trip_through_time", "guess_the_record",
    "sets.every", "sets.one", "sets.turntable", "sets.change", "sets.find", "sets.between", "sets.track",
    "discover", "discover_more", "album", "where_next", "in_the_shop", "in_the_shop_search",
    "connections", "people", "person", "instruments", "instrument", "duos", "scenes", "scene", "families", "family", "styles", "places", "studio", "plant",
    "explorer.page", "explorer.place", "explorer.star", "explorer.artist", "explorer.record", "explorer.sky", "explorer.all_stars", "explorer.light", "explorer.sound", "explorer.road", "explorer.brought", "explorer.course", "explorer.begin",
}
# Of those, what they may also send something to. The others only show, such as the page of a label. What they change is of guests: `sets.py` refuses the sets of the owner,
# and the rest is in files of their own
CHANGED_BY_GUESTS = {"login.logout", "trip_through_time", "sets.every", "sets.change", "sets.track", "explorer.place", "explorer.star", "explorer.course", "explorer.begin"}
# What is for the owner alone. Nothing reads this but the test that wants every address to be on one of the lists
FOR_THE_OWNER = {
    "figures_value", "change_choice", "whats_new.close",
    "settings.page", "settings.save", "settings.try_message", "settings.give_access", "settings.accept_user_token",
    "settings.start_ETL", "settings.get_task_ETL_id", "settings.start_simulate_ETL", "settings.check_task",
}

STAYS_LOGGED_IN = datetime.timedelta(days=30)


class Sessions(SecureCookieSessionInterface):
    """Keeps the cookie to HTTPS when the page was asked for with it, also behind a proxy."""

    def get_cookie_secure(self, app: Flask) -> bool:
        """Whether the browser may only send the cookie with HTTPS.

        Args:
            app (Flask): The app.

        Returns:
            bool: False at home without HTTPS, where the browser would drop such a cookie.
        """
        return request.is_secure or request.headers.get("X-Forwarded-Proto") == "https"


def add_login(app: Flask, file_db: str) -> None:
    """Closes the app with the password, when the settings have one.

    Args:
        app (Flask): The app.
        file_db (str): The database; the key for the cookies is kept next to it.
    """
    app.config.update(
        # A name of its own: apps on other ports of the same computer get to see the cookie too
        SESSION_COOKIE_NAME="groove_atlas",
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=STAYS_LOGGED_IN,
    )
    app.secret_key = secret_key(Path(file_db).parent / "session.key")
    app.session_interface = Sessions()
    app.jinja_env.globals.update(can_log_out=lambda: bool(load_settings()["password"]), is_guest=is_guest, may_open=may_open, has_guests=has_guests)
    app.register_blueprint(blueprint)


def is_guest() -> bool:
    """Whether who asks for this page logged in with the password for guests. Without any password everybody is the owner."""
    return g.get("is_guest", False)


def has_guests() -> bool:
    """Whether the settings have a password for guests, so the next one at this browser can be someone else."""
    return g.get("has_guests", False)


def may_open(endpoint: str) -> bool:
    """Whether a link or a button to a page is for who asks.

    Args:
        endpoint (str): The name of the function of the page.

    Returns:
        bool: False for a guest when it is for the owner alone.
    """
    return not is_guest() or endpoint in FOR_GUESTS


def secret_key(file: Path) -> str:
    """Gives the key that signs the cookies, and makes one the first time.

    Args:
        file (Path): Where it is kept, so a browser stays logged in after a restart of the app.

    Returns:
        str: The key.
    """
    new = secrets.token_hex(32)
    part = file.with_name(f"{file.name}.{os.getpid()}")
    try:
        if not file.exists():
            with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as opened:
                opened.write(new)
            try:
                # The web app and the worker start at once: only one of them gives it its name
                os.link(part, file)
            except FileExistsError:
                pass
            finally:
                part.unlink()
        return file.read_text()
    except OSError as e:
        logger.warning(f"Cannot keep the key for logins, so a restart of the app ends them: {e}")
        return new


@functools.lru_cache(maxsize=4)
def _proof(password_hash: str, key: str) -> str:
    """What a cookie holds for someone who gave this password.

    It is slow on purpose, so nobody can try many passwords on a cookie. Each request needs it, so
    it is worked out once.

    Args:
        password_hash (str): The password as the settings have it.
        key (str): The key of this installation.

    Returns:
        str: Something that another password does not give, and that does not tell the password.
    """
    return hashlib.scrypt(password_hash.encode(), salt=key.encode(), n=2**14, r=8, p=1).hex()


def _way_back(address: str | None) -> str:
    """Where to go after logging in.

    Args:
        address (str | None): The page that was asked for, as the address of the login page has it.

    Returns:
        str: That page, or the home page when it is not one of this app.
    """
    if address and address.startswith("/") and address[1:2] not in ("/", "\\") and address.isprintable():
        # A slash of our own in front, so it can only be an address of this app
        return "/" + address[1:]
    return url_for("home")


@blueprint.before_app_request
def ask_password():
    """Leads to the login page who is not logged in, when the settings have a password, and keeps a guest to what is for guests.

    Without settings that can be read nobody knows whether there is one, so then nothing opens.
    """
    if request.endpoint in WITHOUT_SETTINGS:
        return None
    try:
        settings = load_settings()
    except SettingsError as e:
        logger.error(f"No page is shown, as settings.yml cannot be used. {e}")
        return render_template("settings_wrong.html", problem=str(e)), 503
    if not settings["password"] or request.endpoint in OPEN:
        return None
    g.has_guests = bool(settings["guest_password"])
    # Always both, so the time that it takes does not say which one it was
    is_owner, g.is_guest = (_has_proof(settings[name]) for name in PASSWORDS)
    if is_owner:
        g.is_guest = False
        return None
    if g.is_guest:
        return None if _is_for_guests() else _refuse()
    if request.method == "GET" and "text/html" in request.headers.get("Accept", ""):
        way_back = request.full_path if request.query_string else request.path
        return redirect(url_for("login.page", next=way_back))
    # A script asks: it cannot show the login page. HTMX then loads its page again, which can
    return Response("Not logged in", 401, {"HX-Refresh": "true"})


def _has_proof(password_hash: str | None) -> bool:
    """Whether this browser logged in with a password, None for one that there is not."""
    return bool(password_hash) and hmac.compare_digest(session.get("login", ""), _proof(password_hash, current_app.secret_key))


def _is_for_guests() -> bool:
    """Whether what is asked for is for guests. An address that is not there gives the same answer as for the owner."""
    if request.endpoint is None:
        return True
    shows = request.method in ("GET", "HEAD", "OPTIONS")
    return request.endpoint in (FOR_GUESTS if shows else CHANGED_BY_GUESTS)


def _refuse():
    """Says to a guest that something is for the owner. Not with the 401 that has a page load again, as that would never end."""
    if request.method == "GET" and "text/html" in request.headers.get("Accept", "") and "HX-Request" not in request.headers:
        return render_template("for_the_owner.html", title="For the owner"), 403
    text = "This is for the owner, so nothing has changed."
    # HTMX shows what it gets, and the other scripts read the problem
    return (text, 403, {"Content-Type": "text/plain; charset=utf-8"}) if "HX-Request" in request.headers else ({"problem": text}, 403)


@blueprint.after_app_request
def keep_no_page(answer: Response) -> Response:
    """With a password for guests no browser keeps a page: going back after a guest logged in would show one of the owner."""
    if has_guests() and "Cache-Control" not in answer.headers:
        answer.headers["Cache-Control"] = "no-store"
    return answer


@blueprint.route("/login", methods=["GET", "POST"])
def page():
    """The login page, and what it sends."""
    settings = load_settings()
    way_back = _way_back(request.args.get("next"))
    if not settings["password"]:
        return redirect(way_back)
    if request.method == "GET":
        return render_template("login.html", wrong=False)
    given = request.form.get("password", "")
    # Always both, as above. Without one for guests the other is checked twice
    fits = [check_password_hash(settings[name] or settings["password"], given) and bool(settings[name]) for name in PASSWORDS]
    if not any(fits):
        logger.warning("Someone tried to log in with a wrong password")
        return render_template("login.html", wrong=True), 401
    session.permanent = True
    session["login"] = _proof(settings[PASSWORDS[fits.index(True)]], current_app.secret_key)
    return redirect(way_back)


@blueprint.post("/logout")
def logout():
    """Ends the login of this browser."""
    session.clear()
    return redirect(url_for("login.page"))
