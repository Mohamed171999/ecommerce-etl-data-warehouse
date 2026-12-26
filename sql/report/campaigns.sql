-- What each channel really brought. Only orders old enough to have their final status, and the spend of the same days.
SELECT channel,
       SUM(orders)                                      AS orders,
       SUM(sales)                                       AS sales,
       SUM(net_sales)                                   AS net_sales,
       SUM(product_cost)                                AS product_cost,
       SUM(spend)                                       AS spend,
       SUM(reported_sales) / NULLIF(SUM(spend), 0)      AS reported_roas,
       SUM(net_sales) / NULLIF(SUM(spend), 0)           AS real_roas,
       SUM(net_sales) - SUM(product_cost) - SUM(spend)  AS profit
FROM dwh.channel_daily
WHERE date <= %(settled_day)s
GROUP BY channel
ORDER BY profit DESC;
