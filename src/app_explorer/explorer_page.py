"""The explorer: from your own records to the artists around them, one way at a time."""

from flask import Blueprint, Response, abort, current_app, jsonify, make_response, redirect, render_template, request, url_for

from app_explorer.analytics.course import Course
from app_explorer.analytics.credited import on_album
from app_explorer.analytics.own_way import next_lines, says
from app_explorer.analytics.reasons import reasons, shown
from app_explorer.analytics.road import Road
from app_explorer.analytics.sky import Sky
from app_explorer.analytics.sound import Sound
from app_explorer.analytics.stars import Stars
from app_explorer.analytics.ways import KINDS, ONLY, QTY_WAYS, Ways
from app_explorer.asked_albums import album_at_discogs, told_before
from app_explorer.course import CourseError, follow, load_course, set_course
from app_explorer.journey import JourneyError, add_stop, begin_again, load_journey
from app_explorer.login import is_guest
from app_explorer.sets import SetsError, load_sets
from app_explorer.settings import load_installation
from log_config import logging

logger = logging.getLogger(__name__)
blueprint = Blueprint("explorer", __name__, url_prefix="/explore")
file_db = load_installation()["db_file"]

# So many stops of the logbook are shown at once
QTY_STOPS = 50
# What the explorer is called, as a place. In a sentence it is "the explorer"
NAME = "Galactic Groove"
# How you can come to an album without a way that ties it. Another album of the same star is no stop of its own
CHOSEN = ("start", "chosen", "back")
# The cookie with which ways this browser wants to see, and how long it stays, in seconds
COOKIE_ONLY, YEAR = "explorer-only", 365 * 24 * 3600


def is_part() -> bool:
    """Whether the script asks, which puts only the place on the page."""
    return "X-Groove-Atlas" in request.headers


def _name(of: str) -> str:
    """The file with the `journey` or the `course` of who asks."""
    return f"{of}-guests.yml" if is_guest() else f"{of}.yml"


def _journey() -> tuple[list, str | None]:
    """The stops so far, those of the owner or those of the guests, and what is wrong with the file."""
    try:
        return load_journey(file_db, is_guest()), None
    except JourneyError as e:
        return [], str(e)


@blueprint.route("/")
def page():
    """Where you are on your journey, or where to begin. With `begin` in the address you choose again."""
    stars = Stars(file_db)
    if not stars.are_there():
        return render_template("explorer/none.html", has_looked=stars.table_exists("star"), title=NAME)
    stops, wrong = _journey()
    if stops and "begin" not in request.args:
        last = stops[-1]
        found = (last["type"], last["id"]) if Ways(file_db).album(last["type"], last["id"]) else stars.first_album(last["star"])
        if found:
            return redirect(url_for("explorer.place", type_album=found[0], id_album=found[1]))
    text = request.args.get("q", "").strip()
    answer = {"text": text, "found": stars.find(text) if text else stars.begin(), "has_journey": bool(stops), "wrong": wrong}
    if is_part():
        return render_template("explorer/found.html", **answer)
    return render_template("explorer/begin.html", **answer, title=NAME)


@blueprint.route("/<any(master, release):type_album>/<int:id_album>", methods=["GET", "POST"])
def place(type_album: str, id_album: int):
    """An album at its star, with the ways on. With POST it becomes a stop of the logbook.

    The address can have how you came: the `kind` of way, the `person` who ties the two records or the `name` of what does, and the album
    it started `at`. What it says of that is worked out again. Or the `line` that was said when there was no reason. `again` is how many times other ways were asked for, and `only` which ways
    this browser wants from now on.
    """
    stars, ways = Stars(file_db), Ways(file_db)
    found = stars.place(type_album, id_album) if stars.table_exists("star") else None
    if found is None:
        abort(404)
    stops, wrong = _journey()
    came = _way_here(ways, found["album"], stops[-1] if stops else None)
    if request.method == "POST":
        try:
            add_stop(file_db, is_guest(), _stop(found["album"], came))
            stops, wrong = _journey()
            follow(file_db, is_guest(), found["star"]["id_star"], len(stops))
        except JourneyError as e:
            wrong = str(e)
        except CourseError:
            # `_course_from` says what is wrong
            pass
        except OSError as e:
            logger.error(f"Cannot write the logbook or the course: {e}")
            wrong = "It cannot be written. The log says why."
    is_last = bool(stops) and stops[-1]["star"] == found["star"]["id_star"]
    shown = stars.logbook(stops, None if "log" in request.args else QTY_STOPS)
    again = request.args.get("again", 0, type=int)
    before = [stop["star"] for stop in (stops[:-1] if is_last else stops)]
    only, shared = _only(), ways.shared(found["album"])
    leads = ways.from_album(found["album"], before, again, only, shared)
    # When there is nothing else either, another choice is no way out
    has_others = bool(only and not leads and ways.from_album(found["album"], before, 0, None, shared))
    course, way = _course_from(found["album"], len(stops) + (not is_last))
    if way:
        # The next step of the course is one of the ways, and the first
        leads = [way, *(one for one in leads if one["id_star"] != way["id_star"])][:QTY_WAYS]
    answer = make_response(render_template(
        "explorer/place_alone.html" if is_part() else "explorer/place.html",
        **found, sky=_for_the_sky(found, leads, stars.road(stops)) | {"course": course["places"] if course else [], "lines": next_lines(stops, request.args.get("line"))}, course=course,
        came=came or (shown[0] if is_last and shown[0]["why"] else None),
        ways=leads, only=only, has_others=has_others, songs=ways.songs(found["album"], shared),
        has_road=len({stop["star"] for stop in stops}) > 1, again=again, log=shown, qty_stops=len(stops), is_last=is_last, wrong=wrong,
        title=f"{found['star']['name']} - {NAME}",
    ))
    if "only" in request.args:
        answer.set_cookie(
            COOKIE_ONLY, only or "all", max_age=YEAR, path=blueprint.url_prefix, secure=current_app.session_interface.get_cookie_secure(current_app),
            httponly=True, samesite="Lax",
        )
    return answer


def _only() -> str | None:
    """Which ways to show, a key of `ONLY`: what the address asks for, or what this browser chose before. None for all ways."""
    asked = request.args.get("only", request.cookies.get(COOKIE_ONLY))
    return asked if asked in ONLY else None


@blueprint.route("/road")
def road():
    """For the script: the road travelled, with the stops as a list and as what the sky needs to draw them. With `set` it is the line of that set."""
    stars = Stars(file_db)
    if not stars.are_there():
        abort(404)
    try:
        sets = [one for one in load_sets(file_db) if one["tracks"]]
    except SetsError:
        # The page of the sets says what is wrong
        sets = []
    asked, reader = request.args.get("set", type=int), Road(file_db)
    one = next((one for one in sets if one["id"] == asked), None)
    stops = [] if one else _journey()[0]
    found = reader.of_set(one) if one else reader.of_journey(stops)
    return render_template("explorer/road.html", road=found, is_set=one is not None, sets=sets, brought=reader.brought(stops))


@blueprint.route("/brought")
def brought():
    """For the script: what goes when you begin a new log, with the albums that you came by and do not have."""
    return render_template("explorer/begin_again.html", brought=Road(file_db).brought(_journey()[0])) if Stars(file_db).are_there() else abort(404)


@blueprint.route("/sky")
def sky():
    """For the script: what there is to know of the stars before it draws them, as `Sky.about` gives it."""
    return Sky(file_db).about() if Stars(file_db).are_there() else abort(404)


@blueprint.route("/stars")
def all_stars():
    """For the script: all stars. The address has their version, so a browser can keep them until there are others."""
    if not Stars(file_db).are_there():
        abort(404)
    reader = Sky(file_db)
    is_this = request.args.get("v") == reader.about()["version"]
    return Response(
        reader.stars(), mimetype="application/octet-stream",
        headers={"Content-Encoding": "gzip", "Cache-Control": "private, max-age=31536000, immutable" if is_this else "no-store"},
    )


@blueprint.route("/light/<int:nth>")
def light(nth: int):
    """For the script: who a star is, by its place in the list (`nth`)."""
    stars = Stars(file_db)
    star = stars.light(nth) if stars.table_exists("star") else None
    if star is None:
        abort(404)
    return jsonify({"nth": star["nth"], "id": star["id_star"], "name": star["name"], "qty": star["qty_own"], "year": star["year"]})


@blueprint.route("/sound/<any(master, release):type_album>/<int:id_album>")
def sound(type_album: str, id_album: int):
    """For the script: the tracks of a place, as `Sound.at` gives them.

    The address can have the `person` who ties it to the album before, and `album` when the album itself was chosen. With it goes whether the answer of Discogs
    `tells` what that person did there, as the place then has another sentence.
    """
    album = Ways(file_db).album(type_album, id_album) if Stars(file_db).table_exists("star") else None
    if album is None:
        abort(404)
    person = request.args.get("person", type=int)
    tracks = Sound(file_db, _ask_videos).at(album, person, "album" in request.args)
    return jsonify({"tracks": tracks, "tells": _did_there(album, person) is not None})


def _did_there(album: dict, person: int | None) -> dict | None:
    """What someone did on an album that you do not have, when Discogs was asked for it already. Of your own the app knows it."""
    told = None if album["is_own"] else told_before(album["type"], album["id_album"])
    return on_album(told["credits"].get(person)) if told else None


def _ask_videos(type_album: str, id_album: int) -> list | None:
    found = album_at_discogs(type_album, id_album)
    return found and found["videos"]


@blueprint.route("/star/<int:id_star>", methods=["GET", "POST"])
def star(id_star: int):
    """Leads to an album of a star, with the `kind` and the `line` in the address."""
    return _lead_to(Stars(file_db).first_album(id_star), kind=request.args.get("kind"), line=request.args.get("line"))


@blueprint.route("/artist/<int:id_artist>")
def artist(id_artist: int):
    """Leads from the page of an artist to their star."""
    stars = Stars(file_db)
    id_star = stars.of_artists().get(id_artist)
    return _lead_to(stars.first_album(id_star) if id_star is not None else None, kind="start")


@blueprint.route("/record/<int:id_release>")
def record(id_release: int):
    """Leads from the page of a record to its album at its star."""
    return _lead_to(Stars(file_db).of_record(id_release), kind="start")


@blueprint.route("/course", methods=["GET", "POST"])
def course():
    """For the script: artists to set a course to, with the words `q`. With POST it is set to the `star` in the form, or dropped without one."""
    stars = Stars(file_db)
    if not stars.are_there():
        abort(404)
    if request.method == "GET":
        text = request.args.get("q", "").strip()
        return render_template("explorer/goals.html", text=text, found=stars.find(text) if text else [])
    star = None
    if "star" in request.form:
        star = stars.star(request.form.get("star", 0, type=int))
        if star is None:
            abort(404)
    try:
        set_course(file_db, is_guest(), star, len(_journey()[0]))
    except CourseError as e:
        logger.error(f"Cannot use {_name('course')}: {e}")
        return {"problem": f"The file {_name('course')} cannot be used, so nothing has changed. Ways says what is wrong in it."}, 409
    except OSError as e:
        logger.error(f"Cannot write {_name('course')}: {e}")
        return {"problem": f"The app cannot write {_name('course')}, so nothing has changed. The log says why."}, 500
    return {"success": True}


@blueprint.route("/begin", methods=["POST"])
def begin():
    """Begins a new logbook. What you look for in a shop stays on that list."""
    try:
        begin_again(file_db, is_guest())
        # It belongs to the journey that is over
        if load_course(file_db, is_guest()):
            set_course(file_db, is_guest(), None)
    except JourneyError as e:
        logger.error(f"Cannot use {_name('journey')}: {e}")
        return {"problem": f"The file {_name('journey')} cannot be used, so nothing has changed. Load this page again to see what is wrong in it."}, 409
    except CourseError as e:
        # The new logbook is there, and the page says what is wrong with the other file
        logger.error(f"Cannot use {_name('course')}: {e}")
    except OSError as e:
        logger.error(f"Cannot write {_name('journey')} or {_name('course')}: {e}")
        return {"problem": f"The app cannot write {_name('journey')}, so nothing has changed. The log says why."}, 500
    return {"success": True}


def _lead_to(album: tuple | None, **more):
    if album is None:
        abort(404)
    # 307 leaves a POST what it is
    return redirect(url_for("explorer.place", type_album=album[0], id_album=album[1], **more), code=307 if request.method == "POST" else 302)


def _course_from(album: dict, qty_stops: int) -> tuple[dict | None, dict | None]:
    """The course as the page tells it, and its first step as a way on. This place counts among the stops (`qty_stops`) before it is one.

    The first has the `name` of where it goes to, how many jumps that is from here (`qty`), None without a known way, the `places` of those stars for the
    sky, and once you are there in how many `jumps` that was. Or only what is `wrong` with the file.
    """
    try:
        goal = load_course(file_db, is_guest())
    except CourseError as e:
        return {"wrong": str(e), "places": []}, None
    # Who went on after they were there by an address, and not as a stop, still has it
    if goal is None or ("jumps" in goal and goal["star"] != album["id_star"]):
        return None, None
    reader = Course(file_db)
    steps = reader.steps(album["id_star"], goal["star"])
    jumps = goal.get("jumps", max(0, qty_stops - goal["since"]) if steps == [] else None)
    about = {"name": goal["name"], "jumps": jumps, "qty": None if steps is None else len(steps), "places": reader.places(steps or [])}
    return about, reader.next_way(album, steps or [])


def _way_here(ways: Ways, to: dict, last: dict | None) -> dict | None:
    """What ties this album to the one you came from, None for one you chose yourself.

    It has the album it started `at` and the one it led `to`, both as the logbook keeps them. The first has the name of the artist (`also_by`) when
    it is another album of theirs than the `last` stop.
    """
    kind, (type_at, _, id_at) = request.args.get("kind"), request.args.get("at", "").partition("-")
    if kind not in KINDS or type_at not in ("master", "release") or not id_at.isdecimal():
        return None
    at = ways.album(type_at, int(id_at))
    came = ways.tie(kind, request.args.get("person", type=int), at, to, request.args.get("name")) if at else None
    if came is None:
        return None
    if came["person"] is not None and came["tie"]["did"][1] == "credit" and (there := _did_there(to, came["person"])):
        tie = came["tie"] | {"did": [came["tie"]["did"][0], there["did"]], "there": {"title": there["title"], "qty": there["qty"]}}
        came |= {"tie": tie} | reasons(came["near"], tie)
    begins = _kept(at)
    if last and last["star"] == to["id_star"]:
        # You are there already, and Discogs told more since: the way began where it did
        begins |= {"also_by": by} if (by := last.get("at", {}).get("also_by")) else {}
    elif last and last["star"] == at["id_star"] and (last["type"], last["id"]) != (at["type"], at["id_album"]):
        begins["also_by"] = at["name"]
    return {name: came[name] for name in ("kind", "near", "tie", "why", "also")} | {"at": begins, "to": _kept(to)}


def _for_the_sky(found: dict, ways: list, road: list) -> dict:
    """What the script needs to draw a place, and to fly on from it. A star is its place in the list there."""
    album = found["album"]

    def is_here(one: dict) -> bool:
        return (one["type"], one["id_album"]) == (album["type"], album["id_album"])

    return {
        "star": {"nth": found["star"]["nth"], "id": found["star"]["id_star"]}, "album": f"{album['type']}-{album['id_album']}",
        "planets": [
            {"type": one["type"], "id": one["id_album"], "title": one["title"], "year": one["year"], "own": one["is_own"], "thumb": one["url_thumb"], "isHere": is_here(one)}
            for one in found["planets"]
        ],
        "belt": [[one["type"], one["id_album"], one["year"], one["is_own"]] for one in found["belt"]],
        "ways": [
            {
                "star": way["nth"], "kind": way["kind"], "from": way["at"]["title"], "also_by": None if is_here(way["at"]) else shown(album["name"]),
                # Who an unknown signal is, and whether you have it, shows only on arrival
                **({"isHidden": True, "why": way["hint"]} if way["is_hidden"] else {"name": way["name"], "isYours": way["is_yours"], "why": way["why"], "also": way["also"], "to": way["title"]}),
            }
            for way in ways
        ],
        "road": road,
    }


def _kept(album: dict) -> dict:
    return {"type": album["type"], "id": album["id_album"], "title": album["title"]}


def _stop(album: dict, came: dict | None) -> dict:
    """An album as a line of the logbook."""
    kind = request.args.get("kind")
    stop = {
        "star": album["id_star"], "name": album["name"], "type": album["type"], "id": album["id_album"], "title": album["title"],
        "kind": came["kind"] if came else kind if kind in CHOSEN else "chosen",
    }
    if came:
        stop |= {name: came[name] for name in ("tie", "at", "to")}
        if came["near"]:
            stop["near"] = came["near"]
    elif says(stop["kind"], request.args.get("line")):
        stop["line"] = request.args["line"]
    return stop
