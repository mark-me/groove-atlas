"""Logging in with the one password of the app, on a page of its own."""

import datetime
import functools
import hashlib
import hmac
import os
import secrets
from pathlib import Path

from flask import Blueprint, Flask, Response, current_app, redirect, render_template, request, session, url_for
from flask.sessions import SecureCookieSessionInterface
from werkzeug.security import check_password_hash

from app_explorer.settings import SettingsError, load_settings
from log_config import logging

logger = logging.getLogger(__name__)

blueprint = Blueprint("login", __name__)

# What the login page and the offline page need, with nothing in it about the collection
OPEN = {"static", "login.page", "serve_manifest", "serve_sw", "offline"}
# Of those, what does not need the settings
WITHOUT_SETTINGS = OPEN - {"login.page"}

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
    app.jinja_env.globals["can_log_out"] = lambda: bool(load_settings()["password"])
    app.register_blueprint(blueprint)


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
    """Leads to the login page who is not logged in, when the settings have a password.

    Without settings that can be read nobody knows whether there is one, so then nothing opens.
    """
    if request.endpoint in WITHOUT_SETTINGS:
        return None
    try:
        password = load_settings()["password"]
    except SettingsError as e:
        logger.error(f"No page is shown, as settings.yml cannot be used. {e}")
        return render_template("settings_wrong.html", problem=str(e)), 503
    if not password or request.endpoint in OPEN:
        return None
    if hmac.compare_digest(session.get("login", ""), _proof(password, current_app.secret_key)):
        return None
    if request.method == "GET" and "text/html" in request.headers.get("Accept", ""):
        way_back = request.full_path if request.query_string else request.path
        return redirect(url_for("login.page", next=way_back))
    # A script asks: it cannot show the login page. HTMX then loads its page again, which can
    return Response("Not logged in", 401, {"HX-Refresh": "true"})


@blueprint.route("/login", methods=["GET", "POST"])
def page():
    """The login page, and what it sends."""
    password = load_settings()["password"]
    way_back = _way_back(request.args.get("next"))
    if not password:
        return redirect(way_back)
    if request.method == "GET":
        return render_template("login.html", wrong=False)
    given = request.form.get("password", "")
    if not check_password_hash(password, given):
        logger.warning("Someone tried to log in with a wrong password")
        return render_template("login.html", wrong=True), 401
    session.permanent = True
    session["login"] = _proof(password, current_app.secret_key)
    return redirect(way_back)


@blueprint.post("/logout")
def logout():
    """Ends the login of this browser."""
    session.clear()
    return redirect(url_for("login.page"))
