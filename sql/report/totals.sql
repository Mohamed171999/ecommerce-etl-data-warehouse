-- What was sold, what was lost and what was kept.
SELECT COUNT(*)                                                        AS orders,
       SUM(sales)                                                      AS sales,
       COALESCE(SUM(sales) FILTER (WHERE order_status = 'cancelled'), 0) AS cancelled,
       COALESCE(SUM(sales) FILTER (WHERE order_status = 'returned'), 0)  AS returned,
       SUM(net_sales)                                                  AS net_sales
FROM dwh.fact_orders
WHERE order_date <= %(last_day)s;
