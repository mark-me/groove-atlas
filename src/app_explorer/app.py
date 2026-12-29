"""The routes of the web app."""

import datetime
import os
from pathlib import Path

from discogs_client.exceptions import DiscogsAPIError
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from markupsafe import escape
from requests.exceptions import RequestException

from app_explorer.analytics import (
    Around,
    QTY_PER_ARTIST,
    QTY_RECORDS,
    TIES,
    Artists,
    Collection,
    Desk,
    Discover,
    Figures,
    Network,
    People,
    Prices,
    Release,
    Sky,
    Value,
    Wanted,
    balloons,
    chart,
    money,
    queues,
    radar,
    rays,
    search,
    sky,
    signed,
    stairs,
    wave,
    way,
)
from app_explorer.celery_config import celery_app
from app_explorer.currency import CURRENCIES, chosen_currency, other_than_account, symbol
from app_explorer.discogs_extractor import Discogs
from app_explorer.help import blueprint as help_pages
from app_explorer.login import add_login
from app_explorer.names import name_without_page, plain_name
from app_explorer.message import say_test
from app_explorer.navigation import PARTS, guide, place
from app_explorer.schedule import DATES, DAYS, next_load
from app_explorer.settings import load_installation, load_settings, make_settings_file, save_settings, unused_variables
from app_explorer.settings_form import FORMS, moment_parts
from app_explorer.tasks import discogs_etl, simulate_etl
from log_config import logging
from utils import ManageDB

logger = logging.getLogger(__name__)

installation = load_installation()
file_db = installation["db_file"]
make_settings_file()

app = Flask(
    __name__,
    template_folder=f"{os.getcwd()}/src/app_explorer/templates",
    static_folder=f"{os.getcwd()}/src/app_explorer/static",
)
# First, so nothing is answered before someone is logged in
add_login(app, file_db)
app.register_blueprint(help_pages)
app.jinja_env.globals.update(name_without_page=name_without_page, menu_parts=PARTS, place=place, guide=guide)
app.jinja_env.filters["plain_name"] = plain_name
app.jinja_env.filters["money"] = money
app.jinja_env.filters["signed"] = signed
app.jinja_env.filters["symbol"] = symbol
app.jinja_env.filters["way"] = way
# For the foot of each page. The image knows its version; the app run from source does not.
app.jinja_env.globals.update(
    app_version=os.environ.get("APP_VERSION") or "dev", year=lambda: datetime.date.today().year
)

# The settings page gives it the key and secret, as the owner can change them
discogs = Discogs(file_secrets="/data/secrets.yml", file_db=file_db, consumer_key=None, consumer_secret=None)

# The pages that show the collection
COLLECTION_PAGES = {
    "home",
    "home_search",
    "artists",
    "artists_all",
    "artists_search",
    "artist",
    "collection_items",
    "collection_items_all",
    "collection_items_search",
    "collection_item",
    "discover",
    "connections",
    "connections_network",
    "people",
    "person",
    "figures",
    "figures_value",
    "figures_rare",
}

# ETL task id
id_task_etl = None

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


@app.before_request
def refuse_a_change_from_elsewhere():
    """Refuses a POST without the header that the app's own script sends.

    A browser does not let a page elsewhere send a header of its own to the app. Comparing the
    address of the page instead would fail behind a proxy that changes the name of the host.
    """
    # The forms to log in and out cannot send it, and change nothing but the login of the browser
    if request.blueprint == "login":
        return
    if request.method == "POST" and "X-Groove-Atlas" not in request.headers:
        abort(403)


@app.before_request
def go_to_settings_without_a_collection():
    """Sends the pages of the collection to the settings, as long as there is no collection."""
    if request.endpoint in COLLECTION_PAGES and not Path(file_db).exists():
        return redirect(url_for("config_page"))
    return None


@app.errorhandler(404)
def not_found(error):
    """Says that a page, artist or record is not there."""
    return render_template("404.html", title="Not found"), 404


@app.route("/manifest.json")
def serve_manifest():
    """Serves the web app manifest file.

    This route serves the `manifest.json` file, which provides metadata about the web application.
    """
    return send_from_directory(
        app.static_folder, "manifest.json", mimetype="application/manifest+json"
    )


@app.route("/service-worker.js")
def serve_sw():
    """Serves the service worker file.

    This route serves the `service-worker.js` file, which handles caching and offline functionality
    for the web application.
    """
    return app.send_static_file("service-worker.js")


@app.route("/offline.html")
def offline():
    """Serves the offline page.

    This route serves the `offline.html` file, which is displayed when the web application
    is offline.
    """
    return app.send_static_file("offline.html")


@app.route("/")
@app.route("/home")
def home():
    """Home page.

    This route renders the collection as a starry sky, with the ways to the other pages. With a text
    to search for (`q`), what was found takes the place of the sky.
    """
    db_sky = Sky(file_db=file_db)
    return render_template(
        "home.html",
        sky=sky(db_sky.artists(), db_sky.ties()),
        found=search(file_db, request.args.get("q", "")),
    )


@app.route("/home_search")
def home_search():
    """What the search on the home page finds, for the page to show while you type.

    Without a text (`q`) it is empty, which brings the sky back.
    """
    found = search(file_db, request.args.get("q", ""))
    answer = make_response(render_template("home_found.html", found=found) if found else "")
    # So the way back from an artist or a record leads to what was found
    answer.headers["HX-Replace-Url"] = url_for("home", q=found["text"] if found else None)
    return answer


@app.route("/artists")
def artists():
    """Artists page.

    This route renders the artists page, displaying a selection of random artists and the top 10 artists.
    """
    db_artists = Artists(file_db=file_db)
    lst_random = db_artists.random(qty_sample=5)
    lst_all = db_artists.all_top_10()
    return render_template(
        "artists/artists.html", random_artists=lst_random, all_artists=lst_all, title="Artists"
    )


@app.route("/artists_all")
def artists_all():
    """All artists page.

    This route renders the all artists page, displaying all artists from the database.
    """
    db_artists = Artists(file_db=file_db)
    lst_artists = db_artists.all()
    return render_template("artists/artists_all.html", all_artists=lst_artists, title="Artists")


@app.route("/artists_search")
def artists_search():
    """Searches for artists.

    This route handles artist searches, querying the database based on the provided query parameter.
    If no query is provided, it returns all artists.
    """
    query = request.args.get("query")
    db_artists = Artists(file_db=file_db)
    lst_artists = db_artists.search(query) if query else db_artists.all()
    return render_template("artists/artists_search_results.html", artists=lst_artists)


@app.route("/artist/<int:id_artist>")
def artist(id_artist):
    """Artist details page.

    This route renders the artist details page, displaying information about a specific artist
    and their releases in the user's collection.

    Args:
        id_artist (int): The ID of the artist.
    """
    db_collection = Collection(file_db=file_db)
    artists = Artists(file_db=file_db)
    dict_artist = artists.artist(id_artist=id_artist)
    if dict_artist is None:
        abort(404)
    lst_all = db_collection.artist(id_artist=id_artist)
    person = People(file_db=file_db).person(id_artist=id_artist)
    discography = artists.not_in_collection(id_artist=id_artist)
    return render_template(
        "artists/artist.html",
        all_items=lst_all,
        artist=dict_artist,
        orbits=Around(file_db=file_db).orbits(id_artist, similar=dict_artist["artists_similar"]),
        discography=discography,
        works=chart(discography["all"]),
        appears_on=artists.appears_on(id_artist=id_artist),
        releases_loaded=artists.releases_loaded(id_artist=id_artist),
        on_records=person["records"] if person else [],
        has_connections=artists.has_connections(id_artist=id_artist),
        title=plain_name(dict_artist["name_artist"]),
    )


@app.route("/collection_items")
def collection_items():
    """Collection items page.

    This route renders the main collection items page, displaying a selection of random items
    and the top 10 items from the user's collection.
    """
    collection = Collection(file_db=file_db)
    lst_random = collection.random(qty_sample=5)
    lst_all = collection.all_top_10()
    return render_template(
        "collection_items/collection_items.html",
        random_items=lst_random,
        all_items=lst_all,
        title="Records",
    )


@app.route("/collection_items_all")
def collection_items_all():
    """All collection items page.

    This route renders the all collection items page, displaying all items from the database.
    """
    collection = Collection(file_db=file_db)
    lst_all = collection.all()
    return render_template(
        "collection_items/collection_items_all.html",
        all_items=lst_all,
        title="Records",
    )


@app.route("/collection_items_search")
def collection_items_search():
    """Searches for collection items.

    This route handles searches within the user's collection, querying the database based on
    the provided query parameter. If no query is provided, it returns all collection items.
    """
    query = request.args.get("query")
    db_collection = Collection(file_db=file_db)
    lst_all = db_collection.search(query) if query else db_collection.all()
    return render_template(
        "collection_items/collection_items_search_results.html", all_items=lst_all
    )


@app.route("/collection_item/<int:id_release>")
def collection_item(id_release: int):
    """Collection item details page.

    This route renders the collection item details page for a given release ID.

    Args:
        id_release (int): The ID of the release.
    """
    release = Release(id_release=id_release, file_db=file_db).data()
    if release is None:
        abort(404)
    return render_template(
        "collection_items/collection_item.html",
        item=release,
        people=People(file_db=file_db).of_record(id_release=id_release),
    )


@app.route("/discover")
def discover():
    """Discover page.

    This route renders what the artists in the collection made that is not in it, the best known
    first. The query can have a `decade`, a `genre`, `all=1` for more than a few of each artist, and
    the `page`.
    """
    db_discover = Discover(file_db=file_db)
    chosen = {
        "decade": request.args.get("decade", type=int),
        "genre": request.args.get("genre") or None,
        "all": 1 if request.args.get("all") == "1" else None,
    }
    found = db_discover.missing(
        decade=chosen["decade"],
        genre=chosen["genre"],
        limit_artist=not chosen["all"],
        page=request.args.get("page", 1, type=int),
    )
    return render_template(
        "discover.html",
        found=found,
        radar=radar(found["best"]),
        chosen=chosen,
        decades=db_discover.decades(),
        genres=db_discover.genres(),
        has_numbers=db_discover.has_numbers(),
        qty_per_artist=QTY_PER_ARTIST,
        title="Discover",
    )


@app.route("/connections")
def connections():
    """Connections page.

    This route renders the network of artists: the whole of it, or around one artist. The query
    has the artist to put in the middle (`artist`, or `q` for a name), how many steps to show
    around it (`steps`), the kinds of tie that count (`ties`), and the artist to find the way to
    (`to`, or `to_q` for a name).
    """
    network = Network(file_db=file_db)
    given = request.args.get("ties")
    ties = [tie for tie in TIES if given is None or tie in given.split(",")]

    def chosen(key_id: str, key_name: str) -> tuple:
        """The artist asked for by id or name, and the candidates when a name fits several."""
        if key_id in request.args:
            artist = network.artists.get(request.args.get(key_id, type=int))
            return artist or abort(404), []
        found = network.find(request.args.get(key_name, ""))
        return (found[0], []) if len(found) == 1 else (None, found)

    centre, candidates = chosen("artist", "q")
    target, target_candidates = chosen("to", "to_q") if centre else (None, [])
    way = network.way(centre["id_artist"], target["id_artist"], set(ties)) if target else []
    return render_template(
        "connections/connections.html",
        network=network,
        tie_names=TIES,
        ties=ties,
        ties_given=given is not None,
        centre=centre,
        candidates=candidates,
        target=target,
        target_candidates=target_candidates,
        way=way,
        # All of them: the switches on the page show and hide them
        around=network.around(centre["id_artist"], set(TIES)) if centre and not target else [],
        steps=2 if request.args.get("steps") == "2" else 1,
        title="Connections",
    )


@app.route("/connections/network.json")
def connections_network():
    """The network of artists, for the script that draws it."""
    return jsonify(Network(file_db=file_db).for_drawing())


@app.route("/figures")
def figures():
    """The years of Figures.

    This route renders how many records are from each year, and how many were added in each. The
    query can have a year to show the records of: `music`, 0 for those without a year, or `added`.
    """
    # Until v0.7.0 the value was on this page too, with choices of its own
    if not {"music", "added"} & set(request.args) and {"since", "by", "group"} & set(request.args):
        return redirect(url_for("figures_value", **request.args))
    db_figures = Figures(file_db=file_db)
    music = db_figures.music()
    return render_template(
        "figures.html",
        music=music,
        rays=rays(music["years"]),
        added=db_figures.added(),
        chosen=db_figures.chosen(
            request.args.get("music", type=int), request.args.get("added", type=int)
        ),
        title="Years",
    )


@app.route("/figures/value")
def figures_value():
    """The value of the collection.

    This route renders what the collection was worth at each load, and what changed the prices of
    its records. The query can have the period in which they changed (`since`), what to divide that
    change `by`, and the `group` of that to show the records of.
    """
    value = Value(file_db=file_db).loads()
    changed = Prices(file_db=file_db).changed(request.args.get("since"))
    # With one load there is nothing to compare yet
    compared = changed if changed and changed["periods"] else None
    return render_template(
        "figures_value.html",
        value=value,
        wave=wave(value["loads"]),
        chosen_currency=other_than_account(load_settings()["currency"], value["currency"]),
        changed=changed,
        stairs=stairs(changed) if changed and changed["steps"] else None,
        balloons=balloons(compared) if compared else None,
        desk=Desk(file_db=file_db).sliders(compared, request.args.get("by"), request.args.get("group"))
        if compared and compared["now"]
        else None,
        currency_prices=symbol(changed["currency"]) if changed else None,
        title="Value",
    )


@app.route("/figures/rare")
def figures_rare():
    """The records that many people want and few have."""
    wanted = Wanted(file_db=file_db).records()
    return render_template(
        "figures_rare.html",
        wanted=wanted,
        queues=queues(wanted["records"]) if wanted else None,
        currency=Value(file_db=file_db).loads()["currency"],
        title="Rare and wanted",
    )


@app.route("/people")
def people():
    """People page.

    This route renders who is on several records of the collection that are by others. The query can
    have a text in the name (`q`) and the `page`.
    """
    text_search = request.args.get("q", "")
    return render_template(
        "people/people.html",
        found=People(file_db=file_db).all(text_search, page=request.args.get("page", 1, type=int)),
        text_search=text_search,
        qty_records=QTY_RECORDS,
        title="People",
    )


@app.route("/person/<int:id_artist>")
def person(id_artist: int):
    """Page of someone on the records, or that of the artist when the collection has one.

    Args:
        id_artist (int): The id of the person at Discogs.
    """
    found = People(file_db=file_db).person(id_artist=id_artist)
    if found is None:
        abort(404)
    if found["has_artist_page"]:
        return redirect(url_for("artist", id_artist=id_artist))
    return render_template(
        "people/person.html",
        person=found,
        has_connections=Artists(file_db=file_db).has_connections(id_artist=id_artist),
        title=found["name_artist"],
    )


def use_keys(settings: dict) -> None:
    """Lets the app identify itself to Discogs with the key and secret of the settings."""
    discogs.use_keys(settings["discogs_consumer_key"], settings["discogs_consumer_secret"])


def settings_shown() -> dict:
    """What the settings page shows. Of a secret only whether it is there."""
    settings = load_settings()
    use_keys(settings)
    shown = {
        "keys_ok": discogs.has_keys(),
        "credentials_ok": discogs.check_user_tokens(),
        "has_password": bool(settings["password"]),
        "has_ntfy": bool(settings["ntfy_url"]),
        "url": settings["url"],
        "currency": settings["currency"],
        "currencies": CURRENCIES,
        "load_at": settings["load_at"],
        "days": DAYS,
        "dates": DATES,
        **moment_parts(settings["load_at"]),
    }
    try:
        shown["next_load"] = next_load(settings["load_at"], datetime.datetime.now())
    except ValueError:
        shown["load_at_wrong"] = True
    try:
        shown["currency"] = chosen_currency(settings["currency"])
    except ValueError:
        shown["currency_wrong"] = True
    return shown


@app.route("/config")
def config_page():
    """Settings page.

    This route renders the settings, with a form for each part, and what is needed to start a load
    and to see how far it is.
    """
    db = ManageDB(file_db=file_db)
    return render_template(
        "config.html",
        config=settings_shown(),
        load_unfinished=db.has_unfinished_load(),
        load_failure=db.failure(),
        unused_variables=unused_variables(),
        errors={},
        title="Settings",
    )


@app.route("/config/<part>", methods=["POST"])
def save_config(part: str):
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
    if "current" in errors:
        logger.warning("Someone tried to change the password with a wrong one")
    if not errors:
        try:
            save_settings(**changes)
        except OSError as e:
            logger.error(f"Cannot write settings.yml: {e}")
            errors["form"] = "The app cannot write settings.yml, so nothing has changed. The log says why."
    # What was typed stays, except a secret
    typed = {name: request.form[name] for name in ("url", "every", "day", "date", "time") if name in request.form}
    shown = settings_shown()
    page = render_template(f"settings/{part}.html", config=shown | (typed if errors else {}), errors=errors, saved=not errors)
    if errors:
        return page
    answer = make_response(page)
    if part == "password":
        # Every login has ended, this one too
        flash("The password is changed." if changes["password"] else "The app does not ask for a password any more.", "success")
        answer.headers["HX-Redirect"] = url_for("config_page")
    elif "discogs_consumer_key" in changes:
        # Access belongs to the key it was given to
        then = "" if shown["credentials_ok"] else " Now give the app access to your account."
        flash(f"The key and secret are saved.{then}", "success")
        answer.headers["HX-Redirect"] = url_for("config_page")
    return answer


@app.route("/config/try_message", methods=["POST"])
def try_message():
    """Sends a test message to the address that is saved, and says whether that worked."""
    problem = say_test(load_settings()["ntfy_url"])
    return f"It could not be sent: {escape(problem)}." if problem else "Sent. It is on your phone in a moment."


@app.route("/discogs_access")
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
    return redirect(url_for("config_page"))


@app.route("/receive-token", methods=["GET"])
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
    return redirect(url_for("config_page"))


@app.route("/discogs_etl", methods=["POST"])
def start_ETL():
    """Starts the Discogs ETL task.

    This route triggers the Discogs ETL process using Celery.
    If a task is already running, it returns the existing task ID.
    """
    global id_task_etl
    id_task_etl = celery_tasks_running()
    if not id_task_etl:
        db = ManageDB(file_db=file_db)
        # Its owner decides, so a load that was cut off gets all its chances again
        db.set_times_continued(0)
        # A worker that is starting does not tell what waits. With the state, a load that was asked
        # for twice sees that the first one did the work
        task = discogs_etl.delay(state=db.state())
        id_task_etl = task.id
    return jsonify({"success": True, "task_id": id_task_etl})


@app.route("/task_etl_id")
def get_task_ETL_id():
    """Retrieves the ID of the current ETL task.

    This route returns the ID of the currently running ETL task, or None if no task is active.
    """
    global id_task_etl
    id_task_etl = celery_tasks_running()
    return jsonify({"success": True, "task_id": id_task_etl})


@app.route("/simulate_etl", methods=["POST"])
def start_simulate_ETL():
    """Starts a simulated ETL task.

    This route initiates a simulated ETL task using Celery and redirects to the configuration page.
    If a task is already running, it reuses the existing task ID.
    """
    global id_task_etl
    id_task_etl = celery_tasks_running()
    if not id_task_etl:
        task = simulate_etl.delay()
        id_task_etl = task.id
    return redirect(url_for("config_page"))


@app.route("/check_task/<task_id>", methods=["GET"])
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
    else:
        answer = task["result"] if isinstance(task["result"], dict) else {}
    return jsonify(answer | {"status": task["status"]})


if __name__ == "__main__":
    app.run(port=5000)
