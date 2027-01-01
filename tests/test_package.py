"""The package as the image has it. The tests run from source, where every file is there."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_what_the_code_reads_next_to_itself_is_in_the_package():
    folder = ROOT / "src" / "app_explorer"
    packed = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["app_explorer"]
    # The app reads these from src, in the image too
    from_src = {"templates", "static"}
    files = {path.relative_to(folder) for path in folder.rglob("*") if path.is_file() and path.suffix not in {".py", ".pyc"}}
    beside = {path.as_posix() for path in files if path.parts[0] not in from_src}

    assert beside and beside <= set(packed)
    # And the map, which the code reads itself
    assert "static/world.json" in packed and all((folder / name).is_file() for name in packed)
