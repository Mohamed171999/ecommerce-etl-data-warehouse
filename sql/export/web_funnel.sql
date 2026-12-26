-- One row is a device on one day, with the visits that reached each step.
SELECT date, device, visits, viewed, added, checkout, purchased, is_complete::int AS is_complete
FROM dwh.fact_web_funnel
WHERE date <= %(last_day)s
ORDER BY date, device;
