"""Tests for the log files: a folder of their own, and a file for each process."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.mark.parametrize(("program", "file"), [("gunicorn", "web.json"), ("celery", "worker.json")])
def test_each_process_makes_the_folder_and_has_a_file_of_its_own(tmp_path, program, file):
    # As it starts: a process by itself, in a folder with nothing in it
    code = f"import sys; sys.argv[0] = '/app/.venv/bin/{program}'; from log_config import logging; logging.getLogger('a').info('Hello')"

    done = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=os.environ | {"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True, check=True,
    )

    assert [str(one.relative_to(tmp_path)) for one in tmp_path.rglob("*") if one.is_file()] == [f"logs/{file}"]
    assert json.loads((tmp_path / "logs" / file).read_text())["message"] == "Hello"
    # And in the console, which is what `docker logs` has
    assert json.loads(done.stdout)["message"] == "Hello"


@pytest.mark.parametrize("name", [".gitignore", "docker/Dockerfile.dockerignore"])
def test_the_log_files_stay_out_of_git_and_the_image(name):
    lines = {line.strip("/") for line in (ROOT / name).read_text().splitlines()}

    # Those with the name of before too, as they can still be there
    assert "logs" in lines and lines & {"log.json*", "log.json.*"}
