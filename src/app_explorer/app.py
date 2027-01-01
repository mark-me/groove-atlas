"""The web app: its set-up, and the routes of the pages of the collection."""

import datetime
import os
import random
from pathlib import Path

from flask import (
    Flask,
    abort,
    g,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from app_explorer.analytics import (
    Around,
    FIRST,
    PHONE,
    QTY_OVER,
    QTY_GALAXY,
    QTY_JUST_IN,
    QTY_ARTISTS,
    QTY_LISTED,
    QTY_NEARLY,
    QTY_NEW,
    QTY_PER_ARTIST,
    QTY_PHONE,
    QTY_PER_STEP,
    QTY_RECORDS,
    QTY_ROW,
    QTY_STARTS,
    QTY_TIED,
    TIES,
    TIMES,
    WIDE,
    Album,
    Artists,
    Desk,
    Duos,
    Discover,
    Evening,
    Families,
    Figures,
    HowLong,
    Instruments,
    Labels,
    Network,
    People,
    Places,
    Plants,
    Pressings,
    Prices,
    Release,
    Shop,
    Songs,
    Today,
    Tuner,
    Value,
    Wanted,
    WhoPlayed,
    artists_of,
    balloons,
    birthdays,
    browse,
    choose_work,
    first_of_station,
    COVER,
    first_page,
    galaxies_page,
    galaxies_of,
    goes_on_with,
    guess,
    label_missing,
    last_step,
    line_up,
    look_for,
    money,
    names_like,
    nearly_complete,
    queues,
    radars,
    rays,
    records_of,
    QTY_SECOND,
    QTY_SPOTS,
    Scenes,
    second_record,
    Studios,
    Styles,
    search,
    sides,
    signed,
    sounds_like,
    spots_on_map,
    stairs,
    station_of,
    videos_of,
    wave,
    way,
    white_spots,
    works,
    worth_finding,
    years_with_page,
    Trip,
    Universe,
    trip,
    YEARS,
)
from app_explorer.about import blueprint as about_page, data_at
from app_explorer.analytics import year_in_records as story_of
from app_explorer.analytics.stars import Stars
from app_explorer.choices import ChoicesError
from app_explorer.currency import other_than_account, symbol
from app_explorer.explorer_page import blueprint as explorer
from app_explorer.help import blueprint as help_pages
from app_explorer.hidden import HiddenError, bring_back, hide
from app_explorer.label_choice import LabelsError, turn_off, turn_on
from app_explorer.login import add_login, is_guest, may_open
from app_explorer.names import is_label, name_without_page, number_at_label, plain_name
from app_explorer.navigation import PAGES, PARTS, guide, help_about, place
from app_explorer.settings import asks_wikidata, load_installation, load_settings, make_settings_file
from app_explorer.sets_page import blueprint as sets_page
from app_explorer.settings_page import blueprint as settings_page
from app_explorer.shopping import found_album, look_for_album, shopping_keys
from app_explorer.trip import TripError, go_to_year
from app_explorer.whats_new import address as news_address, blueprint as whats_new, for_page as news_for, remember_first
from log_config import logging

logger = logging.getLogger(__name__)

file_db = load_installation()["db_file"]
make_settings_file()

app = Flask(
    __name__,
    template_folder=f"{os.getcwd()}/src/app_explorer/templates",
    static_folder=f"{os.getcwd()}/src/app_explorer/static",
)
# First, so nothing is answered before someone is logged in
add_login(app, file_db)
app.register_blueprint(about_page)
app.register_blueprint(explorer)
app.register_blueprint(help_pages)
app.register_blueprint(sets_page)
app.register_blueprint(settings_page)
app.register_blueprint(whats_new)


def _has(kind) -> bool:
    """Whether the collection has something of a kind, such as `Scenes`."""
    return Path(file_db).exists() and kind(file_db=file_db).are_there()


# The tabs that are only there with something to show: without a scene or a family there is none for them, with few
# styles none for the map, with few records none for a time or for a trip, and without albums or before
# a load with them no galaxies and no stars to fly to
TABS_WITH = {"galaxies": (Universe,), "explorer.page": (Stars,), "scenes": (Scenes, Families), "styles": (Styles,), "how_long": (HowLong,), "trip_through_time": (Trip,)}


def tabs_of(part) -> list:
    """The tabs to show of a part of the menu. One alone is not shown, and a page outside the parts has none."""
    if part is None:
        return []
    tabs = [tab for tab in part.tabs if may_open(tab.endpoint) and (tab.endpoint not in TABS_WITH or any(_has(kind) for kind in TABS_WITH[tab.endpoint]))]
    return tabs if len(tabs) > 1 else []


def is_looked_for(album: dict) -> bool:
    """Whether an album that is missing is on the shopping list, for the button of each."""
    if "shopping" not in g:
        g.shopping = shopping_keys(file_db)
    return (album["type"], album["id"]) in g.shopping


app.jinja_env.globals.update(
    is_looked_for=is_looked_for,
    name_without_page=name_without_page, is_label=is_label, number_at_label=number_at_label,
    menu_parts=PARTS, place=place, guide=guide, help_about=help_about,
    has_collection=lambda: Path(file_db).exists(),
    data_at=data_at, tabs_of=tabs_of, has_scenes=lambda: _has(Scenes), has_families=lambda: _has(Families), has_evening=lambda: _has(Evening),
)
app.jinja_env.filters["plain_name"] = plain_name
app.jinja_env.filters["money"] = money
app.jinja_env.filters["signed"] = signed
app.jinja_env.filters["symbol"] = symbol
app.jinja_env.filters["way"] = way
# For the foot of each page. The image knows its version; the app run from source does not.
app.jinja_env.globals.update(
    app_version=os.environ.get("APP_VERSION") or "dev", year=lambda: datetime.date.today().year, news_for=news_for, news_address=news_address,
)
remember_first(file_db, app.jinja_env.globals["app_version"])

# What shows the collection: the pages, and what their scripts ask for
COLLECTION_PAGES = PAGES | {
    "home_search", "search_over", "artists_search", "artists_more", "in_the_shop_search", "songs_search", "collection_items_search", "collection_items_more", "discover_more",
    "universe_artists", "record_videos", "sets.find", "sets.between", "sets.track", "sets.change",
    "explorer.place", "explorer.star", "explorer.artist", "explorer.record", "explorer.sky", "explorer.all_stars", "explorer.light", "explorer.sound", "explorer.course", "explorer.road",
}

# On the page of a record: how many that are like it, and that you miss by its artist
QTY_ALIKE, QTY_MISSING = 6, 3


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
        return redirect(url_for("settings.page"))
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


# What an address of the first page could have of the galaxies, which are now a page of their own
OF_GALAXIES = ("galaxy", "album", "artist", "missed", "until")


@app.route("/")
@app.route("/home")
def home():
    """Home page.

    This route renders a card for each part of the app with something of today. With a text to search for (`q`), what was found takes their place, or all
    of one kind (`kind`, such as `songs`).
    The query can also have the record that may be forgotten to show `another` one than, or the key of what you may
    not know (`find`) to show another one than, empty to have it worked out. What an address from before
    v0.25.0 has of the galaxies leads to their own page.
    """
    if kept := {name: request.args[name] for name in OF_GALAXIES if name in request.args}:
        return redirect(url_for("galaxies", **kept))
    return render_template(
        "home.html",
        **first_page(
            file_db,
            today(),
            is_guest(),
            another=request.args.get("another", type=int),
            find=request.args.get("find"),
        ),
        qty_just_in=QTY_JUST_IN,
        found=search(file_db, request.args.get("q", ""), kind=request.args.get("kind")),
    )


@app.route("/galaxies")
def galaxies():
    """The albums as stars, those that belong together in a galaxy.

    The query can have the `galaxy` to open, the `album` to show a card of, the name of an `artist` to light up, the
    album you miss (`missed`, such as `master-123`) to show a card of, or the year `until` which to show how the collection grew.
    """
    return render_template(
        "galaxies.html",
        **galaxies_page(
            file_db,
            galaxy=request.args.get("galaxy", type=int),
            album=request.args.get("album", type=int),
            artist=request.args.get("artist", ""),
            until=request.args.get("until", type=int),
            missed=request.args.get("missed", ""),
        ),
        title="Galaxies",
    )


@app.route("/home_search")
def home_search():
    """What the search on the home page finds, for the page to show while you type.

    Without a text (`q`) it is empty, which brings the rest of the page back.
    """
    found = search(file_db, request.args.get("q", ""))
    answer = make_response(render_template("home_found.html", found=found) if found else "")
    # So the way back from an artist or a record leads to what was found
    answer.headers["HX-Replace-Url"] = url_for("home", q=found["text"] if found else None)
    return answer


@app.route("/search")
def search_over():
    """HTMX: the first of each kind with what you type (`q`) in its name, for the search over every page. Empty without a text."""
    return render_template("search.html", found=search(file_db, request.args.get("q", ""), qty=QTY_OVER))


@app.route("/universe_artists")
def universe_artists():
    """HTMX: the names to choose from while you type who to light up in the galaxies (`artist`)."""
    return render_template("universe_artists.html", names=names_like(file_db, request.args.get("artist", "")))


def today() -> datetime.date:
    """The day that decides what the pages of the collection open with."""
    return datetime.date.today()


def asked_for(kind: str) -> dict:
    """What the address asks for on **Artists** or **Records**: see `browse`.

    The query has the genre and the style of the station (`genre`, `style`), or a text to search for
    (`q`), and how many to show (`shown`).

    Args:
        kind (str): `artists` or `collection_items`, the endpoint of the page.
    """
    return browse(
        file_db,
        kind,
        genre=request.args.get("genre"),
        style=request.args.get("style"),
        text=request.args.get("q", ""),
        qty=request.args.get("shown", QTY_PER_STEP, type=int),
    )


def browse_page(kind: str, title: str) -> str:
    """The page **Artists** or **Records**: one of today, and the tuner with what is on it.

    With `another`, the id of the one that is shown, it opens with one at random.
    """
    asked = asked_for(kind)
    another = request.args.get("another", type=int)
    db_today, day = Today(file_db=file_db), today() if another is None else None
    choose = db_today.artist if kind == "artists" else db_today.record
    return render_template(
        "browse/page.html",
        **asked,
        # The list of the station is on the page while searching, for when the field is emptied
        on_station=first_of_station(file_db, asked) if asked["text"] else asked["found"],
        qty_all=len(artists_of(asked["records"])) if kind == "artists" else len(asked["records"]),
        opener=choose(asked["records"], day, another),
        line_up=line_up(asked["station"]["artists"]) if kind == "artists" else [],
        title=title,
    )


def browse_search(kind: str):
    """What a search finds, for the page to show while you type. Empty without a text."""
    asked = asked_for(kind)
    answer = make_response(render_template("browse/found.html", **asked) if asked["text"] else "")
    answer.headers["HX-Replace-Url"] = url_for(kind, **asked["choice"])
    return answer


def browse_more(kind: str):
    """The last step of the list, for the page to add to what it shows."""
    asked = asked_for(kind)
    listed = asked["found"]["shown"]
    answer = make_response(render_template("browse/more.html", **asked, added=last_step(listed)))
    # So the way back from an artist or a record leads to as long a list
    answer.headers["HX-Replace-Url"] = url_for(kind, **asked["choice"], shown=len(listed))
    return answer


@app.route("/artists")
def artists():
    """The artists in the collection: see `browse_page`."""
    return browse_page("artists", title="Artists")


@app.route("/artists_all")
def artists_all():
    """Where the list of all artists was."""
    return redirect(url_for("artists"))


@app.route("/artists_search")
def artists_search():
    """HTMX: the artists that a search finds."""
    return browse_search("artists")


@app.route("/artists_more")
def artists_more():
    """HTMX: the next artists of a station or a search."""
    return browse_more("artists")


@app.route("/artist/<int:id_artist>")
def artist(id_artist):
    """Artist details page.

    This route renders the artist details page, displaying information about a specific artist
    and their releases in the user's collection.

    Args:
        id_artist (int): The ID of the artist.
    """
    artists = Artists(file_db=file_db)
    dict_artist = artists.artist(id_artist=id_artist)
    if dict_artist is None:
        abort(404)
    person = People(file_db=file_db).person(id_artist=id_artist)
    made = artists.not_in_collection(id_artist)
    is_on = asks_wikidata(load_settings())
    genres, styles = ([label["name"] for label in dict_artist["labels"] if label["is_genre"] == is_genre] for is_genre in (True, False))
    return render_template(
        "artists/artist.html",
        artist=dict_artist,
        station=station_of(request.args.get("genre"), request.args.get("style"), genres, styles),
        orbits=Around(file_db=file_db).orbits(id_artist, similar=dict_artist["artists_similar"]),
        work=choose_work(
            works(artists.records(id_artist), made["all"]),
            chosen=request.args.get("work"),
            qty=request.args.get("shown", QTY_PER_STEP, type=int),
        ),
        qty_hidden=made["qty_hidden"],
        appears_on=artists.appears_on(id_artist=id_artist),
        releases_loaded=artists.releases_loaded(id_artist=id_artist),
        on_records=person["records"] if person else [],
        made=person["made"] if person else [],
        career=galaxies_of(file_db, id_artist, person),
        has_connections=artists.has_connections(id_artist=id_artist),
        can_fly=id_artist in Stars(file_db=file_db).of_artists(),
        in_scenes=Scenes(file_db=file_db).of_person(id_artist),
        comes_from=Places(file_db=file_db).of_artist(id_artist) if is_on else None,
        who_played=WhoPlayed(file_db=file_db).of_band(id_artist, with_kinds=is_on),
        title=plain_name(dict_artist["name_artist"]),
    )


@app.route("/collection_items")
def collection_items():
    """The records in the collection: see `browse_page`."""
    return browse_page("collection_items", title="Records")


@app.route("/collection_items_all")
def collection_items_all():
    """Where the list of all records was."""
    return redirect(url_for("collection_items"))


@app.route("/collection_items_search")
def collection_items_search():
    """HTMX: the records that a search finds."""
    return browse_search("collection_items")


@app.route("/collection_items_more")
def collection_items_more():
    """HTMX: the next records of a station or a search."""
    return browse_more("collection_items")


@app.route("/collection_item/<int:id_release>")
def collection_item(id_release: int):
    """Collection item details page.

    This route renders the collection item details page for a given release ID.

    Args:
        id_release (int): The ID of the release.
    """
    record = Release(id_release=id_release, file_db=file_db)
    release = record.data()
    if release is None:
        abort(404)
    tuner = Tuner(file_db=file_db)
    records = tuner.records()
    pressings = tuner.by_pressing(records)
    # A station can have it by another pressing of the album
    this = pressings.get(id_release, {"id_release": id_release, "genres": (), "styles": ()})
    close = record.close(pressings)
    first = next((artist for artist in release["artists"] if artist["name_artist"]), None)
    songs = Songs(file_db=file_db).of_record(id_release)
    return render_template(
        "collection_items/collection_item.html",
        item=release,
        station=station_of(
            request.args.get("genre"),
            request.args.get("style"),
            this["genres"],
            this["styles"],
        ),
        people=People(file_db=file_db).with_others(id_release=id_release),
        makers=People(file_db=file_db).makers_of(id_release),
        studios=Studios(file_db=file_db).of_record(id_release),
        in_scenes=Scenes(file_db=file_db).of_record(id_release),
        can_fly=Stars(file_db=file_db).of_record(id_release) is not None,
        turntable=sides([track | {"song": songs.get(place)} for place, track in enumerate(release["tracks"])], release["videos"]),
        pressings=record.pressings(),
        pressed=Pressings(file_db=file_db).of_record(id_release, release["year_music"]),
        close=close,
        goes_on=goes_on_with(file_db, record, pressings),
        alike=sounds_like(records, this["id_release"], QTY_ALIKE, without=tuple(one["id_release"] for one in close)),
        first=first,
        missing=Artists(file_db=file_db).not_in_collection(first["id_artist"])["missing"][:QTY_MISSING] if first else [],
        title=release["title"],
    )


@app.route("/collection_item/<int:id_release>/videos")
def record_videos(id_release: int):
    """The videos of a record as JSON, in the order in which the television plays them.

    Args:
        id_release (int): The ID of the release.
    """
    return jsonify(videos_of(Release(id_release=id_release, file_db=file_db)))


def asked_of_discover() -> dict:
    """What the address asks for on **Discover**: see `look_for`.

    The query can have a `decade`, a `genre`, `all=1` for more than a few of each artist,
    `wantlist=only` or `without`, and how many covers to show (`shown`).
    """
    return look_for(
        file_db,
        genre=request.args.get("genre"),
        decade=request.args.get("decade", type=int),
        wantlist=request.args.get("wantlist"),
        has_all=request.args.get("all") == "1",
        qty=request.args.get("shown", QTY_PER_STEP, type=int),
    )


@app.route("/discover")
def discover():
    """Discover page.

    This route renders an album worth finding, and what the artists in the collection made that is
    not in it, the best known first. For what the query can have, see `asked_of_discover`. The album
    does not follow it: that is the one of today, the one in `worth` (such as `master-202`) as long as
    it is missing, or with `another` one at random that is not this one. Who is nearly complete does not
    follow it either.
    """
    def album_in(name: str) -> tuple | None:
        type_album, _, id_album = request.args.get(name, "").partition("-")
        return (type_album, int(id_album)) if id_album.isdecimal() else None

    asked = asked_of_discover()
    hidden, hidden_wrong = [], None
    try:
        hidden = Discover(file_db=file_db).hidden()
    except HiddenError as e:
        hidden_wrong = str(e)
    return render_template(
        "discover/page.html",
        **asked,
        worth=worth_finding(file_db, today(), this=album_in("worth"), not_this=album_in("another")),
        radars=radars(file_db, asked),
        nearly=nearly_complete(file_db, is_on=asks_wikidata(load_settings())),
        qty_nearly=QTY_NEARLY,
        hidden=hidden,
        hidden_wrong=hidden_wrong,
        qty_per_artist=QTY_PER_ARTIST,
        qty_phone=QTY_PHONE,
        title="Discover",
    )


@app.route("/where_next")
def where_next():
    """Where next?: who deserves a second record, and the styles that the collection hardly has."""
    return render_template(
        "discover/next.html",
        second=second_record(file_db), qty_second=QTY_SECOND, spots=white_spots(file_db), qty_spots=QTY_SPOTS, has_map=Styles(file_db=file_db).are_there(), title="Where next?",
    )


@app.route("/evening")
def evening():
    """An evening of records: from one artist to another, along records that have something of each other.

    The query has the artists by their id (`from`, `to`) or by a name (`from_q`, `to_q`), which leads to
    the address with the ids. Without them it is the evening of today.
    """
    db = Evening(file_db=file_db)
    if not db.are_there():
        # With few records nothing ties them. The tab then has the sets, which can always be made
        return redirect(url_for("sets.every"))
    artists = db.artists()

    def chosen(key: str) -> tuple:
        """The artist asked for, and the candidates when a name fits several."""
        if key in request.args:
            id_artist = request.args.get(key, type=int)
            return (id_artist, []) if id_artist in artists else abort(404)
        found = db.find(request.args.get(f"{key}_q", ""))
        return (found[0], []) if len(found) == 1 else (None, found)

    (id_from, from_candidates), (id_to, to_candidates) = chosen("from"), chosen("to")
    if id_from and id_to and not {"from", "to"} <= set(request.args):
        return redirect(url_for("evening", **{"from": id_from, "to": id_to}))
    asked = bool({"from", "to", "from_q", "to_q"} & set(request.args))
    if not asked:
        id_from, id_to = db.of_today(today()) or (None, None)
    return render_template(
        "discover/evening.html",
        artists=artists,
        id_from=id_from,
        id_to=id_to,
        candidates={"from": from_candidates, "to": to_candidates},
        evening=db.between(id_from, id_to) if id_from and id_to else None,
        is_today=not asked,
        title=f"From {artists[id_from]} to {artists[id_to]}" if id_from and id_to else "An evening",
    )


@app.route("/how_long")
def how_long():
    """Three records that fit the `time` there is. `without` has the releases of the three before, to get others."""
    db = HowLong(file_db=file_db)
    times = db.times()
    time = request.args.get("time") or (FIRST if FIRST in times else next(iter(times), FIRST))
    if time not in TIMES:
        abort(404)
    before = {int(id_) for id_ in request.args.get("without", "").split("-") if id_.isdecimal()}
    return render_template("discover/how_long.html", times=times, time=time, found=db.three(time, before), title="How long do you have?")


@app.route("/guess")
def guess_the_record():
    """Guess the record. The query has all there is to know of a game, so nothing is kept.

    That is the `kind` of question, the `game`, a number that decides the questions, the `number` of the question, the
    `step` of the cover, the `answer` by its place, and the `points` before it. Without a `game` a new one begins.
    """
    number = {name: request.args.get(name, 0, type=int) for name in ("number", "step", "points")}
    game = request.args.get("game", type=int)
    return render_template(
        "discover/guess.html",
        question=guess(
            file_db, request.args.get("kind", COVER), random.randrange(1_000_000) if game is None else game, answer=request.args.get("answer", type=int), **number,
        ),
        title="Guess the record",
    )


@app.route("/in_the_shop")
def in_the_shop():
    """In the shop: whether you have a record (`q`), and which albums you look for (`mine` for only those you chose)."""
    shop = Shop(file_db=file_db)
    # The button sends its own after what the search field is to keep
    only_mine = request.args.getlist("mine")[-1:] == ["1"]
    return render_template(
        "discover/shop.html",
        found=shop.find(request.args.get("q", "")),
        to_look_for=shop.to_look_for(only_mine),
        only_mine=only_mine,
        last_load=Value(file_db=file_db).last_load(),
        title="In the shop",
    )


@app.route("/in_the_shop_search")
def in_the_shop_search():
    """HTMX: whether you have what you type (`q`). Empty without a text."""
    found = Shop(file_db=file_db).find(request.args.get("q", ""))
    answer = make_response(render_template("discover/shop_found.html", found=found) if found else "")
    # So the way back from an album leads to what was found, and so does choosing a button
    answer.headers["HX-Replace-Url"] = url_for("in_the_shop", q=found["text"] if found else None, mine=request.args.get("mine"))
    return answer


@app.route("/songs")
def songs():
    """The songs that are there by more than one artist, or those with a text in their title (`q`)."""
    db = Songs(file_db=file_db)
    return render_template(
        "songs/songs.html", found=db.find(request.args.get("q", "")), has_looked=db.has_looked(), title="Songs",
    )


@app.route("/songs_search")
def songs_search():
    """HTMX: the songs with what you type (`q`) in their title."""
    found = Songs(file_db=file_db).find(request.args.get("q", ""))
    answer = make_response(render_template("songs/songs_found.html", found=found))
    # So the way back from a song leads to what was found
    answer.headers["HX-Replace-Url"] = url_for("songs", q=found["text"] or None)
    return answer


@app.route("/song/<key>")
def song(key: str):
    """Page of a song, with the albums that have it.

    Args:
        key (str): What a load calls it: its title, and who wrote it when there is another song with that title.
    """
    found = Songs(file_db=file_db).song(key)
    if found is None:
        abort(404)
    return render_template("songs/song.html", song=found, title=found["title"])


@app.route("/discover_more")
def discover_more():
    """The last step of the covers of **Discover**, for the page to add to what it shows."""
    asked = asked_of_discover()
    listed = asked["found"]["shown"]
    answer = make_response(render_template("discover/more.html", **asked, added=last_step(listed)))
    # So the way back from an album leads to as long a list
    answer.headers["HX-Replace-Url"] = url_for("discover", **asked["chosen"], shown=len(listed))
    return answer


@app.route("/album/<any(master, release):type_album>/<int:id_album>")
def album(type_album: str, id_album: int):
    """Page of an album that is missing.

    One that is in the collection by now leads to the record, and one without details to Discogs.

    Args:
        type_album (str): `master`, or `release` for what came out in one version only.
        id_album (int): Its id at Discogs, among those of that type.
    """
    missed = Album(type_album, id_album, file_db=file_db)
    id_release = missed.owned()
    if id_release is not None:
        return redirect(url_for("collection_item", id_release=id_release))
    listed = missed.listed()
    if listed is None:
        abort(404)
    found = missed.data()
    if found is None:
        return redirect(listed["url_discogs"])
    return render_template(
        "album.html",
        item=found,
        listed=listed,
        is_hidden=missed.is_hidden(),
        people=People(file_db=file_db).you_know([by["id_artist"] for by in found["artists"]], found["credits"]),
        turntable=sides(found["tracks"], found["videos"]),
        title=found["title"],
    )


# What a button of an album that is missing does: the file it changes, how, whether that puts the album in it, and
# the page that says what is wrong with the file
CHOICES = {
    "hide": ("hidden.yml", hide, True, "Discover"),
    "bring_back": ("hidden.yml", bring_back, False, "Discover"),
    "look_for": ("shopping.yml", look_for_album, True, "In the shop"),
    "found": ("shopping.yml", found_album, False, "In the shop"),
}


@app.route("/album/<any(master, release):type_album>/<int:id_album>/<any(hide, bring_back, look_for, found):action>", methods=["POST"])
def change_choice(type_album: str, id_album: int, action: str):
    """Hides an album that is missing or puts it on the shopping list, or undoes that. Says as JSON what went wrong.

    Args:
        type_album (str): `master`, or `release` for what came out in one version only.
        id_album (int): Its id at Discogs, among those of that type.
        action (str): One of `CHOICES`.
    """
    file, change, adds, page = CHOICES[action]
    try:
        if adds:
            listed = Album(type_album, id_album, file_db=file_db).listed()
            if listed is None:
                return jsonify({"problem": "This album is not in a list of any of your artists or labels any more."}), 404
            change(file_db, listed)
        else:
            change(file_db, type_album, id_album)
    except ChoicesError:
        return jsonify({"problem": f"The file {file} cannot be used, so nothing has changed. {page} says why."}), 409
    except OSError as e:
        logger.error(f"Cannot write {file}: {e}")
        return jsonify({"problem": f"The app cannot write {file}, so nothing has changed. The log says why."}), 500
    return jsonify({"success": True})


@app.route("/connections")
def connections():
    """Connections page.

    This route renders the network around one artist, or the way from one artist to another. The
    query has the artist to put in the middle (`artist`, or `q` for a name), the kinds of tie that
    count (`ties`), and the artist to find the way to (`to`, or `to_q` for a name). Without an
    artist it opens with the best connected one, and with `another`, the id of the one that is
    shown, it leads to one at random.
    """
    network = Network(file_db=file_db)
    if "another" in request.args:
        other = network.another(request.args.get("another", type=int))
        # To an address of their own, so going back leads to the same one
        return redirect(url_for("connections", artist=other["id_artist"] if other else None, ties=request.args.get("ties")))
    given = request.args.get("ties")
    ties = [tie for tie in TIES if given is None or tie in given.split(",")]

    def chosen(key_id: str, key_name: str) -> tuple:
        """The artist asked for by id or name, and the candidates when a name fits several."""
        if key_id in request.args:
            artist = network.artists.get(request.args.get(key_id, type=int))
            return artist or abort(404), []
        found = network.find(request.args.get(key_name, ""))
        return (found[0], []) if len(found) == 1 else (None, found)

    asked, candidates = chosen("artist", "q")
    target, target_candidates = chosen("to", "to_q") if asked else (None, [])
    shown = {
        "network": network, "tie_names": TIES, "ties": ties, "candidates": candidates, "target_candidates": target_candidates,
        # In every address on the page, once someone has chosen
        "kept": ",".join(ties) if len(ties) < len(TIES) else None,
    }
    if not network.links:
        return render_template("connections/none.html", title="Connections")
    starts = [] if asked else network.best_connected()
    centre = asked or starts[0]
    if target:
        way = network.way(centre["id_artist"], target["id_artist"], set(ties))
        title = f"From {centre['name_artist']} to {target['name_artist']}"
        return render_template("connections/way.html", centre=centre, target=target, way=way, title=title, **shown)
    around = network.around(centre["id_artist"], set(ties))
    is_person = not centre["in_collection"] and People(file_db=file_db).person(centre["id_artist"]) is not None
    return render_template(
        "connections/around.html",
        centre=centre,
        around=around,
        pictures={
            name: network.picture(centre["id_artist"], around, set(ties), size) for name, size in (("wide", WIDE), ("phone", PHONE))
        },
        # Only when the app chose who is in the middle: why, and where else to begin
        is_start=not asked,
        starts=starts[1 : QTY_STARTS + 1],
        has_another=not asked and network.another(centre["id_artist"]) is not None,
        page="artist" if centre["in_collection"] else "person" if is_person else None,
        title=f"Connections of {centre['name_artist']}",
        **shown,
    )


@app.route("/figures")
def figures():
    """The years of Figures.

    This route renders how many records are from each year, and how many were added in each. The
    query can have a year to show the records of: `music` or `pressing`, 0 for those without one, or
    `added`. With `years=pressings` the first picture is about the pressings, as with a `pressing`.
    """
    # Until v0.7.0 the value was on this page too, with choices of its own
    if not {"music", "pressing", "years", "added"} & set(request.args) and {"since", "by", "group"} & set(request.args):
        return redirect(url_for("figures_value", **request.args))
    db_figures = Figures(file_db=file_db)
    music, pressing, added = (request.args.get(name, type=int) for name in ("music", "pressing", "added"))
    of_pressings = music is None and (pressing is not None or request.args.get("years") == "pressings")
    counted = db_figures.pressings() if of_pressings else db_figures.music()
    return render_template(
        "figures.html",
        by="pressing" if of_pressings else "music",
        counted=counted,
        rays=rays(counted["years"]),
        decades=db_figures.decades(),
        added=db_figures.added(),
        chosen=db_figures.chosen(music, pressing, added),
        years_with_page=years_with_page(file_db, today()),
        birthdays=birthdays(file_db, records_of(file_db), today().year),
        this_year=today().year,
        trip=trip(file_db, is_guest()),
        title="Years",
    )


@app.route("/trip", methods=["GET", "POST"])
def trip_through_time():
    """A trip through time: a record for each year of music.

    The query can have another `year` than the one you are at, and `another` record of it. With POST the `year` is
    kept, for the next time, and apart for guests. Without the script of the app only the address has it.
    """
    year, wrong = request.values.get("year", type=int), None
    if request.method == "POST":
        if year is None:
            abort(400)
        try:
            go_to_year(file_db, is_guest(), year)
        except TripError:
            wrong = "cannot be used"
        except OSError as e:
            logger.error(f"Cannot write where someone is on the trip: {e}")
            wrong = "cannot be written"
    found = trip(file_db, is_guest(), year, request.args.get("another", 0, type=int))
    if found is None:
        return render_template("trip_none.html", qty_years=YEARS, title="A trip through time")
    answer = make_response(render_template("trip.html", trip=found, wrong=wrong, title="A trip through time"))
    if request.method == "POST":
        # Without the year, what is kept is there again after going back
        answer.headers["HX-Replace-Url"] = url_for("trip_through_time", year=year if wrong else None)
    return answer


@app.route("/figures/year/<int:year>")
def year_in_records(year: int):
    """What a year brought: the albums that came in, and what was new with them.

    Args:
        year (int): The year. One in which the collection was being entered has no page.
    """
    years = years_with_page(file_db, today())
    if year not in years:
        abort(404)
    return render_template(
        "year_in_records.html",
        found=story_of(file_db, records_of(file_db), year, today()),
        years=years,
        this_year=today().year,
        qty_new=QTY_NEW,
        qty_galaxy=QTY_GALAXY,
        qty_tied=QTY_TIED,
        title=f"{year} in records",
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
    """The records that many people want and few have, and the special pressings: those of the kind in `pressing=`.

    With `all=1` every record of that kind is there, and otherwise the first.
    """
    wanted = Wanted(file_db=file_db).records()
    return render_template(
        "figures_rare.html",
        wanted=wanted,
        queues=queues(wanted["records"]) if wanted else None,
        special=Pressings(file_db=file_db).special(request.args.get("pressing"), with_all="all" in request.args),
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
        has_duos=Duos(file_db=file_db).has_any(),
        title="People",
    )


@app.route("/person/<int:id_artist>")
def person(id_artist: int):
    """Page of someone on the records, or that of the artist when the collection has one.

    Args:
        id_artist (int): The id of the person at Discogs.
    """
    people = People(file_db=file_db)
    found = people.person(id_artist=id_artist)
    if found is None:
        abort(404)
    if found["has_artist_page"]:
        return redirect(url_for("artist", id_artist=id_artist))
    return render_template(
        "people/person.html",
        person=found,
        about=people.about(found),
        labels=people.labels_of_maker(id_artist),
        career=galaxies_of(file_db, id_artist, found),
        has_connections=Artists(file_db=file_db).has_connections(id_artist=id_artist),
        in_scenes=Scenes(file_db=file_db).of_person(id_artist),
        title=found["name_artist"],
    )


@app.route("/instruments")
def instruments():
    """The instruments on the records, on a stage and as a list."""
    return render_template(
        "people/instruments.html",
        found=Instruments(file_db=file_db).on_stage(),
        qty_listed=QTY_LISTED,
        has_duos=Duos(file_db=file_db).has_any(),
        title="Who plays what",
    )


@app.route("/instrument/<key>")
def instrument(key: str):
    """Page of an instrument, with who plays it. With a `page` it has all players, and otherwise the first.

    Args:
        key (str): What the instrument is called in the address, such as "double-bass".
    """
    found = Instruments(file_db=file_db).instrument(key, request.args.get("page", type=int))
    if found is None:
        abort(404)
    return render_template("people/instrument.html", instrument=found, title=found["name"])


@app.route("/duos")
def duos():
    """Who played together for several artists. With a `page` it has all duos, and otherwise the first."""
    found = Duos(file_db=file_db)
    return render_template(
        "people/duos.html", found=found.all(request.args.get("page", type=int)), has_duos=found.has_any(), qty_artists=QTY_ARTISTS, title="Duos",
    )


@app.route("/scenes")
def scenes():
    """The scenes: groups of people who kept playing together, on records by several artists."""
    db = Scenes(file_db=file_db)
    if not db.are_there() and Families(file_db=file_db).are_there():
        return redirect(url_for("families"))
    return render_template("scenes/scenes.html", scenes=db.all(), has_looked=db.table_exists("scene"), title="Scenes")


@app.route("/label/<int:id_label>", methods=["GET", "POST"])
def label(id_label: int):
    """Page of a label, with its albums in the collection and who made them.

    With POST the page is to show what is missing of the label, for `missing=show`, or to stop that. The
    answer is the page, which says what went wrong when it did.

    Args:
        id_label (int): The id of the label at Discogs.
    """
    found = Labels(file_db=file_db).label(id_label)
    if found is None:
        abort(404)
    is_on, not_changed = asks_wikidata(load_settings()), False
    if request.method == "POST":
        try:
            if request.form.get("missing") == "show":
                turn_on(file_db, id_label, found["name"])
            else:
                turn_off(file_db, id_label)
        except (LabelsError, OSError) as e:
            logger.error(f"Cannot change labels.yml: {e}")
            not_changed = True
    return render_template(
        "collection_items/label.html",
        label=found,
        origins=Places(file_db=file_db).of_label(found) if is_on else None,
        missing=label_missing(file_db, id_label, is_on),
        not_changed=not_changed,
        qty_row=QTY_ROW,
        title=found["name"],
    )


@app.route("/scene/<int:id_artist>")
def scene(id_artist: int):
    """Page of a scene, with its people on a tape and its records.

    Args:
        id_artist (int): The id of its first person. That of another one leads to the scene they are in.
    """
    db = Scenes(file_db=file_db)
    id_scene = db.id_of(id_artist)
    if id_scene is None:
        # The records that made it can have left the collection
        return render_template("scenes/gone.html", title="No scene any more"), 404
    if id_scene != id_artist:
        return redirect(url_for("scene", id_artist=id_scene))
    found = db.scene(id_scene)
    return render_template("scenes/scene.html", scene=found, title=" & ".join(found["names"]))


@app.route("/families")
def families():
    """The band families: artists who belong together, as members went from one to another."""
    db = Families(file_db=file_db)
    return render_template("families/families.html", families=db.all(), has_looked=db.table_exists("family"), title="Families")


@app.route("/family/<int:id_artist>")
def family(id_artist: int):
    """Page of a band family, as a map. With `who=` one of them is chosen, and next to the map is how they tie the others.

    Args:
        id_artist (int): The id of its first artist. That of another one leads to the family they are in.
    """
    db = Families(file_db=file_db)
    id_family = db.id_of(id_artist)
    if id_family is None:
        return render_template("families/gone.html", are_there=db.are_there(), title="No family any more"), 404
    who = request.args.get("who", type=int)
    if id_family != id_artist:
        return redirect(url_for("family", id_artist=id_family, who=who))
    found = db.family(id_family, who)
    return render_template("families/family.html", family=found, title="The family of " + " & ".join(found["names"]))


@app.route("/styles")
def styles():
    """The map of styles. With `style=` one is chosen, and what ties it to its family is below the map.

    The white spots are on it too. Of one that is chosen, the albums to begin with are below the map.
    """
    db = Styles(file_db=file_db)
    found, name = db.map(), request.args.get("style")
    chosen = next((style for style in found["styles"] if style["name"] == name), None) if found else None
    spots = spots_on_map(found, white_spots(file_db)) if found else []
    return render_template(
        "styles.html",
        map=found,
        chosen=chosen,
        ties=db.ties(name, chosen["family"]) if chosen else [],
        spots=spots,
        spot=next((spot for spot in spots if spot["name"] == name), None),
        asked=name,
        title=f"{name} on the map of styles" if chosen or name in {spot["name"] for spot in spots} else "Styles",
    )


@app.route("/places")
def places():
    """The map of where the artists come from, the studios where records were made, and the plants that pressed them.

    The script chooses the `place` and the layer in the address. With `studios=all` every studio with
    several albums is there, and with `plants=all` every plant; otherwise the first.
    """
    is_on = asks_wikidata(load_settings())
    db = Places(file_db=file_db)
    return render_template(
        "places.html",
        is_on=is_on,
        map=db.all() if is_on and db.are_there() else None,
        studios=Studios(file_db=file_db).most(with_all=request.args.get("studios") == "all"),
        plants=Plants(file_db=file_db).most(with_all=request.args.get("plants") == "all"),
        title="Where your music comes from",
    )


@app.route("/studio/<int:id_studio>")
def studio(id_studio: int):
    """Page of a studio or a hall, with the albums that were recorded and mixed there.

    Args:
        id_studio (int): The id of it at Discogs, where it is a label.
    """
    found = Studios(file_db=file_db).studio(id_studio)
    if found is None:
        abort(404)
    return render_template("studio.html", studio=found, title=found["name"])


@app.route("/plant/<int:id_plant>")
def plant(id_plant: int):
    """Page of a pressing plant, with the records it made.

    Args:
        id_plant (int): The id of it at Discogs, where it is a label.
    """
    found = Plants(file_db=file_db).plant(id_plant)
    if found is None:
        abort(404)
    return render_template("plant.html", plant=found, title=found["name"])


if __name__ == "__main__":
    app.run(port=5000)
