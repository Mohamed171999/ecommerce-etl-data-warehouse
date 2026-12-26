"""Create the synthetic ERP database, with the cost of each product. Safe to run again.

python -m store.erp
"""

import os

import psycopg
from psycopg import sql

from store.generate import build_store

ERP_URL = os.getenv("ERP_URL", "postgresql://store:store@127.0.0.1:5440/erp")


def fill(connection):
    with connection.transaction(), connection.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS product_costs")
        cursor.execute("""
            CREATE TABLE product_costs (
                product_id text, valid_from date, unit_cost numeric(12, 2), PRIMARY KEY (product_id, valid_from))""")
        cursor.executemany("INSERT INTO product_costs VALUES (%s, %s, %s)", build_store()["product_costs"])


if __name__ == "__main__":
    server, name = ERP_URL.rsplit("/", 1)
    with psycopg.connect(f"{server}/postgres", autocommit=True) as admin:
        if not admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    with psycopg.connect(ERP_URL) as database:
        fill(database)
    print("Done: ERP database is ready")
