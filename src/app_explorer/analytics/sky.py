"""The sky of the explorer: all stars at once, as small as they can be sent to the browser."""

import gzip
import hashlib

import numpy as np

from db_operations import DBStorage

from .keep import keep

# What the largest number of 16 bits stands for, besides the sign
MOST = 32767
NO_GENRE = 255


class Sky(DBStorage):
    """Reads where all stars are and how they look."""

    def about(self) -> dict:
        """What a browser needs to know to draw the stars.

        Returns:
            dict: How many there are (`qty`), how much one step of a place is (`step`), the `genres` by the number that a star has, your `own` artists,
                each with the place in the list (`nth`), the `id`, the `name` and how many of your records they have (`qty`), and the `version`, another
                one for other stars.
        """
        return keep("sky", self.file_db, self._read)["about"]

    def stars(self) -> bytes:
        """All stars, compressed with gzip: five columns with a number of 16 bits for each star, in the order of `nth`.

        The first three are the place, the fourth has the genre and how many of yours the star is tied to, and the fifth how well known it is and
        how many of your records it has. Of those two the first is in the lower 8 bits.
        """
        return keep("sky", self.file_db, self._read)["stars"]

    def _read(self) -> dict:
        found = self.read_sql("SELECT id_star, name, x, y, z, genre, qty_own, qty_ties, qty_has FROM star ORDER BY nth")
        places = found.select("x", "y", "z").to_numpy()
        step = max(float(np.abs(places).max(initial=0)), 1.0) / MOST
        genres = sorted(found["genre"].drop_nulls().unique())[:NO_GENRE]
        number = {genre: nth for nth, genre in enumerate(genres)}
        genre = np.array([number.get(one, NO_GENRE) for one in found["genre"]], int)
        ties, own = (found[name].fill_null(0).to_numpy().clip(0, 255) for name in ("qty_ties", "qty_own"))
        fame = (np.log2(found["qty_has"].fill_null(0).to_numpy().clip(0) + 1) * 14).astype(int).clip(0, 255)
        columns = [*np.rint(places.T / step).astype("<i2"), (genre | ties << 8).astype("<u2"), (fame | own << 8).astype("<u2")]
        stars = gzip.compress(b"".join(column.tobytes() for column in columns), 6, mtime=0)
        yours = found.select("id_star", "name", "qty_own").with_row_index("nth").filter(found["qty_own"] > 0)
        return {
            "stars": stars,
            "about": {
                "qty": len(found), "step": step, "genres": genres, "version": hashlib.md5(stars, usedforsecurity=False).hexdigest()[:12],
                "own": [{"nth": nth, "id": id_star, "name": name, "qty": qty} for nth, id_star, name, qty in yours.iter_rows()],
            },
        }
