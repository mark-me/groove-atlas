"""Tests for the documentation: what the playbook asks of every project."""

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
