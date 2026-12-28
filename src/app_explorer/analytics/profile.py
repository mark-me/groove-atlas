"""Makes the text about an artist readable: Discogs has codes of its own in it."""

import re

from markupsafe import Markup, escape

from app_explorer.names import plain_name

KINDS = {"a": "artist", "l": "label", "m": "master", "r": "release"}
# What a link says when it is not known what it leads to
UNKNOWN = {"a": "another artist", "l": "a label", "m": "a release", "r": "a release"}

CODES = re.compile(
    r"\[(?P<named>[almr])=(?P<name>[^\]]+)\]"  # [a=Name]
    r"|\[(?P<kind>[almr])(?P<id>\d+)\]"  # [a123]
    r"|\[url=(?P<url>[^\]]+)\](?P<text>.*?)\[/url\]"
    r"|\[url\](?P<bare>.*?)\[/url\]"
    r"|\[/?(?:b|i|u|url)\]",
    re.IGNORECASE | re.DOTALL,
)


def artist_ids(profile: str | None) -> set:
    """The artists that a profile names by their id only.

    Args:
        profile (str | None): The text as Discogs has it.

    Returns:
        set: Their ids.
    """
    return {int(m["id"]) for m in CODES.finditer(profile or "") if (m["kind"] or "").lower() == "a"}


def to_html(profile: str | None, names: dict) -> Markup:
    """The text with links and names in place of the codes.

    Args:
        profile (str | None): The text as Discogs has it.
        names (dict): The name of each artist by id, as far as known.

    Returns:
        Markup: The text, safe to put in a page. Empty when there is none.
    """
    profile, parts, end = (profile or "").strip(), [], 0
    for match in CODES.finditer(profile):
        parts += [escape(profile[end : match.start()]), _replace(match, names)]
        end = match.end()
    return Markup("").join([*parts, escape(profile[end:])])


def _replace(match: re.Match, names: dict) -> Markup:
    """What comes in place of one code."""
    if match["named"]:
        is_id = match["name"].isdigit()  # [m=123] is the id of a release, not its name
        if not is_id or match["named"].lower() == "a":
            return escape(plain_name(match["name"]))
        return _link_to(match["named"].lower(), match["name"], names)
    if match["kind"]:
        return _link_to(match["kind"].lower(), match["id"], names)
    if match["url"]:
        return _link(match["url"], to_html(match["text"], names).striptags())
    if match["bare"]:
        return _link(match["bare"], match["bare"])
    return Markup("")


def _link_to(kind: str, id_: str, names: dict) -> Markup:
    known = names.get(int(id_)) if kind == "a" else None
    return _link(f"https://www.discogs.com/{KINDS[kind]}/{id_}", plain_name(known) if known else UNKNOWN[kind])


def _link(url: str, text: str) -> Markup:
    if not url.lower().startswith(("https://", "http://")):
        return escape(text)
    return Markup('<a href="{}" target="_blank" rel="noopener">{}</a>').format(url, text)
