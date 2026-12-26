-- Rows that each source has brought into the raw layer.
SELECT (SELECT COUNT(*) FROM raw_shop.orders)              AS shop_orders,
       (SELECT COUNT(*) FROM raw_shipping.orders)          AS shipping_orders,
       (SELECT COUNT(*) FROM raw_shipping.status_events)   AS status_events,
       (SELECT COUNT(*) FROM raw_web.transactions)         AS web_transactions,
       (SELECT COUNT(*) FROM raw_web.funnel)               AS web_funnel,
       (SELECT COUNT(*) FROM raw_web.items)                AS web_items,
       (SELECT COUNT(*) FROM raw_ads.daily_spend)          AS ad_spend,
       (SELECT COUNT(*) FROM raw_erp.product_costs)        AS product_costs;
