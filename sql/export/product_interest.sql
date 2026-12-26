-- One row is a product on one day: views and carts from web analytics, orders from the warehouse.
WITH sold AS (
    SELECT o.order_date AS date, i.product_id, COUNT(DISTINCT i.order_no) AS orders
    FROM dwh.fact_order_items i
    JOIN dwh.fact_orders o USING (order_no)
    WHERE NOT i.is_gift
    GROUP BY o.order_date, i.product_id
)
SELECT w.date, w.product_id, p.product_name, w.views, w.added_to_cart, COALESCE(s.orders, 0) AS orders
FROM dwh.fact_web_items w
JOIN dwh.dim_products p USING (product_id)
LEFT JOIN sold s USING (date, product_id)
WHERE w.date <= %(last_day)s
ORDER BY w.date, w.product_id;
