-- Which orders make up the lost sales? Every cancelled or returned order is in exactly one group.
WITH attempts AS (
    SELECT order_no, COUNT(*) FILTER (WHERE status = 'delivery_failed') AS failed_attempts
    FROM dwh.fact_status_events
    GROUP BY order_no
),
lost AS (
    SELECT o.sales,
           CASE WHEN o.order_status = 'cancelled'  THEN 'Cancelled before delivery'
                WHEN o.payment_method <> 'COD'     THEN 'Card or wallet, returned'
                WHEN a.failed_attempts > 0         THEN 'COD, returned after a failed delivery'
                ELSE 'COD, returned with no failed delivery'
           END AS reason
    FROM dwh.fact_orders o
    JOIN attempts a USING (order_no)
    WHERE o.order_date <= %(settled_day)s
      AND o.order_status IN ('cancelled', 'returned')
)
SELECT reason, COUNT(*) AS orders, SUM(sales) AS sales, 100 * SUM(sales) / SUM(SUM(sales)) OVER () AS percent
FROM lost
GROUP BY reason
ORDER BY sales DESC;
