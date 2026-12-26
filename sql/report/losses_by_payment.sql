-- Share of sales lost, by payment method. Only orders old enough to have their final status.
SELECT payment_method,
       COUNT(*)                                                                        AS orders,
       100 * COALESCE(SUM(sales) FILTER (WHERE order_status = 'cancelled'), 0) / SUM(sales) AS cancelled_percent,
       100 * COALESCE(SUM(sales) FILTER (WHERE order_status = 'returned'), 0) / SUM(sales)  AS returned_percent
FROM dwh.fact_orders
WHERE order_date <= %(settled_day)s
GROUP BY payment_method
ORDER BY SUM(net_sales) / SUM(sales);
