"""Copy product costs from the ERP database. The table is small, so it is copied in full.

python -m extract.erp
"""

import os

import psycopg

from extract.alert import send_alert
from extract.run import DATABASE_URL, create_tables

ERP_URL = os.getenv("ERP_URL", "postgresql://store:store@127.0.0.1:5440/erp")


def copy_costs(connection, erp_url=ERP_URL):
    """Return True if the costs were copied. If not, the costs saved before stay."""
    create_tables(connection)
    try:
        with psycopg.connect(erp_url, connect_timeout=5) as erp:
            costs = erp.execute("SELECT product_id, valid_from, unit_cost FROM product_costs").fetchall()
        if not costs:
            raise RuntimeError("the ERP sent no costs")
        with connection.transaction(), connection.cursor() as cursor:
            cursor.execute("DELETE FROM raw_erp.product_costs")
            cursor.executemany("INSERT INTO raw_erp.product_costs VALUES (%s, %s, %s)", costs)
    except (RuntimeError, psycopg.Error) as error:
        send_alert(f"product costs not updated: {str(error).strip()}")
        return False
    print(f"Done: {len(costs)} product costs copied")
    return True


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL, autocommit=True) as database:
        succeeded = copy_costs(database)
    raise SystemExit(0 if succeeded else 1)
