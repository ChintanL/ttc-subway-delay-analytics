-- Monthly totals with a rolling 12-month average to remove seasonality.
WITH m AS (
    SELECT CAST(date_trunc('month', date) AS DATE) AS month, sum(is_delay) AS delays,
           sum(min_delay) AS minutes_lost, sum(is_long_delay) AS long_delays
    FROM v_delay GROUP BY 1
)
SELECT *, CASE WHEN count(*) OVER w = 12 THEN round(avg(minutes_lost) OVER w) END AS minutes_rolling_12m
FROM m WINDOW w AS (ORDER BY month ROWS 11 PRECEDING) ORDER BY month;
