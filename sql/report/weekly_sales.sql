-- Sales by week, for full weeks only. Recent weeks can still lose sales to returns.
SELECT MIN(order_date)                                    AS week_start,
       COUNT(*)                                           AS orders,
       SUM(net_sales)                                     AS kept,
       SUM(sales) - SUM(net_sales)                        AS lost,
       MAX(order_date) <= %(settled_day)s                 AS settled
FROM dwh.fact_orders
WHERE order_date <= %(last_day)s
GROUP BY (order_date - %(first_day)s) / 7
HAVING MIN(order_date) + 6 <= %(last_day)s
ORDER BY week_start;
