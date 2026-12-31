"""Tests for the operations on the database."""

import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from db_operations import DBStorage, close_database, opened_file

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


@pytest.fixture
def put_in_place(tmp_path):
    """Puts another database in the place of the one that is there, as a load does, with this number in it."""
    file = str(tmp_path / "collection.db")

    def run(number: int) -> DBStorage:
        new = str(tmp_path / "new.db")
        DBStorage(new).execute_sql(f"CREATE TABLE numbers AS SELECT {number} AS number")
        close_database(new)
        os.replace(new, file)
        return DBStorage(file)

    yield run
    close_database(file)


def number(db: DBStorage) -> int:
    return db.read_sql("SELECT number FROM numbers").item()


def test_a_new_database_is_read_once_nobody_reads_the_old_one(put_in_place):
    db = put_in_place(1)
    with db.engine.connect() as page:
        page.exec_driver_sql("SELECT number FROM numbers")
        # For as long as a page reads the old one, that is what everyone gets, and the app knows it is that one
        before = opened_file(db.file_db)
        assert number(put_in_place(2)) == 1
        assert opened_file(db.file_db) == before != os.stat(db.file_db).st_ino

    assert number(DBStorage(db.file_db)) == 2
    # Also for who had it already, and at the next load
    assert number(db) == 2
    assert opened_file(db.file_db) == os.stat(db.file_db).st_ino
    assert number(put_in_place(3)) == number(db) == 3


def test_what_is_kept_of_the_old_database_goes_with_it(put_in_place, app_dir):
    from app_explorer.analytics.keep import keep

    db = put_in_place(1)

    def kept() -> int:
        return keep("a number", db.file_db, lambda: number(db))

    with db.engine.connect() as page:
        page.exec_driver_sql("SELECT number FROM numbers")
        put_in_place(2)
        assert kept() == 1

    assert kept() == 2


def test_pages_read_while_databases_change(put_in_place):
    db, stop, wrong = put_in_place(0), threading.Event(), []

    def read() -> None:
        while not stop.is_set():
            try:
                number(DBStorage(db.file_db))
            except Exception as e:
                wrong.append(e)

    with ThreadPoolExecutor(4) as pages:
        for _ in range(4):
            pages.submit(read)
        for i in range(1, 11):
            put_in_place(i)
        stop.set()

    assert wrong == []
    assert number(DBStorage(db.file_db)) == 10
