"""Tests for the operations on the database."""

import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).parent.parent / "src"

QUERY = """
import warnings
from db_operations import DBStorage
print(DBStorage("collection.db").read_sql("SELECT 1 AS one").item())
warnings.warn("Something else")
"""


def test_a_query_gives_no_advice_about_speed_and_other_warnings_stay(tmp_path):
    # In a process of its own, as pytest has its own filters for warnings
    done = subprocess.run(
        [sys.executable, "-c", QUERY],
        cwd=tmp_path,
        env={"PYTHONPATH": str(SRC)},
        capture_output=True,
        text=True,
        check=True,
    )

    assert done.stdout.strip() == "1"
    assert "Arrow output" not in done.stderr
    assert "Something else" in done.stderr
