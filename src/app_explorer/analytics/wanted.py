"""Which of your records many people want and few have, as queues of people."""

from .artists import SQL_YEAR
from .collection import Collection

# With fewer people who want it, one more or less moves a record too far up or down
MIN_WANT = 20
# So many queues are drawn, and so many records are in the table
QUEUES, MAX_RECORDS = 10, 100
# How long the longest queue can be, in figures, and how many people a figure can stand for
LONGEST, PEOPLE = 20, (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)


class Wanted(Collection):
    """Compares how many people want each of your records with how many have it."""

    def records(self) -> dict | None:
        """The records that the most people want for each one that has it, by the last load.

        Returns:
            dict | None: When that load was (`at`); the `records`, each with a `title`, its cover, the
                `year` of its music and its `year_pressing`,
                how many `want` and `have` it, how many that is for each one (`ratio`), how many are
                `for_sale`, the lowest `price` and its `currency`, which is None in what was loaded
                before that was kept; how many people want a record at `least` to count, how many of
                your records do not (`too_few`), and of how many there are no numbers (`unknown`).
                None when nothing is loaded.
        """
        # A load adds this column, so after an update from before v0.6.0 it is not there until the next one
        currency = "currency" if self.column_exists("release_stats", "currency") else "NULL::VARCHAR"
        sql = f"""
            WITH last_load AS (SELECT MAX(dt_loaded) AS dt_last FROM collection_value),
            numbers AS (
                SELECT id_release, arg_max({{w: qty_want, h: qty_has, s: qty_for_sale, p: amt_price_lowest, c: {currency}}}, dt_loaded) AS n
                FROM release_stats WHERE dt_loaded >= (SELECT dt_last FROM last_load) GROUP BY 1
            )
            SELECT ci.id_release, ANY_VALUE(ci.title) AS title, ANY_VALUE(y.year) AS year, ANY_VALUE(y.year_pressing) AS year_pressing,
                ANY_VALUE(COALESCE(NULLIF(ci.url_cover, ''), ci.url_thumbnail)) AS url_cover,
                ANY_VALUE(n.w) AS want, GREATEST(ANY_VALUE(n.h), 1) AS have, ANY_VALUE(n.s) AS for_sale,
                ANY_VALUE(n.p) AS price, ANY_VALUE(n.c) AS currency, (SELECT dt_last FROM last_load) AS dt_last
            FROM collection_items ci INNER JOIN {SQL_YEAR} y ON y.id_release = ci.id_release
            LEFT JOIN numbers ON numbers.id_release = ci.id_release
            GROUP BY 1 ORDER BY want / have DESC, want DESC, ci.id_release
        """
        rows = self.read_sql(sql).to_dicts()
        if not rows or rows[0]["dt_last"] is None:
            return None
        known = [row for row in rows if row["want"] is not None]
        found = [row | {"ratio": row["want"] / row["have"]} for row in known if row["want"] >= MIN_WANT]
        return {
            "at": rows[0]["dt_last"],
            "records": found[:MAX_RECORDS],
            "qty": len(found),
            "least": MIN_WANT,
            "too_few": len(known) - len(found),
            "unknown": len(rows) - len(known),
        }


def queues(records: list) -> dict:
    """Works out the picture: for each record a queue of the people who want it, behind one who has it.

    Args:
        records (list): The records, as `Wanted.records` gives them.

    Returns:
        dict: How many people a figure stands for (`people`), and the `records` that are drawn, each
            with how many `figures` are in its queue. The last figure can be a part of one.
    """
    drawn = records[:QUEUES]
    longest = max((record["ratio"] for record in drawn), default=0)
    people = next((step for step in PEOPLE if longest / step <= LONGEST), longest / LONGEST)
    return {"people": people, "records": [record | {"figures": round(record["ratio"] / people, 2)} for record in drawn]}
