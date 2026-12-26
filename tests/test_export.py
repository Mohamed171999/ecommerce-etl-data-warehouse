"""The exports and the project page: their numbers agree with the warehouse."""

import csv
from datetime import date
from decimal import Decimal

import pytest

from extract import erp, run
from report.build_report import read_report
from store import erp as store_erp
from warehouse import checks
from warehouse.build import build
from warehouse.export import export
from webhook import worker


@pytest.fixture
def loaded(database, test_database, shop):
    store_erp.fill(database)
    assert all(run.run(database, source) for source in run.SOURCES)
    assert erp.copy_costs(database, test_database) and worker.process_pending(database)
    assert build(database)
    return database


def test_exports_agree_with_the_warehouse(loaded, tmp_path):
    export(loaded, tmp_path)
    tables = {}
    for file in tmp_path.glob("*.csv"):
        with open(file, encoding="utf-8", newline="") as lines:
            tables[file.stem] = list(csv.DictReader(lines))
    newest = loaded.execute("SELECT MAX(order_date) FROM dwh.fact_orders").fetchone()[0]
    closed = "FROM dwh.fact_orders WHERE order_date < %s"

    def total(table, column):
        return sum(Decimal(row[column]) for row in tables[table])

    expected = loaded.execute(f"SELECT COUNT(*), SUM(sales), SUM(net_sales) {closed}", (newest,)).fetchone()
    orders = tables["orders"]
    assert (len(orders), total("orders", "sales"), total("orders", "net_sales")) == expected
    assert len({row["order_no"] for row in orders}) == len(orders)

    # The open day is in none of the tables, because its numbers are not complete.
    dates = [date.fromisoformat(row.get("date") or row["order_date"]) for rows in tables.values() for row in rows]
    assert max(dates) < newest

    for table, column, source in [("ad_spend", "spend", "dwh.fact_ad_spend"), ("web_funnel", "visits", "dwh.fact_web_funnel"),
                                  ("product_interest", "views", "dwh.fact_web_items")]:
        assert total(table, column) == loaded.execute(f"SELECT SUM({column}) FROM {source} WHERE date < %s", (newest,)).fetchone()[0]
    sold = loaded.execute("""
        SELECT COUNT(*) FROM (SELECT DISTINCT order_no, product_id FROM dwh.fact_order_items JOIN dwh.fact_orders USING (order_no)
                              WHERE NOT is_gift AND order_date < %s) lines""", (newest,)).fetchone()[0]
    assert total("product_interest", "orders") == sold


def test_page_numbers_agree(loaded):
    data = read_report(loaded)
    assert data["raw"]["shipping_orders"] == data["warehouse"]["fact_orders"]
    assert data["raw"]["shop_orders"] + data["problems"]["missing_orders"] == data["warehouse"]["fact_orders"]
    assert data["raw"]["web_transactions"] - data["problems"]["repeated_purchases"] == data["warehouse"]["fact_web_transactions"]
    assert len(data["checks"]) == len(checks.ERRORS) + len(checks.WARNINGS)
