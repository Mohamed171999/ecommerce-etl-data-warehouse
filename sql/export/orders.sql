-- One row is an order, with its delivery attempts, channel and product cost.
WITH attempts AS (
    SELECT order_no, COUNT(*) FILTER (WHERE status = 'delivery_failed') AS failed_attempts
    FROM dwh.fact_status_events
    GROUP BY order_no
),
costs AS (
    SELECT order_no, SUM(product_cost) AS product_cost
    FROM dwh.fact_order_items
    GROUP BY order_no
)
SELECT o.order_no, o.order_date, o.city, o.payment_method, o.delivery_company, o.order_status,
       COALESCE(a.failed_attempts, 0) AS failed_attempts, c.channel, o.sales, o.net_sales, k.product_cost
FROM dwh.fact_orders o
JOIN dwh.order_channels c USING (order_no)
LEFT JOIN attempts a USING (order_no)
LEFT JOIN costs k USING (order_no)
WHERE o.order_date <= %(last_day)s
ORDER BY o.order_no;
