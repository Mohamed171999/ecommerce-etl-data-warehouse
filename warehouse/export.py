"""Write the tables that the business analyses read, from the checked warehouse to exports/.

python -m warehouse.export
"""

import csv
from pathlib import Path

import psycopg

from extract.run import DATABASE_URL, SQL

FOLDER = Path(__file__).parent.parent / "exports"


def last_closed_day(connection):
    """The newest day is still open, so it is left out."""
    return connection.execute("SELECT MAX(order_date) - 1 FROM dwh.fact_orders").fetchone()[0]


def export(connection, folder=FOLDER):
    folder.mkdir(exist_ok=True)
    days = {"last_day": last_closed_day(connection)}
    for query in sorted((SQL / "export").glob("*.sql")):
        cursor = connection.execute(query.read_text(encoding="utf-8"), days)
        with open(folder / f"{query.stem}.csv", "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow([column.name for column in cursor.description])
            writer.writerows(cursor)
        print(f"Done: {cursor.rowcount} rows in exports/{query.stem}.csv")


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as database:
        export(database)
