-- How is reliability changing? Jan-Oct only, so that 2025 (data ends 31 Oct) compares fairly.
WITH y AS (
    SELECT year,
           count(DISTINCT date)                              AS days,
           sum(is_delay)                                     AS delays,
           sum(min_delay)                                    AS minutes_lost,
           sum(is_long_delay)                                AS long_delays,
           median(min_delay) FILTER (WHERE is_delay = 1)     AS median_delay,
           quantile_cont(min_delay, 0.9) FILTER (WHERE is_delay = 1) AS p90_delay
    FROM v_delay
    WHERE month <= 10
    GROUP BY year
)
SELECT year, delays, minutes_lost, long_delays,
       round(delays / days, 1)                     AS delays_per_day,
       round(100.0 * long_delays / delays, 1)      AS long_delay_pct,
       round(1.0 * minutes_lost / delays, 2)       AS avg_delay,
       median_delay, p90_delay,
       round(100.0 * (minutes_lost / LAG(minutes_lost) OVER (ORDER BY year) - 1), 1) AS minutes_yoy_pct
FROM y
ORDER BY year;
