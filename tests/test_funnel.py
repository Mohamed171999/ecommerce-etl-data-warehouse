"""Visits and product views: from the reports to the funnel."""

from datetime import date

import pytest

from extract import run
from report.build_report import SQL
from store.generate import build_store
from warehouse import checks
from warehouse.build import build

LAST_DAY = "2026-09-08"  # the last day that the shop fixture pulls


@pytest.fixture(scope="module")
def store():
    return build_store()


@pytest.fixture
def loaded(database, shop):
    assert all(run.run(database, source) for source in ("shop", "web", "funnel", "items"))
    assert build(database)
    return database


def one(database, query, *values):
    return database.execute(query, values).fetchone()[0]


def report(database, name, last_day=LAST_DAY):
    query = (SQL / "report" / f"{name}.sql").read_text(encoding="utf-8")
    cursor = database.execute(query, {"last_day": last_day})
    names = [column.name for column in cursor.description]
    return {row[0]: dict(zip(names, row)) for row in cursor}


def test_funnel_matches_the_source(loaded, store):
    expected = {}
    for row in store["web_funnel"]:
        if row["date"] <= LAST_DAY:
            steps = expected.setdefault(row["deviceCategory"], {})
            steps[row["eventName"]] = steps.get(row["eventName"], 0) + row["sessions"]
    found = report(loaded, "funnel")
    assert found.keys() == expected.keys()
    for device, steps in expected.items():
        columns = ("visits", "viewed", "added", "checkout", "purchased")
        assert [found[device][column] for column in columns] == list(steps.values())
        assert found[device]["broken_days"] == 0


def test_product_written_in_two_ways_is_one_product(loaded, store):
    rows = [row for row in store["web_items"] if row["date"] <= LAST_DAY and row["itemId"] != "(not set)"]
    assert any(row["itemId"].islower() for row in rows)
    views, orders = {}, {}
    for row in rows:
        views[row["itemId"].upper()] = views.get(row["itemId"].upper(), 0) + row["itemsViewed"]
    for order in store["shop_orders"]:
        if order["creationDate"] < "2026-09-08T21:00:00Z":  # the end of the day in Riyadh
            for item in order["productItems"]:
                if not item["gift"]:
                    orders.setdefault(item["productId"], set()).add(order["orderNo"])
    found = report(loaded, "products")
    assert {number: row["views"] for number, row in found.items()} == views
    assert {number: row["orders"] for number, row in found.items()} == {k: len(v) for k, v in orders.items()}


def test_days_without_the_checkout_event_are_left_out(database, connect_store, monkeypatch):
    connect_store()
    monkeypatch.setattr(run, "FIRST_DAY", date(2026, 10, 12))
    monkeypatch.setattr(run, "TODAY", date(2026, 10, 16))
    assert run.run(database, "funnel") and run.run(database, "web") and build(database)
    broken = database.execute("SELECT date, device FROM dwh.fact_web_funnel WHERE NOT is_complete ORDER BY date").fetchall()
    assert broken == [(date(2026, 10, day), "mobile") for day in (13, 14, 15)]

    found = report(database, "funnel", "2026-10-16")
    assert (found["mobile"]["days"], found["mobile"]["broken_days"]) == (2, 3)
    assert found["desktop"]["days"] == 5
    assert found["mobile"]["purchased"] < found["mobile"]["checkout"]
    warnings = {name: bad for name, _, bad in checks.run_checks(database)}
    assert warnings["days with a funnel step that was not recorded"] == 3
    assert warnings["days when two analytics reports show different purchases"] == 0


def test_open_day_is_completed_by_the_next_run(database, connect_store, monkeypatch):
    client = connect_store()
    monkeypatch.setattr(run, "FIRST_DAY", date(2026, 11, 29))
    monkeypatch.setattr(run, "TODAY", date(2026, 11, 30))
    queries = ("SELECT SUM(sessions) FROM raw_web.funnel WHERE date = %s", "SELECT SUM(views) FROM raw_web.items WHERE date = %s")
    assert run.run(database, "funnel") and run.run(database, "items")
    before = [one(database, query, "2026-11-30") for query in queries]
    closed = [one(database, query, "2026-11-29") for query in queries]
    client.post("/demo/clock", json={"now": "2026-12-01T12:00:00Z"})
    assert run.run(database, "funnel") and run.run(database, "items")
    assert all(one(database, query, "2026-11-30") > old for query, old in zip(queries, before))
    assert [one(database, query, "2026-11-29") for query in queries] == closed


def test_funnel_warnings_find_their_problems(loaded):
    loaded.execute("UPDATE raw_web.funnel SET sessions = sessions + 1 WHERE date = '2026-09-03' AND device = 'mobile'")
    loaded.execute("INSERT INTO raw_web.items VALUES ('2026-09-03', 'P999', 5, 1)")
    assert build(loaded)
    found = {name: bad for name, _, bad in checks.run_checks(loaded)}
    assert found["days when two analytics reports show different purchases"] == 1
    assert found["viewed products that are not in the catalogue"] == 1


@pytest.mark.parametrize("path", ["/analytics/funnel", "/analytics/items"])
def test_reports_need_a_token(connect_store, path):
    client = connect_store()
    assert client.get(path, query_string={"date": "2026-09-01"}).status_code == 401
