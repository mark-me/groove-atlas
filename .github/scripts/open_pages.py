"""Opens the pages of the app that runs in this container, with a small collection in it.

The tests run on the source. The image runs the installed package, where a file that the code reads
can be missing. start_image.sh runs this in the container.
"""

import sys
import urllib.error
import urllib.request
from unittest.mock import Mock

from app_explorer import app
from app_explorer.discogs_extractor.derive import DiscogsDerive
from app_explorer.discogs_extractor.schema import create_tables
from app_explorer.navigation import PARTS
from app_explorer.settings import WIKIDATA, load_installation, save_settings
from db_operations import DBStorage, close_database

# Two albums on one label by two artists, of whom Wikidata knows the place
ROWS = {
    "collection_items": "(id_release, id_master, title, date_added) VALUES (1, 11, 'One', '2020-01-01'), (2, 12, 'Two', '2021-01-01')",
    "release": "(id_release, id_master, title, year, country) VALUES (1, 11, 'One', 1971, 'UK'), (2, 12, 'Two', 1972, 'Europe')",
    "artist": "(id_artist, name_artist) VALUES (1, 'First'), (2, 'Second')",
    "release_artists": "(id_release, id_artist) VALUES (1, 1), (2, 2)",
    "release_labels": "(id_release, id_label, name_label) VALUES (1, 1, 'Label'), (2, 1, 'Label')",
    "artist_place": "(id_artist, how, id_place, name_place, country, longitude, latitude) VALUES "
    "(1, 'born', 'Q84', 'London', 'GB', -0.1, 51.5), (2, 'formed', 'Q90', 'Paris', 'FR', 2.35, 48.86)",
}


def status(path: str) -> int:
    """What the running app answers for an address."""
    try:
        with urllib.request.urlopen(f"http://localhost:5000{path}", timeout=30) as answer:
            return answer.status
    except urllib.error.HTTPError as error:
        return error.code


file_db = load_installation()["db_file"]
db = DBStorage(file_db=file_db)
create_tables(db)
for table, rows in ROWS.items():
    db.execute_sql(f"INSERT INTO {table} {rows}")
# As the end of a load does, which has nobody to report to here
DiscogsDerive(file_db).start(Mock())
# One process at a time has the database
close_database(file_db)
save_settings(places=WIKIDATA)

with app.test_request_context():
    pages = [app.url_for(tab.endpoint) for part in PARTS for tab in part.tabs]
    pages += [app.url_for("label", id_label=1), app.url_for("artist", id_artist=1), app.url_for("collection_item", id_release=1)]
answers = {page: status(page) for page in pages}
for page, code in answers.items():
    print(code, page)
sys.exit(any(code != 200 for code in answers.values()))
