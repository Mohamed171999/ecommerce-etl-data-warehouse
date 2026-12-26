-- How often each problem was in the source data. The warehouse has already handled them.
WITH newest_event AS (
    SELECT DISTINCT ON (order_id) order_id, status
    FROM raw_shipping.status_events
    ORDER BY order_id, status_at DESC, status DESC
)
SELECT (SELECT COUNT(*) FROM dwh.fact_orders WHERE data_source = 'shipping')      AS missing_orders,
       (SELECT SUM(sales) FROM dwh.fact_orders WHERE data_source = 'shipping')    AS missing_sales,
       (SELECT COUNT(*) FROM newest_event n JOIN staging.current_status c USING (order_id)
        WHERE n.status <> c.status)                                               AS misleading_statuses,
       (SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM raw_web.transactions) AS repeated_purchases,
       (SELECT COUNT(*) FROM dwh.order_channels WHERE channel = 'Not tracked')    AS untracked_orders,
       (SELECT COUNT(DISTINCT date) FROM dwh.fact_web_funnel WHERE NOT is_complete) AS broken_days,
       (SELECT COUNT(*) FROM raw_web.items
        WHERE item_id <> UPPER(item_id) AND item_id <> '(not set)')               AS other_product_numbers,
       (SELECT SUM(spend) FROM dwh.fact_ad_spend) - (SELECT SUM(spend) FROM raw_ads.daily_spend) AS currency_difference,
       (SELECT COUNT(*) FROM (SELECT item_id FROM dwh.fact_item_price_adjustments
                              GROUP BY item_id HAVING COUNT(*) > 1) two)          AS lines_with_two_discounts;
