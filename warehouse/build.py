"""Build the warehouse from the raw layer and check it.

python -m warehouse.build
"""

import psycopg

from extract.alert import send_alert
from extract.run import DATABASE_URL, SQL, create_tables
from warehouse.checks import run_checks


class ChecksFailed(RuntimeError):
    pass


def sql(name):
    return (SQL / "warehouse" / name).read_text(encoding="utf-8")


def build(connection):
    """Return True if the build passed its checks. If not, the previous numbers stay as they were."""
    create_tables(connection)
    connection.execute(sql("01_tables.sql"))
    run_id = connection.execute(
        "INSERT INTO monitoring.warehouse_runs DEFAULT VALUES RETURNING run_id"
    ).fetchone()[0]

    results, error = [], None
    try:
        with connection.transaction():
            connection.execute(sql("02_staging.sql"))
            connection.execute(sql("03_load.sql"))
            connection.execute(sql("04_marketing.sql"))
            connection.execute(sql("05_funnel.sql"))
            results = run_checks(connection)
            failed = [name for name, level, bad_rows in results if level == "error" and bad_rows]
            if failed:
                raise ChecksFailed("checks failed: " + "; ".join(failed))
    except (ChecksFailed, psycopg.Error) as problem:
        error = str(problem).strip()

    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO monitoring.check_results VALUES (%s, %s, %s, %s)",
            [(run_id, *result) for result in results],
        )
    connection.execute(
        "UPDATE monitoring.warehouse_runs SET status = %s, error = %s, finished_at = now() WHERE run_id = %s",
        ("failed" if error else "success", error, run_id),
    )
    for name, level, bad_rows in results:
        print(f"  {'ok' if not bad_rows else level.upper():7} {name}" + (f": {bad_rows}" if bad_rows else ""))
    if error:
        send_alert(f"Warehouse not updated, {error}")
        return False
    print("Done: warehouse updated")
    return True


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL, autocommit=True) as database:
        succeeded = build(database)
    raise SystemExit(0 if succeeded else 1)
