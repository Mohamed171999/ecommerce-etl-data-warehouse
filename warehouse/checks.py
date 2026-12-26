"""Checks on the warehouse. Each query counts the rows that are wrong."""

# If one of these finds a row, the build is cancelled and the previous numbers stay.
ERRORS = {
    "every raw order is in the warehouse once": """
        SELECT COUNT(*) FROM (
            SELECT order_no FROM raw_shop.orders UNION SELECT order_id FROM raw_shipping.orders
        ) raw FULL JOIN dwh.fact_orders f USING (order_no)
        WHERE raw.order_no IS NULL OR f.order_no IS NULL""",
    "order totals match the source": """
        SELECT COUNT(*) FROM dwh.fact_orders f
        LEFT JOIN raw_shop.orders o USING (order_no)
        LEFT JOIN raw_shipping.orders s ON s.order_id = f.order_no
        WHERE f.order_total IS DISTINCT FROM COALESCE(o.order_total, s.grand_total)""",
    "products plus shipping make the order total": """
        SELECT COUNT(*) FROM dwh.fact_orders
        WHERE product_total + shipping_total IS DISTINCT FROM order_total""",
    "product lines add up to their order": """
        SELECT COUNT(*) FROM dwh.fact_orders f LEFT JOIN (
            SELECT order_no, SUM(price_paid) AS paid, SUM(sales) AS sales, SUM(net_sales) AS net_sales
            FROM dwh.fact_order_items GROUP BY order_no
        ) i USING (order_no)
        WHERE (i.paid, i.sales, i.net_sales) IS DISTINCT FROM (f.product_total, f.sales, f.net_sales)""",
    "price minus discounts is the price paid": """
        SELECT COUNT(*) FROM dwh.fact_order_items i LEFT JOIN (
            SELECT item_id, SUM(amount) AS amount FROM dwh.fact_item_price_adjustments GROUP BY item_id
        ) a USING (item_id)
        WHERE i.price IS NOT NULL AND i.price - COALESCE(a.amount, 0) IS DISTINCT FROM i.price_paid""",
    "order status matches its events": """
        SELECT COUNT(*) FROM dwh.fact_orders f LEFT JOIN staging.current_status c ON c.order_id = f.order_no
        WHERE f.order_status <> COALESCE(c.status, 'unknown')""",
    "finished orders stay finished": """
        SELECT COUNT(*) FROM dwh.fact_orders f
        WHERE f.order_status NOT IN ('delivered', 'returned', 'cancelled') AND EXISTS (
            SELECT 1 FROM raw_shipping.status_events e
            WHERE e.order_id = f.order_no AND e.status IN ('delivered', 'returned', 'cancelled'))""",
    "ad spend matches the source": """
        SELECT COUNT(*) FROM (
            SELECT date, SUM(clicks) AS clicks, SUM(spend) FILTER (WHERE currency = 'SAR') AS sar,
                   SUM(spend) FILTER (WHERE currency = 'USD') AS usd, BOOL_OR(currency NOT IN ('SAR', 'USD')) AS unknown
            FROM raw_ads.daily_spend GROUP BY date
        ) r FULL JOIN (
            SELECT date, SUM(clicks) AS clicks, SUM(spend) AS spend FROM dwh.fact_ad_spend GROUP BY date
        ) f USING (date)
        WHERE r.unknown OR f.clicks IS DISTINCT FROM r.clicks
           OR f.spend IS DISTINCT FROM COALESCE(r.sar, 0) + COALESCE(r.usd, 0) * 3.75""",
    "every order is in one channel": """
        SELECT COUNT(*) FROM (SELECT SUM(orders) AS orders, SUM(net_sales) AS net_sales FROM dwh.channel_daily) c,
                             (SELECT COUNT(*) AS orders, SUM(net_sales) AS net_sales FROM dwh.fact_orders) o
        WHERE (c.orders, c.net_sales) IS DISTINCT FROM (o.orders, o.net_sales)""",
}

# These need a look, but the numbers can be used.
WARNINGS = {
    "orders with a city that is not in the mapping": "SELECT COUNT(*) FROM dwh.fact_orders WHERE city = 'Unknown'",
    "orders with no status": "SELECT COUNT(*) FROM dwh.fact_orders WHERE order_status = 'unknown'",
    "changed orders waiting for more than an hour": """
        SELECT COUNT(*) FROM raw_shipping.history_pending
        WHERE processed_at IS NULL AND received_at < now() - interval '1 hour'""",
    "sold products with no cost": """
        SELECT COUNT(DISTINCT product_id) FROM dwh.fact_order_items WHERE product_cost IS NULL""",
    "paid orders from a campaign with no spend": """
        SELECT COUNT(*) FROM dwh.fact_web_transactions w
        WHERE medium IN ('cpc', 'paid_social')
          AND NOT EXISTS (SELECT 1 FROM dwh.fact_ad_spend s WHERE s.campaign = w.campaign)""",
    "web purchases with no order": """
        SELECT COUNT(*) FROM dwh.fact_web_transactions w
        WHERE NOT EXISTS (SELECT 1 FROM dwh.fact_orders o WHERE o.order_no = w.transaction_id)""",
    # Measured from the newest event, not from today, because the synthetic store has its own clock.
    "open orders with no news for 10 days": """
        SELECT COUNT(*) FROM dwh.fact_orders
        WHERE order_status NOT IN ('delivered', 'returned', 'cancelled', 'unknown')
          AND status_at < (SELECT MAX(status_at) FROM raw_shipping.status_events) - interval '10 days'""",
}


def run_checks(connection):
    """Return a list of (name, level, number of wrong rows)."""
    return [
        (name, level, connection.execute(query).fetchone()[0])
        for level, checks in (("error", ERRORS), ("warning", WARNINGS))
        for name, query in checks.items()
    ]
