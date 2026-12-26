-- Visits that reached each step. Days with a step that was not recorded are left out and counted.
SELECT device,
       SUM(visits)    FILTER (WHERE is_complete) AS visits,
       SUM(viewed)    FILTER (WHERE is_complete) AS viewed,
       SUM(added)     FILTER (WHERE is_complete) AS added,
       SUM(checkout)  FILTER (WHERE is_complete) AS checkout,
       SUM(purchased) FILTER (WHERE is_complete) AS purchased,
       COUNT(*)       FILTER (WHERE is_complete) AS days,
       COUNT(*)       FILTER (WHERE NOT is_complete) AS broken_days
FROM dwh.fact_web_funnel
WHERE date <= %(last_day)s
GROUP BY device
ORDER BY visits DESC;
