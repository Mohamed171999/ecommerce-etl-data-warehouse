"""Read the warehouse and write the numbers for the report page (docs/index.html).

python -m report.build_report
"""

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from extract.run import DATABASE_URL, FIRST_DAY, SQL

OUTPUT = Path(__file__).parent.parent / "docs" / "data.js"
# In this store the last return arrives about three weeks after the order.
DAYS_TO_SETTLE = 21


def plain(value):
    if isinstance(value, Decimal):
        return round(float(value), 1)
    return value.isoformat() if isinstance(value, date) else value


def read_report(connection):
    with connection.cursor(row_factory=dict_row) as cursor:
        # The newest day is still open, so the report ends on the day before it.
        last_day = cursor.execute("SELECT MAX(order_date) - 1 AS day FROM dwh.fact_orders").fetchone()["day"]
        days = {"first_day": FIRST_DAY, "last_day": last_day, "settled_day": last_day - timedelta(days=DAYS_TO_SETTLE)}

        def read(name):
            query = (SQL / "report" / f"{name}.sql").read_text(encoding="utf-8")
            return [{key: plain(value) for key, value in row.items()} for row in cursor.execute(query, days)]

        checks = cursor.execute("""
            SELECT check_name AS name, level, bad_rows FROM monitoring.check_results
            WHERE run_id = (SELECT MAX(run_id) FROM monitoring.warehouse_runs WHERE status = 'success')
            ORDER BY level, check_name""").fetchall()

        return {
            **{key: plain(value) for key, value in days.items()},
            "totals": read("totals")[0],
            "weeks": read("weekly_sales"),
            "groups": read("lost_sales_groups"),
            "payments": read("losses_by_payment"),
            "failed": read("failed_deliveries"),
            "campaigns": read("campaigns"),
            "funnel": read("funnel"),
            "products": read("products"),
            "missing": read("missing_orders")[0],
            "checks": checks,
        }


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as database:
        report = read_report(database)
    OUTPUT.write_text(f"const REPORT = {json.dumps(report, indent=1)};\n", encoding="utf-8", newline="\n")
    print(f"Done: report to {report['last_day']} written to docs/data.js")
