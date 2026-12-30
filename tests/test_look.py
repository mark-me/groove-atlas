"""Tests for the look of the app: the same buttons and panels on every page, with text that can be read."""

import re
from pathlib import Path

import pytest

APP = Path(__file__).parent.parent / "src" / "app_explorer"
STYLE = (APP / "static" / "css" / "style.css").read_text()
TEMPLATES = sorted((APP / "templates").rglob("*.html"))
WHITE = "#FFFFFF"


def _colour(name: str) -> str:
    return re.search(rf"--groove-{name}: (#[0-9A-F]{{6}});", STYLE)[1]


def _light(colour: str) -> float:
    parts = [int(colour[at : at + 2], 16) / 255 for at in (1, 3, 5)]
    red, green, blue = [part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda file: file.name)
def test_no_page_has_a_button_or_a_colour_of_bootstrap(template):
    # The button that closes something is a cross without a colour
    found = re.findall(r"\bbtn(?!-close)[a-z-]*|\b(?:bg|text|alert)-(?:primary|secondary)\b", template.read_text())

    assert not found


@pytest.mark.parametrize("page", ["layout.html", "door.html"])
def test_the_look_comes_after_bootstrap(page):
    text = (APP / "templates" / page).read_text()

    assert 0 < text.index("bootstrap.min.css") < text.index("css/style.css")


@pytest.mark.parametrize(
    ("front", "behind", "least"),
    [
        (WHITE, "ground", 4.5), (WHITE, "panel", 4.5), ("night", "cream", 4.5), ("night", "yellow", 4.5),
        ("teal", "ground", 3), ("teal", "panel", 3), ("coral", "ground", 3), ("coral", "panel", 3),
    ],
)  # fmt: skip
def test_text_and_lines_stand_out(front, behind, least):
    lights = sorted(_light(name if name.startswith("#") else _colour(name)) for name in (front, behind))

    assert (lights[1] + 0.05) / (lights[0] + 0.05) >= least


def test_the_page_to_log_in_uses_only_what_is_open(settings, client):
    settings(password="sésame")
    page = client.get("/login").text
    own = set(re.findall(r'(?:src|href)="(/[^"]+)"', page))
    own |= {f"/static/{name}" for name in re.findall(r"url\(\.\./([^)]+)\)", STYLE)}

    assert "/static/images/boomerangs-left.svg" in own
    for address in own:
        assert client.get(address).status_code == 200, address


def test_the_offline_page_needs_nothing_else():
    page = (APP / "static" / "offline.html").read_text()

    assert not re.findall(r"<script|<link|<img|url\(|@import", page)
    assert re.findall(r'(?:src|href)="([^"]*)"', page) == [""]


def test_the_steps_of_a_load_are_those_of_its_script():
    script = (APP / "static" / "progress_etl.js").read_text()
    steps = re.findall(r"'(\w+)'", re.search(r"const STEPS = \[(.+)\]", script)[1])

    # In the same order, as a step is done when it comes before the one that runs
    assert steps
    assert re.findall(r'data-step="(\w+)"', (APP / "templates" / "load_card.html").read_text()) == steps
