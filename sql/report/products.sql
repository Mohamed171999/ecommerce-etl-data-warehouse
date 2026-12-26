-- Interest from web analytics next to real orders from the warehouse. Each side is added up before they meet.
WITH interest AS (
    SELECT product_id, SUM(views) AS views, SUM(added_to_cart) AS added
    FROM dwh.fact_web_items
    WHERE date <= %(last_day)s
    GROUP BY product_id
),
sold AS (
    SELECT i.product_id, COUNT(DISTINCT i.order_no) AS orders
    FROM dwh.fact_order_items i
    JOIN dwh.fact_orders o USING (order_no)
    WHERE NOT i.is_gift AND o.order_date <= %(last_day)s
    GROUP BY i.product_id
),
typical AS (
    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY views)               AS views,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY added::float / views) AS cart_rate
    FROM interest WHERE views > 0
)
SELECT p.product_id, p.product_name AS name, i.views, i.added, COALESCE(s.orders, 0) AS orders,
       100.0 * i.added / i.views AS cart_percent,
       (100 * t.cart_rate)::numeric AS typical_percent,
       -- Seen more than most products, and added to the cart less than half as often.
       i.views > t.views AND i.added::float / i.views < t.cart_rate / 2 AS is_weak
FROM interest i
JOIN dwh.dim_products p USING (product_id)
LEFT JOIN sold s USING (product_id)
CROSS JOIN typical t
WHERE i.views > 0
ORDER BY i.views DESC, p.product_id;
