"""The settings page, the access to the account at Discogs, and the start of a load."""

from discogs_client.exceptions import DiscogsAPIError
from flask import Blueprint, abort, current_app, flash, jsonify, make_response, redirect, render_template, request, url_for
from markupsafe import escape
from requests.exceptions import RequestException

from app_explorer.celery_config import celery_app
from app_explorer.discogs_extractor import Discogs
from app_explorer.message import say_test
from app_explorer.settings import load_installation, load_settings, save_settings, unused_variables
from app_explorer.settings_form import FORMS, shown
from app_explorer.tasks import discogs_etl, simulate_etl
from app_explorer.whats_new import of_load
from log_config import logging
from utils import ManageDB
from utils.manage_db import in_words, no_room

logger = logging.getLogger(__name__)

blueprint = Blueprint("settings", __name__)

file_db = load_installation()["db_file"]
# The settings page gives it the key and secret, as the owner can change them
discogs = Discogs(file_secrets="/data/secrets.yml", file_db=file_db, consumer_key=None, consumer_secret=None)


# The tabs of the page, and the forms on each
TABS = {"loading": ("loading", "places", "messages", "backups"), "discogs": ("discogs", "address"), "password": ("password", "guests")}


def use_keys(settings: dict) -> None:
    """Lets the app identify itself to Discogs with the key and secret of the settings."""
    discogs.use_keys(settings["discogs_consumer_key"], settings["discogs_consumer_secret"])


def settings_shown() -> dict:
    """What the settings page shows, with the backups, and whether the app can get to Discogs and has room for a load."""
    settings = load_settings()
    use_keys(settings)
    db = ManageDB(file_db=file_db)
    backups, room = db.backups.all(), db.room()
    about = {
        "backups": [{"at": one.at, "size": in_words(one.size)} for one in backups],
        "backups_size": in_words(sum(one.size for one in backups)),
        "free": in_words(room["free"]),
        # A load that goes on has its copy already
        "no_room": None if room["is_enough"] or db.has_unfinished_load() else no_room(room),
    }
    return shown(settings) | about | {"keys_ok": discogs.has_keys(), "credentials_ok": discogs.check_user_tokens()}


def problems(config: dict) -> dict:
    """What needs attention on each tab, so another tab can say so.

    Args:
        config (dict): What the page shows, from `settings_shown`.

    Returns:
        dict: What is wrong, by the tab it is on. A tab without a problem is not in it.
    """
    found = {}
    if config.get("load_at_wrong"):
        found["loading"] = "no load starts by itself"
    elif config["no_room"]:
        found["loading"] = "there is too little room for a load"
    elif config.get("backups_wrong"):
        found["loading"] = "no backup is removed"
    if not config["credentials_ok"]:
        found["discogs"] = "the app has no access"
    elif config.get("currency_wrong"):
        found["discogs"] = "the currency is not used"
    return found


@blueprint.route("/config")
@blueprint.route("/config/<any(loading, discogs, password):tab>")
def page(tab: str | None = None):
    """One tab of the settings: its forms, and on that for loading how far a load is.

    Args:
        tab (str | None): Which one, of `TABS`. Without it that for loading, as the page is opened for
            that the most, or that for Discogs as long as the app has no access.
    """
    db = ManageDB(file_db=file_db)
    config = settings_shown()
    tab = tab or ("loading" if config["credentials_ok"] else "discogs")
    return render_template(
        "config.html",
        config=config,
        open_tab=tab,
        tabs=TABS,
        problems=problems(config),
        help_for=f"settings.{tab}",
        load_unfinished=db.has_unfinished_load(),
        load_failure=db.failure(),
        load_brings=of_load(file_db, current_app.jinja_env.globals["app_version"]),
        unused_variables=unused_variables(),
        errors={},
        title="Settings",
    )


@blueprint.route("/config/<part>", methods=["POST"])
def save(part: str):
    """Saves one form of the settings page, and gives it back with what came of it.

    Args:
        part (str): Which form, one of `FORMS`.
    """
    if part not in FORMS:
        abort(404)
    settings = load_settings()
    # Those of before, so it is known which key the access of now belongs to
    use_keys(settings)
    changes, errors = FORMS[part](request.form, settings)
    if "current" in errors or "guest_current" in errors:
        logger.warning("Someone tried to change the password with a wrong one")
    if not errors:
        try:
            save_settings(**changes)
        except OSError as e:
            logger.error(f"Cannot write settings.yml: {e}")
            errors["form"] = "The app cannot write settings.yml, so nothing has changed. The log says why."
    # What was typed stays, except a secret
    typed = {name: request.form[name] for name in ("url", "every", "day", "date", "time") if name in request.form}
    config = settings_shown()
    # With the tabs, as a problem can be solved now. HTMX puts them in their place
    tab = next(name for name, parts in TABS.items() if part in parts)
    form = render_template(f"settings/{part}.html", config=config | (typed if errors else {}), errors=errors, saved=not errors)
    form += render_template("settings/tabs.html", open_tab=tab, tabs=TABS, problems=problems(config), is_answer=True)
    if errors:
        return form
    answer = make_response(form)
    if part == "password":
        # Every login has ended, this one too
        flash("The password is changed." if changes["password"] else "The app does not ask for a password any more.", "success")
        answer.headers["HX-Redirect"] = url_for("settings.page", tab=tab)
    elif "discogs_consumer_key" in changes:
        # Access belongs to the key it was given to
        then = "" if config["credentials_ok"] else " Now give the app access to your account."
        flash(f"The key and secret are saved.{then}", "success")
        answer.headers["HX-Redirect"] = url_for("settings.page", tab=tab)
    return answer


@blueprint.route("/config/try_message", methods=["POST"])
def try_message():
    """Sends a test message to the address that is saved, and says whether that worked."""
    problem = say_test(load_settings()["ntfy_url"])
    return f"It could not be sent: {escape(problem)}." if problem else "Sent. It is on your phone in a moment."


@blueprint.route("/discogs_access")
def give_access():
    """Leads to Discogs, where the owner gives the app access to their account."""
    settings = load_settings()
    use_keys(settings)
    try:
        if discogs.has_keys():
            return redirect(discogs.request_user_access(url_callback=f"{settings['url'].rstrip('/')}/receive-token"))
    except (DiscogsAPIError, RequestException) as e:
        logger.error(f"Discogs does not give a login: {e}")
    flash("Discogs does not answer, or does not accept the key of the app. The log says what went wrong.", "warning")
    return redirect(url_for("settings.page", tab="discogs"))


@blueprint.route("/receive-token", methods=["GET"])
def accept_user_token():
    """Handles the Discogs OAuth token callback.

    This route receives the OAuth verifier from Discogs, saves the user token,
    and redirects to the configuration page.
    """
    # Without a verifier the user has refused
    verifier = request.args.get("oauth_verifier")
    if verifier and discogs.save_user_token(verifier):
        flash("The app has access to your account at Discogs.", "success")
    else:
        flash("Discogs did not give the app access. Nothing has changed: try it again.", "warning")
    return redirect(url_for("settings.page", tab="discogs"))


def celery_tasks_running() -> str | None:
    """Gives the task id of the load that runs.

    Returns:
        str | None: Task id, None if no load runs or the worker does not answer.
    """
    id_task_etl = None
    # A connection of its own: one that Celery kept from an earlier request may have been closed by
    # a restart of Redis, and asking the worker does not try again
    with celery_app.connection_for_write() as connection:
        dict_tasks = celery_app.control.inspect(connection=connection).active()
    if not dict_tasks:
        logger.error("Could not inspect Celery: it may be down.")
        return None
    lst_tasks = sum(dict_tasks.values(), [])
    for task in lst_tasks:
        if task["name"] in ["tasks.simulator", "tasks.discogs_etl"]:
            id_task_etl = task["id"]
    return id_task_etl


@blueprint.route("/discogs_etl", methods=["POST"])
def start_ETL():
    """Starts the Discogs ETL task.

    This route triggers the Discogs ETL process using Celery.
    If a task is already running, it returns the existing task ID. Without room for a new load
    none starts, and `problem` says so.
    """
    id_task_etl = celery_tasks_running()
    if not id_task_etl:
        db = ManageDB(file_db=file_db)
        if not db.has_unfinished_load() and not (room := db.room())["is_enough"]:
            return jsonify({"success": False, "task_id": None, "problem": no_room(room)})
        # Its owner decides, so a load that was cut off gets all its chances again
        db.set_times_continued(0)
        # A worker that is starting does not tell what waits. With the state, a load that was asked
        # for twice sees that the first one did the work
        task = discogs_etl.delay(state=db.state())
        id_task_etl = task.id
    return jsonify({"success": True, "task_id": id_task_etl})


@blueprint.route("/task_etl_id")
def get_task_ETL_id():
    """Retrieves the ID of the current ETL task.

    This route returns the ID of the currently running ETL task, or None if no task is active.
    """
    id_task_etl = celery_tasks_running()
    return jsonify({"success": True, "task_id": id_task_etl})


@blueprint.route("/simulate_etl", methods=["POST"])
def start_simulate_ETL():
    """Starts a simulated ETL task.

    This route initiates a simulated ETL task using Celery and redirects to the configuration page.
    If a task is already running, it reuses the existing task ID.
    """
    id_task_etl = celery_tasks_running()
    if not id_task_etl:
        task = simulate_etl.delay()
        id_task_etl = task.id
    return redirect(url_for("settings.page", tab="loading"))


@blueprint.route("/check_task/<task_id>", methods=["GET"])
def check_task(task_id):
    """Checks the status of a Celery task.

    This route retrieves the status and result of a Celery task by its ID.

    Args:
        task_id: The ID of the Celery task.
    """
    # In one look: the load can end between two, and the parts would not belong together
    task = celery_app.backend.get_task_meta(task_id)
    if task["status"] == "FAILURE":
        # The result is the exception, which means nothing to who reads the page. Celery also calls
        # it a failure when the worker was stopped, but then the load goes on by itself
        db = ManageDB(file_db=file_db)
        answer = {"interrupted": True} if db.was_interrupted() else {"failure": db.failure() or {}}
        if not db.has_unfinished_load() and not (room := db.room())["is_enough"]:
            # It never began
            answer = {"failure": {"problem": no_room(room)}}
    else:
        answer = task["result"] if isinstance(task["result"], dict) else {}
    return jsonify(answer | {"status": task["status"]})
