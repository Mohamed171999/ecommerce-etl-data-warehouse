"""The report: its numbers agree with the warehouse and with each other."""

from datetime import date

import pytest

from extract import erp, run
from report.build_report import read_report
from store import erp as store_erp
from warehouse.build import build
from webhook import worker


@pytest.fixture
def report(database, test_database, shop, monkeypatch):
    monkeypatch.setattr(run, "TODAY", date(2026, 10, 2))
    assert run.run(database, "shop") and run.run(database, "shipping") and worker.process_pending(database)
    store_erp.fill(database)
    assert all(run.run(database, source) for source in ("web", "funnel", "items", "ads"))
    assert erp.copy_costs(database, test_database)
    assert build(database)
    return read_report(database), database


def test_report_numbers_agree(report):
    data, database = report
    totals = data["totals"]
    assert totals["net_sales"] == pytest.approx(totals["sales"] - totals["cancelled"] - totals["returned"], abs=0.3)
    assert sum(group["percent"] for group in data["groups"]) == pytest.approx(100, abs=0.3)

    newest = database.execute("SELECT MAX(order_date) FROM dwh.fact_orders").fetchone()[0]
    assert (newest - date.fromisoformat(data["last_day"])).days == 1  # the open day is left out

    settled = "FROM dwh.fact_orders WHERE order_date <= %s"
    lost = database.execute(f"SELECT SUM(sales) - SUM(net_sales) {settled}", (data["settled_day"],)).fetchone()[0]
    assert sum(group["sales"] for group in data["groups"]) == pytest.approx(float(lost), abs=0.5)
    orders = database.execute(f"SELECT COUNT(*) {settled}", (data["settled_day"],)).fetchone()[0]
    assert sum(row["orders"] for row in data["payments"]) == orders
    assert sum(row["orders"] for row in data["campaigns"]) == orders
    net_sales = database.execute(f"SELECT SUM(net_sales) {settled}", (data["settled_day"],)).fetchone()[0]
    assert sum(row["net_sales"] for row in data["campaigns"]) == pytest.approx(float(net_sales), abs=1)

    for device in data["funnel"]:
        steps = [device[step] for step in ("visits", "viewed", "added", "checkout", "purchased")]
        assert steps == sorted(steps, reverse=True) and steps[-1] > 0
    assert len(data["products"]) == database.execute("SELECT COUNT(*) FROM dwh.dim_products").fetchone()[0]

    # Only full weeks are shown, and only old weeks are called final.
    assert len(data["weeks"]) == (date.fromisoformat(data["last_day"]) - date(2026, 9, 1)).days // 7 + (
        ((date.fromisoformat(data["last_day"]) - date(2026, 9, 1)).days + 1) % 7 == 0)
    assert [week["settled"] for week in data["weeks"]] == sorted((w["settled"] for w in data["weeks"]), reverse=True)
