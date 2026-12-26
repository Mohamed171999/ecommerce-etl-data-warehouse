"""The daily pull: what it starts from, how it stops, and that nothing is lost or repeated."""

from datetime import date

import pytest

from extract import run
from tests.conftest import TODAY


def rows_per_day(database):
    query = """SELECT (creation_date AT TIME ZONE 'UTC')::date, COUNT(*)
               FROM raw_shop.orders GROUP BY 1 ORDER BY 1"""
    return dict(database.execute(query).fetchall())


def counts(database):
    tables = ("orders", "order_items", "price_adjustments", "payments", "shipping_addresses")
    return [database.execute(f"SELECT COUNT(*) FROM raw_shop.{t}").fetchone()[0] for t in tables]


def last_run(database):
    query = "SELECT status, first_day, orders_saved, error FROM monitoring.extract_runs ORDER BY run_id DESC LIMIT 1"
    return database.execute(query).fetchone()


def test_running_twice_does_not_repeat_orders(database, shop):
    assert run.run(database, "shop")
    first = counts(database)
    assert len(rows_per_day(database)) == 8 and all(first)
    assert run.run(database, "shop")
    assert counts(database) == first
    assert last_run(database)[:2] == ("success", date(2026, 9, 7))  # newest order minus one day


def test_failed_day_stops_the_run_and_the_next_run_fills_it(database, shop, capsys):
    shop.post("/demo/fail-day", json={"day": "2026-09-05"})
    assert not run.run(database, "shop")
    assert max(rows_per_day(database)) == date(2026, 9, 4)
    status, _, _, error = last_run(database)
    assert status == "failed" and error.startswith("2026-09-05")
    assert "ALERT" in capsys.readouterr().out

    shop.post("/demo/fail-day", json={"day": None})
    assert run.run(database, "shop")
    assert len(rows_per_day(database)) == 8


def test_forced_update_fills_the_failed_day_then_the_run_continues(database, shop):
    shop.post("/demo/fail-day", json={"day": "2026-09-05"})
    run.run(database, "shop")
    shop.post("/demo/fail-day", json={"day": None})
    assert run.run(database, "shop", date(2026, 9, 5), date(2026, 9, 5))
    assert max(rows_per_day(database)) == date(2026, 9, 5)
    assert run.run(database, "shop")
    assert len(rows_per_day(database)) == 8


def test_a_changed_order_replaces_its_old_details(database, shop):
    run.run(database, "shop")
    before = counts(database)
    database.execute("""UPDATE raw_shop.orders SET order_total = 0;
                        UPDATE raw_shop.order_items SET quantity = 99;
                        DELETE FROM raw_shop.payments""")
    run.run(database, "shop", date(2026, 9, 1), TODAY)
    assert counts(database) == before
    wrong = "SELECT COUNT(*) FROM raw_shop.orders o JOIN raw_shop.order_items i USING (order_no) WHERE o.order_total = 0 OR i.quantity = 99"
    assert database.execute(wrong).fetchone()[0] == 0


def test_saved_lines_add_up_to_the_order(database, shop):
    run.run(database, "shop")
    query = """SELECT COUNT(*) FROM raw_shop.orders o
               WHERE product_sub_total <> (SELECT SUM(price_after_discount)
                                           FROM raw_shop.order_items i WHERE i.order_no = o.order_no)"""
    assert database.execute(query).fetchone()[0] == 0


@pytest.mark.parametrize("latest, forced, expected", [
    (None, (), (date(2026, 9, 1), TODAY)),
    (date(2026, 9, 1), (), (date(2026, 9, 1), TODAY)),
    (date(2026, 9, 6), (), (date(2026, 9, 5), TODAY)),
    (date(2026, 9, 4), (date(2026, 9, 5), date(2026, 9, 5)), (date(2026, 9, 5), date(2026, 9, 5))),
])
def test_choose_days(monkeypatch, latest, forced, expected):
    monkeypatch.setattr(run, "TODAY", TODAY)
    assert run.choose_days(latest, *forced) == expected


@pytest.mark.parametrize("latest", [None, date(2026, 9, 4)])
def test_forced_update_cannot_leave_missing_days_behind(latest):
    with pytest.raises(ValueError):
        run.choose_days(latest, date(2026, 9, 6), date(2026, 9, 6))
