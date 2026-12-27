-- Where would extra medical and security responders be closest to the most lost time?
-- Blocks (station x day type x 4-hour shift) are ranked on 2023-24 only, then scored on Jan-Oct 2025,
-- so the result is a test on unseen data.
WITH x AS (
    SELECT location, is_weekend, CASE WHEN hour >= 22 OR hour < 2 THEN 22 ELSE ((hour - 2) // 4) * 4 + 2 END AS shift_start,
           year, min_delay
    FROM v_delay
    WHERE is_delay = 1 AND location_type = 'Station' AND year >= 2023
      AND cause_group IN ('Medical and injury', 'Security and disorder')
), b AS (
    SELECT location, is_weekend, shift_start,
           CASE WHEN is_weekend THEN 8 ELSE 20 END               AS staffed_hours_per_week,
           COALESCE(sum(min_delay) FILTER (WHERE year < 2025), 0) AS train_minutes,
           COALESCE(sum(min_delay) FILTER (WHERE year = 2025), 0) AS test_minutes,
           count(*) FILTER (WHERE year < 2025)                    AS train_delays
    FROM x GROUP BY ALL
), r AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY train_minutes / staffed_hours_per_week DESC, location, shift_start) AS rank
    FROM b WHERE train_delays >= 10
)
SELECT rank, location, CASE WHEN is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       printf('%02d:00-%02d:00', shift_start, (shift_start + 4) % 24) AS shift,
       staffed_hours_per_week, train_delays, train_minutes, test_minutes,
       sum(staffed_hours_per_week) OVER o AS running_hours,
       -- share the same hours would cover if spread evenly over every open station (5 shifts, 140 hours a week each)
       round(100.0 * sum(staffed_hours_per_week) OVER o
             / (140 * (SELECT count(DISTINCT location) FROM x WHERE year = 2025)), 1) AS even_spread_pct,
       round(100.0 * sum(train_minutes) OVER o / (SELECT sum(train_minutes) FROM b), 1) AS running_train_pct,
       round(100.0 * sum(test_minutes)  OVER o / (SELECT sum(test_minutes)  FROM b), 1) AS running_test_pct
FROM r WINDOW o AS (ORDER BY rank ROWS UNBOUNDED PRECEDING) ORDER BY rank;
