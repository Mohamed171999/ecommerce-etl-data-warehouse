-- Does a failed delivery attempt end in a return?
WITH attempts AS (
    -- One order has many events. Count them first, so each order stays one row.
    SELECT order_no, COUNT(*) FILTER (WHERE status = 'delivery_failed') AS failed_attempts
    FROM dwh.fact_status_events
    GROUP BY order_no
)
SELECT a.failed_attempts,
       o.payment_method = 'COD'                                                    AS is_cod,
       COUNT(*)                                                                    AS orders,
       100.0 * COUNT(*) FILTER (WHERE o.order_status = 'returned') / COUNT(*)      AS returned_percent
FROM dwh.fact_orders o
JOIN attempts a USING (order_no)
WHERE o.order_date <= %(settled_day)s
  AND o.order_status <> 'cancelled'
GROUP BY a.failed_attempts, is_cod
ORDER BY a.failed_attempts, is_cod;
