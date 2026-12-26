"""Read the warehouse and write the numbers for the project page (docs/index.html).

python -m report.build_report
"""

import json
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from extract.run import DATABASE_URL, FIRST_DAY, SQL
from warehouse.export import last_closed_day

OUTPUT = Path(__file__).parent.parent / "docs" / "data.js"


def read_report(connection):
    last_day = last_closed_day(connection)
    with connection.cursor(row_factory=dict_row) as cursor:
        def read(name):
            row = cursor.execute((SQL / "report" / f"{name}.sql").read_text(encoding="utf-8")).fetchone()
            return {key: round(float(value)) if isinstance(value, Decimal) else value for key, value in row.items()}

        checks = cursor.execute("""
            SELECT check_name AS name, level, bad_rows FROM monitoring.check_results
            WHERE run_id = (SELECT MAX(run_id) FROM monitoring.warehouse_runs WHERE status = 'success')
            ORDER BY level, check_name""").fetchall()
        return {"first_day": FIRST_DAY.isoformat(), "last_day": last_day.isoformat(), "raw": read("raw_rows"),
                "warehouse": read("warehouse_rows"), "problems": read("problems"), "checks": checks}


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as database:
        report = read_report(database)
    OUTPUT.write_text(f"const REPORT = {json.dumps(report, indent=1)};\n", encoding="utf-8", newline="\n")
    print(f"Done: report to {report['last_day']} written to docs/data.js")
