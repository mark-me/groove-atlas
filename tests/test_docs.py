"""Tests for the documentation: what the playbook asks of every project."""

import importlib.util
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs-site" / "docs"
CONFIG = tomllib.loads((ROOT / "docs-site" / "zensical.toml").read_text())["project"]


def _pages(entries: list) -> list:
    """Every page a part of the navigation names."""
    found = []
    for entry in entries:
        for value in entry.values():
            found += _pages(value) if isinstance(value, list) else [value]
    return found


def test_the_navigation_names_every_page_and_only_pages_that_exist():
    on_disk = [page.relative_to(DOCS).as_posix() for page in DOCS.rglob("*.md")]

    assert sorted(_pages(CONFIG["nav"])) == sorted(on_disk)


def test_every_picture_a_page_shows_is_there():
    missing = [
        f"{page.relative_to(DOCS)}: {target}"
        for page in DOCS.rglob("*.md")
        for target in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", page.read_text())
        if not (page.parent / target.partition("#")[0]).is_file()
    ]

    assert missing == []


def test_every_environment_variable_is_described(app_dir):
    from app_explorer.settings import FROM_ENVIRONMENT

    source = "".join(path.read_text() for path in (ROOT / "src" / "app_explorer").rglob("*.py"))
    used = set(re.findall(r"environ(?:\.get\(|\[)\"([A-Z_]+)\"", source)) | set(FROM_ENVIRONMENT)
    page = (DOCS / "developer" / "configuration.md").read_text()

    assert "REDIS_URL" in used
    assert [name for name in used if f"`{name}`" not in page] == []


def test_the_help_is_the_user_guide_and_the_changelog_with_its_version(tmp_path):
    spec = importlib.util.spec_from_file_location("build_help", DOCS.parent / "build_help.py")
    build_help = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_help)

    # It fails when a page would load something from outside
    build_help.build(tmp_path / "help", version="1.2.3+test", strict=True)

    pages = [page for page in (tmp_path / "help" / "user").rglob("*.html")]
    assert len(pages) == len(list((DOCS / "user").glob("*.md")))
    assert all("Groove Atlas · version 1.2.3+test" in page.read_text() for page in pages)
    # What plays on the pages about graphs stays out, as those pages do
    assert not any("graphs/play" in page.read_text() for page in pages)
    # The script of the theme asks GitHub about a repository that a page names this way
    assert not any('data-md-component="source"' in page.read_text() for page in pages)
    # The places that a ? on a page opens are in what is built, those of a point in a list too
    places = re.findall(r'"((?:home|collection|discover|figures|connections)/)#([\w-]+)"\)', (ROOT / "src/app_explorer/navigation.py").read_text())
    assert len(places) > 20
    assert [place for page, place in places if f'id="{place}"' not in (tmp_path / "help" / "user" / page / "index.html").read_text()] == []
    assert not (tmp_path / "help" / "developer").exists()
    # Of the project there is only the changelog, for the window with what is new after an update
    assert [page.parent.name for page in (tmp_path / "help" / "project").rglob("*.html")] == ["changelog"]
    changelog = (tmp_path / "help" / "project" / "changelog" / "index.html").read_text()
    assert "Unreleased" not in changelog and 'id="v0230"' in changelog and 'class="admonition warning"' in changelog


def test_the_help_needs_nothing_from_outside():
    # The theme gets its fonts, and the script that draws a diagram, from another site
    assert CONFIG["theme"]["font"] is False
    assert [page.name for page in (DOCS / "user").glob("*.md") if "```mermaid" in page.read_text()] == []


def test_the_tests_that_a_decision_names_are_there():
    text = (DOCS / "project" / "decisions.md").read_text()
    tests = "".join(path.read_text() for path in (ROOT / "tests").glob("test_*.py"))

    named = re.findall(r"`(test_[a-z_]+)`", text)
    assert named
    assert [name for name in named if f"def {name}(" not in tests] == []


def test_every_feature_is_in_the_overview():
    features = DOCS / "project" / "features"
    overview = (features / "index.md").read_text()

    assert [page.name for page in features.glob("*.md") if page.name != "index.md" and f"({page.name})" not in overview] == []


def test_every_picture_that_plays_has_its_scene_and_is_shown_once():
    made = (DOCS / "graphs" / "play" / "scenes.js").read_text()
    scenes = json.loads(made[made.index("{") : made.rindex("}") + 1])
    asked = [name for page in (DOCS / "graphs").glob("*.md") for name in re.findall(r'data-scene="([^"]*)"', page.read_text())]

    assert sorted(asked) == sorted(scenes)


def test_a_step_only_ties_points_that_are_there():
    made = (DOCS / "graphs" / "play" / "scenes.js").read_text()
    for name, scene in json.loads(made[made.index("{") : made.rindex("}") + 1]).items():
        there = set()
        for step in scene["steps"]:
            there |= set(step["n"])
            assert {end for line in step["l"] for end in line.split("|")} <= there, name
