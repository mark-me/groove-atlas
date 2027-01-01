"""The settings page: what it shows, and what the owner fills in, with what cannot be right."""

import datetime as dt
from collections.abc import Mapping
from urllib.parse import urlsplit

from werkzeug.security import check_password_hash

from app_explorer.currency import CURRENCIES, chosen_currency
from app_explorer.schedule import DATES, DAYS, next_load
from app_explorer.settings import BACKUPS, BACKUPS_CHOICES, WIKIDATA, asks_wikidata, backups_to_keep


def discogs(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """The key and secret of the app, and the currency."""
    changes, errors = {}, {}
    key, secret = _text(form, "discogs_consumer_key"), _text(form, "discogs_consumer_secret")
    # Left empty they stay, as the page does not show them
    if key or secret:
        for name, value in (("discogs_consumer_key", key), ("discogs_consumer_secret", secret)):
            if not value:
                errors[name] = "Fill in both, as a key and a secret belong together."
            elif not value.isascii() or not value.isalnum():
                errors[name] = "This has only letters and digits."
        changes = {"discogs_consumer_key": key, "discogs_consumer_secret": secret}
    try:
        changes["currency"] = chosen_currency(form.get("currency"))
    except ValueError:
        errors["currency"] = "Choose one of the list."
    return changes, errors


def loading(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """When a load starts by itself."""
    every = form.get("every", "")
    if not every:
        return {"load_at": None}, {}
    day = f"day {_text(form, 'date')}" if every == "month" else _text(form, "day")
    moment = f"{day} {_text(form, 'time')}"
    try:
        if next_load(moment.strip(), dt.datetime.now()):
            return {"load_at": moment}, {}
    except ValueError:
        pass
    return {}, {"time": "Choose a day and a time."}


def messages(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """The address at ntfy."""
    if form.get("unset"):
        return {"ntfy_url": None}, {}
    address = _text(form, "ntfy_url")
    if not address:
        return {}, {"ntfy_url": "Fill in an address."}
    if not _is_address(address) or not urlsplit(address).path.strip("/"):
        return {}, {"ntfy_url": "This has to be a whole address with a topic, such as https://ntfy.sh/a-name-nobody-guesses."}
    return {"ntfy_url": address}, {}


def places(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """Whether Wikidata may be asked where the artists come from."""
    return {"places": WIKIDATA if form.get("places") else None}, {}


def backups(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """How many backups stay."""
    keep = _text(form, "keep")
    # Also the one of now, which its owner can have written in the file
    if keep not in {*map(str, BACKUPS_CHOICES), settings["backups"]}:
        return {}, {"keep": "Choose one of the list."}
    return {"backups": keep}, {}


def address(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """The address of the app."""
    url = _text(form, "url").rstrip("/")
    if not _is_address(url) or urlsplit(url).query or urlsplit(url).fragment:
        return {}, {"url": "This has to be a whole address, such as http://my-server:5000."}
    return {"url": url}, {}


def password(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """The password. To change or remove it, one has to know the one of now."""
    if settings["password"] and not check_password_hash(settings["password"], form.get("current", "")):
        return {}, {"current": "That is not the password of now."}
    if form.get("unset"):
        # Nobody would be a guest any more
        return {"password": None, "guest_password": None}, {}
    new = form.get("new", "")
    if not new.strip():
        return {}, {"new": "Fill in a password."}
    if new != form.get("again"):
        return {}, {"again": "This is not the same as the new password."}
    if settings["guest_password"] and check_password_hash(settings["guest_password"], new):
        return {}, {"new": "Guests have this one. Choose another for yourself."}
    return {"password": new}, {}


def guests(form: Mapping, settings: dict) -> tuple[dict, dict]:
    """The password for guests. Only who knows that of the owner sets it, and it means nothing without that one."""
    if not settings["password"]:
        return {}, {"guest_new": "First set a password of your own, above."}
    if not check_password_hash(settings["password"], form.get("guest_current", "")):
        return {}, {"guest_current": "That is not your own password."}
    if form.get("unset"):
        return {"guest_password": None}, {}
    new = form.get("guest_new", "")
    if not new.strip():
        return {}, {"guest_new": "Fill in a password."}
    if check_password_hash(settings["password"], new):
        return {}, {"guest_new": "This is your own password. Choose another for guests."}
    return {"guest_password": new}, {}


# The forms of the page. Each gives what changes, and per field why it cannot be saved
FORMS = {
    "discogs": discogs, "loading": loading, "places": places, "backups": backups, "messages": messages, "address": address, "password": password, "guests": guests,
}  # fmt: skip


def shown(settings: Mapping) -> dict:
    """What the page shows of the settings. Of a secret only whether it is there.

    Args:
        settings (Mapping): The settings, as they are in the file.

    Returns:
        dict: What is chosen and what there is to choose from, when the `next_load` starts by itself,
            and `load_at_wrong`, `currency_wrong` or `backups_wrong` for what someone wrote in the file with a mistake.
    """
    page = {
        "has_password": bool(settings["password"]),
        "has_guests": bool(settings["guest_password"]),
        "has_ntfy": bool(settings["ntfy_url"]),
        "asks_wikidata": asks_wikidata(settings),
        "url": settings["url"],
        "currency": settings["currency"],
        "currencies": CURRENCIES,
        "days": DAYS,
        "dates": DATES,
        "next_load": None,
    }
    try:
        page["next_load"] = next_load(settings["load_at"], dt.datetime.now())
    except ValueError:
        page["load_at_wrong"] = True
    try:
        page["currency"] = chosen_currency(settings["currency"])
    except ValueError:
        page["currency_wrong"] = True
    try:
        page["keep"] = backups_to_keep(settings)
    except ValueError:
        page |= {"keep": BACKUPS, "backups_wrong": True}
    page["keep_choices"] = sorted({*BACKUPS_CHOICES, page["keep"]})
    return page | _moment(settings["load_at"], page["next_load"])


def _moment(moment: str | None, planned: dt.datetime | None) -> dict:
    """Takes apart when a load starts, for the fields of the form.

    Args:
        moment (str | None): The setting, such as `sunday 03:00` or `day 15 03:00`.
        planned (dt.datetime | None): When that is the next time. None when no load starts by itself.

    Returns:
        dict: `every`, which is `week`, `month` or empty for never, the `day` of the week, the `date`
            in the month and the `time`. Something to begin with for what the moment does not say.
    """
    parts = {"every": "", "day": "sunday", "date": DATES[0], "time": "03:00"}
    if planned is None:
        return parts
    parts["time"] = f"{planned:%H:%M}"
    if moment.lower().split()[0] == "day":
        return parts | {"every": "month", "date": planned.day}
    return parts | {"every": "week", "day": DAYS[planned.weekday()]}


def _text(form: Mapping, name: str) -> str:
    return form.get(name, "").strip()


def _is_address(text: str) -> bool:
    """Whether it is a whole address of the web."""
    try:
        parts = urlsplit(text)
        # Asking for the port checks it
        return bool(
            parts.scheme in ("http", "https") and parts.hostname and parts.port != 0
            and text.isprintable() and " " not in text and "\\" not in text
        )
    except ValueError:
        return False
