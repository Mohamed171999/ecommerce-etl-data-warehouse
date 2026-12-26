-- Rows in the main warehouse tables.
SELECT (SELECT COUNT(*) FROM dwh.fact_orders)              AS fact_orders,
       (SELECT COUNT(*) FROM dwh.fact_order_items)         AS fact_order_items,
       (SELECT COUNT(*) FROM dwh.fact_item_price_adjustments) AS fact_item_price_adjustments,
       (SELECT COUNT(*) FROM dwh.fact_status_events)       AS fact_status_events,
       (SELECT COUNT(*) FROM dwh.fact_web_transactions)    AS fact_web_transactions,
       (SELECT COUNT(*) FROM dwh.fact_web_funnel)          AS fact_web_funnel,
       (SELECT COUNT(*) FROM dwh.fact_web_items)           AS fact_web_items,
       (SELECT COUNT(*) FROM dwh.fact_ad_spend)            AS fact_ad_spend,
       (SELECT COUNT(*) FROM dwh.dim_product_cost)         AS dim_product_cost;
