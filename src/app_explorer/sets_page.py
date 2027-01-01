"""The pages of the sets: the list, a set, the window to choose a track, and the turntable."""

import datetime as dt

from flask import Blueprint, abort, make_response, render_template, request, url_for

from app_explorer import sets
from app_explorer.analytics import Sets
from app_explorer.analytics.sets import as_heard, heard_track
from app_explorer.asked_albums import album_at_discogs
from app_explorer.login import is_guest
from app_explorer.sets import GoneError, NotYoursError, SetsError
from app_explorer.settings import load_installation
from log_config import logging

logger = logging.getLogger(__name__)

# No title of a video is longer
MOST_LETTERS = 200

blueprint = Blueprint("sets", __name__)


def _file_db() -> str:
    return load_installation()["db_file"]


@blueprint.errorhandler(SetsError)
def cannot_be_used(error: SetsError):
    """Says what is wrong with the file. Nothing in it has changed."""
    return _answer(f"The file sets.yml cannot be used, so nothing has changed. {error}", 409)


@blueprint.errorhandler(GoneError)
def is_gone(error: GoneError):
    """Says that a set or a track is not there any more, as another window took it out."""
    return _answer(str(error), 404)


@blueprint.errorhandler(NotYoursError)
def is_not_yours(error: NotYoursError):
    """Says to a guest that a set is of the owner. Nothing in it has changed."""
    return _answer(str(error), 403)


@blueprint.errorhandler(OSError)
def cannot_be_written(error: OSError):
    """Says that the file is as it was."""
    logger.error(f"Cannot write sets.yml: {error}")
    return _answer("The app cannot write sets.yml, so nothing has changed. The log says why.", 500)


def _answer(text: str, code: int):
    """A page for who opens an address, and only the text for a script, which shows it where the button is."""
    if "HX-Request" in request.headers:
        return text, code, {"Content-Type": "text/plain; charset=utf-8"}
    return render_template("sets/wrong.html", text=text, title="Your sets"), code


@blueprint.route("/sets", methods=["GET", "POST"])
def every():
    """The sets, the one that changed last first. With POST a new one, which it opens. A guest makes one of guests."""
    file_db = _file_db()
    if request.method == "POST":
        answer = make_response("", 204)
        answer.headers["HX-Redirect"] = url_for("sets.one", id_set=sets.new_set(file_db, is_guest(), _name_of_today(file_db)))
        return answer
    reader = Sets(file_db=file_db)
    return render_template("sets/all.html", sets=[reader.shown(one) for one in reversed(sets.load_sets(file_db))], title="Your sets")


@blueprint.route("/set/<int:id_set>")
def one(id_set: int):
    """A set: its tracks in their order, with what ties them and when each begins."""
    return _page(id_set, "sets/set.html")


@blueprint.route("/set/<int:id_set>/turntable")
def turntable(id_set: int):
    """The set as large as the screen, for next to the turntable."""
    return _page(id_set, "sets/turntable.html")


@blueprint.route("/set/<int:id_set>/<any(about, move, take_out, delete):action>", methods=["POST"])
def change(id_set: int, action: str):
    """Changes a set, and gives it as it is then.

    The form has for `about` a `name`, when it `starts`, or with `others` 1 or 0 whether records that are not yours can be in it.
    For `move` and `take_out` it has the `key` of a track, and for `move` the place to go `to`.
    """
    file_db = _file_db()
    if action == "delete":
        sets.delete_set(file_db, is_guest(), id_set)
        return "", 204, {"HX-Redirect": url_for("sets.every")}
    if action == "about":
        changed = {name: request.form[name] for name in ("name", "starts") if name in request.form}
        if "others" in request.form:
            changed["others"] = request.form["others"] == "1"
        sets.change_about(file_db, is_guest(), id_set, **changed)
    elif action == "take_out":
        sets.take_out(file_db, is_guest(), id_set, _number("key"))
    else:
        sets.move(file_db, is_guest(), id_set, _number("key"), _number("to"))
    return _page(id_set, "sets/set.html")


@blueprint.route("/set_find")
def find():
    """Tracks and records of yours with the text `q`, for the search in a set."""
    return render_template("sets/found.html", found=Sets(file_db=_file_db()).find(request.args.get("q", "")), id_set=request.args.get("set", type=int))


@blueprint.route("/set/<int:id_set>/between/<int:key>")
def between(id_set: int, key: int):
    """Records of yours that are tied to a track of a set and to the one before it."""
    file_db = _file_db()
    return render_template("sets/between.html", found=Sets(file_db=file_db).between(sets.set_of(file_db, id_set), key), id_set=id_set, key=key)


@blueprint.route("/set_track", methods=["GET", "POST"])
def track():
    """The window to choose a track in, and with POST what was chosen in it.

    Both have the record (`type` and `id`) and can have the `set`, and the track it goes `before` or the one it comes
    `instead_of`. The window can have the `place` of the track to start with, or the title of the video that was `heard` and how many
    `seconds` that is: it then starts with the track that the title names, and has the video itself as the last choice. POST has the `place` that was chosen, and
    `allow` when a record that is not yours can be in this set from now on. A guest chooses from the sets of guests.
    """
    file_db, asked = _file_db(), request.values
    reader = Sets(file_db=file_db)
    record = reader.record(asked.get("type", ""), asked.get("id", 0, type=int), album_at_discogs)
    if record is None:
        return _answer("The tracks of this record cannot be had now, as Discogs does not answer or has none.", 404)
    heard, found = _add_heard(record)
    place, id_set, instead_of = (asked.get(name, type=int) for name in ("place", "set", "instead_of"))
    there = _to_choose_from(file_db, id_set)
    if "set" not in asked:
        id_set = there[0]["id"] if there else None
    chosen = next((one for one in there if one["id"] == id_set), None)
    old = next((one for one in chosen["tracks"] if one["key"] == instead_of), None) if chosen and instead_of is not None else None
    problem = None
    if request.method == "POST":
        new = record["tracks"][place] if place is not None and 0 <= place < len(record["tracks"]) else None
        if new is None:
            problem = "Choose a track."
        elif chosen and any(sets.same_track(new, one) for one in chosen["tracks"] if one is not old):
            problem = f"This track is in {chosen['name']} already."
        elif not record["is_yours"] and not (chosen and chosen["others"]) and "allow" not in asked:
            problem = "You do not have this record."
        else:
            id_set = sets.add_track(file_db, is_guest(), id_set, new, name=_name_of_today(file_db), before=asked.get("before", type=int), instead_of=instead_of)
            if not record["is_yours"]:
                sets.change_about(file_db, is_guest(), id_set, others=True)
            # A page with the set on it then asks for it again
            return render_template("sets/added.html", one=sets.set_of(file_db, id_set), track=new), 200, {"HX-Trigger": "set-changed"}
    if place is None and old:
        place = next((at for at, one in enumerate(record["tracks"]) if sets.same_track(one, old)), None)
    if place is None:
        place = found
    return render_template(
        "sets/window.html", heard=heard, seconds=asked.get("seconds", type=int), found=found, record=record, others=reader.by_same(record["type"], record["id"]), sets=there, id_set=id_set, place=place,
        before=asked.get("before", type=int), instead_of=instead_of, old=old, problem=problem,
        needs_leave=not record["is_yours"] and not (chosen and chosen["others"]),
    )


def _add_heard(record: dict) -> tuple[str, int | None]:
    """Adds the video that was `heard` to the tracks to choose from. Gives its title, and the place of the track that it names."""
    heard = request.values.get("heard", "").strip()[:MOST_LETTERS]
    if not heard:
        return "", None
    found = heard_track(heard, record["tracks"], record["by"], record["title"])
    record["tracks"].append(as_heard(heard, request.values.get("seconds", type=int), record))
    return heard, found


def _page(id_set: int, template: str):
    file_db = _file_db()
    one = Sets(file_db=file_db).shown(sets.set_of(file_db, id_set))
    return render_template(template, one=one, can_change=_can_change(one), title=one["name"])


def _to_choose_from(file_db: str, id_set: int | None) -> list:
    """The sets that a track can go in, the one that changed last first. Says so when the one that was asked for (`id_set`) is not for a guest."""
    there = sets.load_sets(file_db)
    for one in there:
        if one["id"] == id_set:
            sets.check_whose(one, is_guest())
    return [one for one in reversed(there) if _can_change(one)]


def _can_change(one: dict) -> bool:
    return one["guests"] or not is_guest()


def _number(name: str) -> int:
    number = request.form.get(name, type=int)
    return abort(400) if number is None else number


def _name_of_today(file_db: str) -> str:
    """What a new set is called: after the day, with a number when there is one of that name."""
    day, there = dt.date.today(), {one["name"] for one in sets.load_sets(file_db)}
    name = f"Evening of {day.day} {day:%B}"
    return next(each for each in (name, *(f"{name} ({number})" for number in range(2, len(there) + 3))) if each not in there)
