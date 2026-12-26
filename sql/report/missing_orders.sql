-- Orders that a report built only on the shop would miss.
SELECT COUNT(*) FILTER (WHERE data_source = 'shipping')                 AS orders,
       COALESCE(SUM(sales) FILTER (WHERE data_source = 'shipping'), 0)  AS sales
FROM dwh.fact_orders
WHERE order_date <= %(last_day)s;
