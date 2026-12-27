"""Tests for the tags under which a release is published as a Docker image."""

import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / ".github" / "scripts" / "image_tags.sh"


def image_tags(folder: Path, releases: list, event: str, pushed: str = "main", kind: str = "tag") -> dict:
    """Runs the script in a repository with these tags; gives what it says to build."""

    def git(*arguments):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run(["git", *identity, *arguments], cwd=folder, check=True, capture_output=True)

    git("init")
    git("-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", "x")
    for release in releases:
        git("-c", "tag.gpgsign=false", "tag", "--no-sign", release)
    output = folder / "output"
    output.touch()
    environment = {
        "PATH": "/usr/bin:/bin",
        "GITHUB_EVENT_NAME": event,
        "GITHUB_REF_TYPE": kind,
        "GITHUB_REF_NAME": pushed,
        "IMAGE": "i",
        "GITHUB_OUTPUT": str(output),
    }
    subprocess.run(["bash", SCRIPT], cwd=folder, check=True, env=environment)
    lines = output.read_text().splitlines()
    return {"ref": lines[0].removeprefix("ref="), "tags": lines[4:-1]} if lines else {}


@pytest.mark.parametrize(
    ("releases", "pushed", "tags"),
    [
        (["v0.1.0"], "v0.1.0", ["i:0.1.0", "i:0.1", "i:latest"]),
        (["v0.9.0", "v0.10.0"], "v0.10.0", ["i:0.10.0", "i:0.10", "i:latest"]),
        (["v1.0.0", "v1.1.0"], "v1.1.0", ["i:1.1.0", "i:1.1", "i:1", "i:latest"]),
        # A fix for an older version does not become the newest
        (["v0.1.0", "v0.1.1", "v0.2.0"], "v0.1.1", ["i:0.1.1", "i:0.1"]),
        (["v0.1.0", "v0.10.0"], "v0.1.0", ["i:0.1.0", "i:0.1"]),
        (["v1.0.0", "v2.0.0-rc.1"], "v2.0.0-rc.1", ["i:2.0.0-rc.1"]),
    ],
)
def test_a_release_gets_its_version_and_what_it_is_the_newest_of(tmp_path, releases, pushed, tags):
    assert image_tags(tmp_path, releases, "push", pushed) == {"ref": f"refs/tags/{pushed}", "tags": tags}


def test_the_weekly_build_leaves_the_version_as_it_was_released(tmp_path):
    built = image_tags(tmp_path, ["v0.1.0", "v0.2.0", "v0.3.0-rc.1"], "schedule")

    assert built == {"ref": "refs/tags/v0.2.0", "tags": ["i:0.2", "i:latest"]}


def test_without_a_release_nothing_is_built(tmp_path):
    assert image_tags(tmp_path, [], "schedule") == {}


def test_the_test_branch_gets_its_own_tag_only(tmp_path):
    image_tags(tmp_path, ["v0.1.0"], "push", "test", kind="branch")

    said = (tmp_path / "output").read_text().splitlines()
    assert said == ["ref=refs/heads/test", "version=test", "platforms=linux/amd64", "tags=i:test"]
